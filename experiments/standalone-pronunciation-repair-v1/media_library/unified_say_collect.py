"""Collect per-voice say samples, retaining compact acoustic targets and held-out WAVs."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import struct
import time
import tempfile
import warnings

from numba import njit
import numpy as np
from scipy.io.wavfile import read, write, WavFileWarning
from scipy.ndimage import uniform_filter1d
from scipy.signal import resample_poly
from scipy.spatial.distance import cdist

RATE, FFT, HOP, FRAMES = 11025, 256, 55, 32
WINDOW = np.hanning(FFT + 1)[:-1].astype(np.float32)
DISK_FLOOR = 2 * 1024**3
warnings.filterwarnings("ignore", category=WavFileWarning)


def interpolation(x, frames):
    grid = np.linspace(0, x.shape[-1] - 1, frames)
    lo = grid.astype(int)
    hi = np.minimum(lo + 1, x.shape[-1] - 1)
    weight = grid - lo
    return x[..., lo] * (1 - weight) + x[..., hi] * weight


@njit(nogil=True, cache=True)
def word_cuts(cost, owners, n_words):
    n, m = cost.shape
    previous = np.full((n+1, m+1), 1e10, np.float32)
    previous[0, 0] = 0
    moves = np.empty((n, m), np.uint8)
    for i in range(n):
        for j in range(m):
            v = previous[i, j]
            move = 0
            if previous[i, j+1] + .16 < v:
                v, move = previous[i, j+1] + .16, 1
            if previous[i+1, j] + .16 < v:
                v, move = previous[i+1, j] + .16, 2
            previous[i+1, j+1] = cost[i, j] + v
            moves[i, j] = move
    ends = np.zeros(n_words, np.int32)
    i, j = n-1, m-1
    while i >= 0 and j >= 0:
        ends[owners[i]] = max(ends[owners[i]], j+1)
        move = moves[i, j]
        i -= move != 2
        j -= move != 1
    return ends


def trim(signal):
    source = np.asarray(signal, dtype=np.float32)
    if source.ndim == 2:
        source = source.mean(axis=1)
    env = uniform_filter1d(source**2, 201)
    active = np.flatnonzero(env > max(35**2, float(env.max()) * .0002))
    if len(active) < 1200:
        raise ValueError("no sustained audible output")
    pad = 500
    return source[max(0, active[0]-pad):min(len(source), active[-1]+1+pad)]


def acoustic_target(signal, reference, diagram):
    audio = resample_poly(trim(signal), 1, 2).astype(np.float32) / 32768
    rms = np.sqrt(np.mean(audio**2))
    audio *= min(.085 / max(rms, 1e-8), .95 / max(abs(audio)))
    padding = np.pad(audio, FFT//2, mode="reflect")
    indices = np.arange(0, len(audio) + 1, HOP)[:, None] + np.arange(FFT)
    magnitude = abs(np.fft.rfft(padding[indices] * WINDOW)).astype(np.float32)
    spectrum = np.log1p(8*magnitude)
    measured = spectrum[::3, :120].reshape(-1, 12, 10).mean(axis=-1)
    blocks = [interpolation(word.T, max(3, round(seconds * RATE / HOP / 3))).T
              for word, seconds in zip(reference, diagram)]
    template = np.concatenate(blocks)
    owners = np.repeat(np.arange(len(reference)), [len(block) for block in blocks])
    # Relative normalization tolerates the large timbre shifts across installed voices.
    def feature(frames):
        return (frames - frames.mean(axis=0)) / np.maximum(.35, frames.std(axis=0))
    loss = cdist(feature(template), feature(measured), metric="euclidean").astype(np.float32)
    ends = word_cuts(loss, owners, len(reference)) * 3
    ends[-1] = len(spectrum)
    boundaries = np.r_[0, ends]
    if np.min(np.diff(boundaries)) < 4:
        boundaries = np.r_[0, (np.cumsum(diagram) / diagram.sum() * len(spectrum)).round().astype(int)]
        boundaries[-1] = len(spectrum)
        method = "duration fallback"
    else:
        method = "template DTW"
    if np.min(np.diff(boundaries)) < 2:
        raise ValueError("sample too short for its transcript")
    target = np.stack([interpolation(spectrum[a:b].T, FRAMES)
                       for a, b in zip(boundaries[:-1], boundaries[1:])])
    durations = np.diff(boundaries) * (HOP / RATE)
    normalized = np.rint(np.clip(audio, -.999, .999) * 32767).astype("<i2")
    return target.astype(np.float16), durations.astype(np.float32), normalized, method


def split_wave(pcm, count, gap_seconds=.55):
    if count == 1:
        return [pcm]
    data = pcm.astype(np.float32)
    if data.ndim == 2:
        data = data.mean(axis=-1)
    activity = uniform_filter1d(data**2, 251)
    quiet = activity < max(28**2, float(activity.max()) * .00004)
    intervals = np.flatnonzero(np.diff(np.r_[False, quiet, False])).reshape(-1, 2)
    gaps = [(int(a), int(b)) for a, b in intervals if b-a > 22050*gap_seconds and a > 2205 and b < len(data)-2205]
    if len(gaps) != count-1:
        raise ValueError(f"Expected {count-1} inserted pauses; found {len(gaps)}")
    start = [0, *[b-440 for a, b in gaps]]
    stop = [*[a+440 for a, b in gaps], len(pcm)]
    return [pcm[a:b] for a, b in zip(start, stop)]


def partial_pcm(path):
    raw = path.read_bytes()
    if not raw.startswith(b"RIFF") or raw[8:12] != b"WAVE":
        raise ValueError("unrecognized temporary WAV")
    offset = 12
    verified = False
    while offset + 8 <= len(raw):
        tag = raw[offset:offset+4]
        size = struct.unpack_from("<I", raw, offset+4)[0]
        start = offset + 8
        if tag == b"fmt " and size >= 16:
            fmt, channels, rate, _, _, bits = struct.unpack_from("<HHIIHH", raw, start)
            verified = (fmt, channels, rate, bits) == (1, 1, 22050, 16)
        if tag == b"data":
            if not verified or len(raw) < start + 2:
                raise ValueError("temporary WAV has no verified mono PCM")
            end = len(raw) - (len(raw) - start) % 2
            return np.frombuffer(raw[start:end], dtype="<i2")
        offset = start + size + size % 2
    raise ValueError("temporary WAV header has no data chunk")


def speak(voice, items, scratch):
    path = scratch / "say.wav"
    if path.exists():
        path.unlink()
    texts = [item["text"] for item in items]
    if len(texts) > 1:
        # An audible sentinel verifies that the last real utterance ended before recovery.
        texts.append("Read the book.")
    dec = voice.startswith("DECtalk ")
    gap_seconds = .29 if dec else .55
    script = (" " if dec else " [[slnc 1100]] ").join(texts)
    command = ["say", "-v", voice, "-r", "165", "-o", str(path), "--file-format=WAVE",
               "--data-format=LEI16@22050", script]
    if len(items) == 1:
        result = subprocess.run(command, timeout=25, capture_output=True, text=True)
        if result.returncode or not path.is_file():
            raise ValueError(result.stderr.strip() or f"say returned {result.returncode}")
        rate, pcm = read(path)
        if rate != 22050:
            raise ValueError(f"unexpected say output sample rate {rate}")
        return [pcm]
    process = subprocess.Popen(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    deadline = time.monotonic() + 24
    previous_size = 0
    stable_since = time.monotonic()
    try:
        while time.monotonic() < deadline:
            if process.poll() is not None:
                if process.returncode:
                    raise ValueError(f"say returned {process.returncode}")
                rate, pcm = read(path)
                if rate != 22050:
                    raise ValueError(f"unexpected say output sample rate {rate}")
                return split_wave(pcm, len(texts), gap_seconds)[:-1]
            size = path.stat().st_size if path.is_file() else 0
            if size != previous_size:
                previous_size, stable_since = size, time.monotonic()
            if size > 22050 and time.monotonic() - stable_since > .5:
                try:
                    observed = partial_pcm(path)
                    # 0.18s of active sentinel audio is enough after the final inserted pause.
                    parts = split_wave(observed, len(texts), gap_seconds)
                    if len(trim(parts[-1])) > 3969:
                        return parts[:-1]
                except (OSError, ValueError):
                    pass
            time.sleep(.15)
        raise ValueError("say did not complete a verifiable batch before timeout")
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()


def collect_voice(voice, items, references, folder, batch_size):
    name, index = voice["name"], voice["index"]
    key = f"{index:03d}"
    destination = folder / "voices" / key
    destination.mkdir(parents=True, exist_ok=True)
    if (destination / "stats.json").is_file():
        return json.loads((destination / "stats.json").read_text())
    if shutil.disk_usage(folder).free < DISK_FLOOR:
        raise RuntimeError("SSD free-space floor reached")
    spectra, durations, manifest, hashes = [], [], [], set()
    errors = []
    raw_count = Counter()
    calls = 0

    def capture(group, directory):
        nonlocal calls
        calls += 1
        try:
            rendered = speak(name, group, directory)
        except (ValueError, OSError, subprocess.TimeoutExpired) as e:
            if len(group) == 1:
                errors.append(dict(id=group[0]["id"], error=str(e)))
                return
            midpoint = len(group)//2
            capture(group[:midpoint], directory)
            capture(group[midpoint:], directory)
            return
        for item, pcm in zip(group, rendered, strict=True):
            record(item, pcm)

    def record(item, pcm):
        try:
            raw_count[item["split"]] += 1
            ordinal = int(item["id"])
            start, end = references["offsets"][ordinal:ordinal+2]
            s, ds, audio, method = acoustic_target(
                pcm, references["spectra"][start:end], references["durations"][start:end])
            checksum = hashlib.sha256(audio.tobytes()).hexdigest()
            if checksum in hashes:
                raise ValueError("duplicate waveform on distinct prompt")
            hashes.add(checksum)
            manifest.append(dict(id=item["id"], split=item["split"], align=method,
                                 first_word=sum(len(row) for row in durations), words=len(ds)))
            spectra.append(s)
            durations.append(ds)
            if item["split"] == "test":
                write(destination / (item["id"] + ".wav"), RATE, audio)
        except (ArithmeticError, ValueError) as e:
            errors.append(dict(id=item["id"], error=str(e)))

    with tempfile.TemporaryDirectory(prefix="scratch-", dir=destination) as scratch:
        # Probe distinct short texts before spending a full quota on an unusable voice.
        capture(items[:3], Path(scratch))
        if not spectra:
            stats = dict(**voice, raw_train=raw_count["train"], train=0, test=0, fallback=0,
                         calls=calls, failures=errors, note="No usable output from three probe prompts")
            (destination / "stats.json").write_text(json.dumps(stats, indent=2) + "\n")
            return stats
        if name in ("test", "Rachel"):
            # Some personal voices speak only the first item in a batch.
            def one(item):
                try:
                    with tempfile.TemporaryDirectory(dir=scratch) as work:
                        return speak(name, [item], Path(work))[0], None
                except (ValueError, OSError, subprocess.TimeoutExpired) as e:
                    return None, str(e)

            with ThreadPoolExecutor(max_workers=12) as pool:
                for item, (pcm, error) in zip(items[3:], pool.map(one, items[3:]), strict=True):
                    calls += 1
                    if error:
                        errors.append(dict(id=item["id"], error=error))
                    else:
                        record(item, pcm)
        else:
            for offset in range(3, len(items), batch_size):
                capture(items[offset:offset+batch_size], Path(scratch))

    if spectra:
        np.savez(destination / "features.npz", spectra=np.concatenate(spectra), durations=np.concatenate(durations))
    (destination / "samples.json").write_text(json.dumps(manifest, indent=2) + "\n")
    stats = dict(**voice, raw_train=raw_count["train"], train=sum(m["split"] == "train" for m in manifest),
                 test=sum(m["split"] == "test" for m in manifest),
                 fallback=sum(m["align"] == "duration fallback" for m in manifest), calls=calls, failures=errors)
    (destination / "stats.json").write_text(json.dumps(stats, indent=2) + "\n")
    return stats


def run(folder, workers, batch_size):
    inventory = json.loads((folder / "inventory.json").read_text())["voices"]
    items = json.loads((folder / "prompts.json").read_text())
    exclusions = folder / "excluded-voices.json"
    excluded = json.loads(exclusions.read_text()) if exclusions.is_file() else {}
    with np.load(folder / "phonetic-alignment-reference.npz", allow_pickle=False) as z:
        reference = {key: z[key] for key in z.files}
    word_cuts(np.zeros((3, 3), np.float32), np.zeros(3, np.int64), 1)
    # Start separately rendered voices first so they run alongside faster batched voices.
    inventory.sort(key=lambda r: r["name"].startswith("DECtalk "), reverse=True)
    stats = [dict(**voice, train=0, test=0, excluded=excluded[voice["name"]])
             for voice in inventory if voice["name"] in excluded]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        jobs = {pool.submit(collect_voice, voice, items, reference, folder, batch_size): voice
                for voice in inventory if voice["name"] not in excluded}
        for task in as_completed(jobs):
            stats.append(task.result())
            stats.sort(key=lambda row: row["index"])
            (folder / "collection.json").write_text(json.dumps(stats, indent=2) + "\n")
            recent = task.result()
            print(recent["name"], recent["train"], "aligned training samples;", recent["test"], "held out;",
                  len(stats), "voices attempted", flush=True)
    stats.sort(key=lambda row: row["index"])
    (folder / "collection.json").write_text(json.dumps(stats, indent=2) + "\n")
    print("Total usable training sentences", sum(s["train"] for s in stats), flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("--workers", type=int, default=12)
    cli.add_argument("--batch-size", type=int, default=28)
    args = cli.parse_args()
    run(args.folder, args.workers, args.batch_size)
