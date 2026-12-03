"""Learn a sentence-level synthesis policy using Whisper and paired reference audio."""
import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np
from scipy.io.wavfile import read, write
from scipy.signal import resample_poly

from .speech_render import RATE, STRATEGIES, interpolate, synthesize

SEED = 735063
BASELINE = STRATEGIES[0]
ROOT = Path("artifacts/unified-model")


def load(path):
    return json.loads(path.read_text())


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def features(spectra, durations, voice, voices):
    # Inputs available before synthesis, with no reference-dependent features.
    bands = np.array_split(np.clip(spectra, 0, 8), 8, axis=1)
    stats = [len(durations), sum(durations), np.mean(durations), np.std(durations)]
    for band in bands:
        stats.extend((np.mean(band), np.std(band), np.mean(abs(np.diff(band, axis=-1)))))
    return np.concatenate([stats, np.eye(voices, dtype=np.float32)[voice]]).astype(np.float32)


def predict(network, vocabulary, text, voice):
    import mlx.core as mx

    from .unified_core import speech_inputs

    ids, flags = map(mx.array, speech_inputs(text, 1, vocabulary))
    spectrum, log_duration = network.named_speech(ids, flags, mx.full((len(ids),), voice, dtype=mx.int32))
    return np.asarray(spectrum), np.exp(np.clip(np.asarray(log_duration), -3, 1))


def speech_model(checkpoint):
    from .unified_say_head_study import StyleGroups
    from .unified_say_voice import SayVoice

    vocabulary = load(checkpoint.parent / "vocabulary.json")
    voices = load(checkpoint.parent / "voices.json")
    network = SayVoice(len(vocabulary), len(voices))
    network.voice_adapter = StyleGroups(voices)
    network.load_weights(str(checkpoint))
    return vocabulary, voices, network


def prepare(out, count):
    checkpoint = ROOT / "say-head-study-3f4j32do" / "split-style.safetensors"
    vocabulary, inventory, network = speech_model(checkpoint)
    out.mkdir(parents=True, exist_ok=False)
    cases = load(ROOT / "say-head-eval-1" / "reference.json")
    bank = ROOT / "say-voice-bank-1"
    rng = np.random.default_rng(SEED)
    voices = np.unique([row["voice_index"] for row in cases])
    blocked = {row["text"].lower() for row in cases}
    prompts = list({row["text"].lower(): row for row in load(bank / "prompts.json")
                    if row["split"] == "train" and row["text"].lower() not in blocked}.values())
    if count < 8 or count > len(prompts):
        raise ValueError(f"Training case count must be between 8 and {len(prompts)}")
    speech = {"train": [], "heldout": []}
    for i, index in enumerate(rng.permutation(len(prompts))[:count]):
        voice = int(voices[i % len(voices)])
        entry = inventory[voice]
        prompt = prompts[index]
        speech["train"].append(dict(uid=f"{voice:03d}-{prompt['id']}", voice=entry["name"], voice_index=voice,
                                    text=prompt["text"], id=prompt["id"], files={}))
    speech["heldout"] = cases
    save(out / "protocol.json", dict(
        seed=SEED, checkpoint=str(checkpoint), training_sentences=count,
        heldout_sentences=len(cases), speech_model_frozen=True, strategies=STRATEGIES,
        reward="1 - min(WER, 1.5) + 0.10 * exact - 0.22 * min(reference_distance, 2) - 0.035 * FFT_fraction",
        reference="Fixed-time and average log-mel difference at 256 and 512 FFT points, with duration difference",
        policy="Single decision per sentence. Enumerate verifier rewards for all five actions. "
               "Optimize expected reward under a contextual categorical policy.",
    ))
    for split, rows in speech.items():
        folder = out / split
        (folder / "inputs").mkdir(parents=True)
        if split == "train":
            (folder / "references").mkdir()
            for row in rows:
                row["files"]["say"] = str(folder / "references" / (row["uid"] + ".wav"))
        for row in rows:
            voice = row["voice_index"]
            spectra, duration = predict(network, vocabulary, row["text"], voice)
            fname = folder / "inputs" / (row["uid"] + ".npz")
            np.savez_compressed(fname, spectra=spectra, durations=duration,
                                context=features(spectra, duration, voice, len(inventory)))
            row["input"] = str(fname)
        save(folder / "cases.json", rows)
        print(split, len(rows), "prepared", flush=True)


def audio(path):
    rate, pcm = read(path)
    if rate != RATE:
        raise ValueError(f"Expected {RATE} Hz in {path}")
    return pcm.astype(np.float64) / 32768


def log_mel(signal, fft):
    hop = fft // 4
    padded = np.pad(signal / max(np.sqrt(np.mean(signal**2)), 1e-6), (fft//2, fft//2))
    frames = np.lib.stride_tricks.sliding_window_view(padded, fft)[::hop]
    power = abs(np.fft.rfft(frames * np.hanning(fft)))**2 / fft
    mel = lambda hz: np.log1p(hz / 700)
    edges = np.linspace(mel(60), mel(RATE / 2), 34)
    hz = mel(np.fft.rfftfreq(fft, 1 / RATE))
    lower = (hz - edges[:-2, None]) / (edges[1:-1, None] - edges[:-2, None])
    upper = (edges[2:, None] - hz) / (edges[2:, None] - edges[1:-1, None])
    bank = np.clip(np.minimum(lower, upper), 0, 1)
    bank /= np.maximum(bank.sum(axis=1, keepdims=True), 1e-8)
    return np.log1p(power @ bank.T).T


def reference_distance(candidate, reference, target):
    avg, trajectory = [], []
    for fft, expected in zip((256, 512), target):
        actual = log_mel(candidate, fft)
        avg.append(np.mean(abs(actual.mean(axis=-1) - expected.mean(axis=-1))))
        trajectory.append(np.mean(abs(interpolate(actual, 96) - interpolate(expected, 96))))
    duration = abs(np.log(len(candidate) / len(reference)))
    return float(.65 * np.mean(trajectory) + .35 * np.mean(avg) + .30 * duration)


def capture_reference(row, destination):
    from subprocess import TimeoutExpired
    from tempfile import TemporaryDirectory

    from .unified_say_collect import speak, trim

    with TemporaryDirectory(dir=destination.parent) as scratch:
        scratch = Path(scratch)
        try:
            pcm = speak(row["voice"], [{"text": row["text"]}], scratch)[0]
        except TimeoutExpired:
            pcm = speak(row["voice"], [{"text": row["text"]}], scratch)[0]
        pcm = np.clip(resample_poly(trim(pcm).astype(np.float64), 1, 2), -32768, 32767)
        finished = scratch / "normalized.wav"
        write(finished, RATE, np.rint(pcm).astype("<i2"))
        finished.replace(destination)


def verify(folder, threads, device="cpu"):
    rows = load(folder / "cases.json")
    output = folder / "rollouts.jsonl"
    verified = set()
    if output.exists():
        for line in output.read_text().splitlines():
            verified.add(json.loads(line)["uid"])
    pending = [row for row in rows if row["uid"] not in verified]
    if not pending:
        print(folder.name, len(rows), "already graded", flush=True)
        return

    import torch
    import whisper

    from .unified_say_diagnostic_asr import edits, tokens

    torch.set_num_threads(threads)
    model = whisper.load_model(str(Path.home() / ".cache/whisper/base.en.pt"), device="cpu")
    if device == "mps":
        model.alignment_heads = model.alignment_heads.to_dense()
        model.to(device)

    def transcribe(wave):
        resampled = resample_poly(wave.astype(np.float32), 640, 441)
        with torch.inference_mode():
            result = model.transcribe(resampled, language="en", fp16=False, temperature=0,
                                      condition_on_previous_text=False, verbose=None)
        return result["text"].strip()

    retain_audio = folder.name == "heldout"
    if retain_audio:
        (folder / "renders").mkdir(exist_ok=True)
    for i, row in enumerate(pending, len(verified) + 1):
        expected = tokens(row["text"])
        path = Path(row["files"]["say"])
        if not path.is_file():
            capture_reference(row, path)
        reference = audio(path)
        target = [log_mel(reference, fft) for fft in (256, 512)]
        teacher_text = transcribe(reference) if retain_audio else None
        with np.load(row["input"]) as data:
            spectra, durations = data["spectra"], data["durations"]
        trials = []
        baseline_cost = None
        for strategy in STRATEGIES:
            begin = perf_counter()
            signal, transforms = synthesize(spectra, durations, strategy)
            seconds = perf_counter() - begin
            pcm = np.rint(signal * 32767).astype("<i2")
            wav_path = None
            if retain_audio:
                wav_path = folder / "renders" / (row["uid"] + "-" + strategy + ".wav")
                write(wav_path, RATE, pcm)
            signal = pcm.astype(np.float64) / 32768
            transcript = transcribe(signal)
            distance = reference_distance(signal, reference, target)
            counts = edits(expected, tokens(transcript))
            wer = counts["errors"] / counts["words"]
            if strategy == BASELINE:
                baseline_cost = transforms
            reward = 1 - min(wer, 1.5) + .10 * (wer == 0) - .22 * min(distance, 2) - .035 * transforms / baseline_cost
            trials.append(dict(strategy=strategy, transcript=transcript, **counts, reward=reward,
                               reference_distance=distance, transforms=transforms, seconds=seconds,
                               audio_seconds=len(signal) / RATE, wav=str(wav_path) if wav_path else None))
        record = dict(uid=row["uid"], voice=row["voice"], text=row["text"], teacher_transcript=teacher_text,
                      inputs=row["input"], trials=trials)
        if teacher_text is not None:
            record["teacher_edits"] = edits(expected, tokens(teacher_text))
        with output.open("a") as file:
            file.write(json.dumps(record) + "\n")
        if i % 8 == 0 or i == len(rows):
            print(folder.name, i, "/", len(rows), "sentences graded across all strategies", flush=True)


def routing_scores(context, params):
    normalized = np.clip((context - params["mean"]) / params["scale"], -5, 5)
    logits = np.tanh(normalized @ params["hidden"] + params["bias"]) @ params["output"] + params["prior"]
    return np.where(params["allowed"], logits, -np.inf) if "allowed" in params else logits


def data(folder):
    rows = [json.loads(line) for line in (folder / "rollouts.jsonl").read_text().splitlines()]
    assert {row["uid"] for row in rows} == {row["uid"] for row in load(folder / "cases.json")}
    assert all(tuple(trial["strategy"] for trial in row["trials"]) == STRATEGIES for row in rows)
    contexts = []
    for row in rows:
        with np.load(row["inputs"]) as saved:
            contexts.append(saved["context"])
    return rows, np.array(contexts)


def train(context, rewards, out, *, weights=None, allowed=None, strategies=STRATEGIES):
    import torch

    torch.manual_seed(SEED)
    torch.set_num_threads(2)
    x = torch.from_numpy(context)
    mean = x.mean(dim=0)
    scale = x.std(dim=0).clamp_min(.08)
    x = ((x - mean) / scale).clamp(-5, 5)
    values = torch.tensor(rewards, dtype=torch.float32)
    weights = torch.ones(len(x)) if weights is None else torch.as_tensor(weights, dtype=torch.float32)
    weights = weights / weights.sum()
    allowed = np.ones(len(strategies), dtype=bool) if allowed is None else np.asarray(allowed, dtype=bool)
    active = torch.from_numpy(allowed)
    # Every action's reward is available, so calculate the exact categorical policy gradient.
    net = torch.nn.Sequential(torch.nn.Linear(x.shape[1], 24), torch.nn.Tanh(), torch.nn.Linear(24, len(strategies)))
    torch.nn.init.zeros_(net[2].weight)
    torch.nn.init.zeros_(net[2].bias)
    opt = torch.optim.AdamW(net.parameters(), lr=.018, weight_decay=.02)
    trace = []
    for step in range(240):
        log = net(x)[:, active].log_softmax(dim=1)
        prob = log.exp()
        expected = (weights * (prob * values[:, active]).sum(dim=1)).sum()
        entropy = -(weights * (prob * log).sum(dim=1)).sum()
        loss = -expected - .035 * entropy
        opt.zero_grad()
        loss.backward()
        opt.step()
        if step in (0, 29, 59, 119, 179, 239):
            trace.append(dict(step=step+1, reward=expected.item(), entropy=entropy.item()))
    params = dict(mean=mean.numpy(), scale=scale.numpy(), hidden=net[0].weight.detach().numpy().T,
                  bias=net[0].bias.detach().numpy(), output=net[2].weight.detach().numpy().T,
                  prior=net[2].bias.detach().numpy(), allowed=allowed)
    np.savez(out / "policy.npz", **params, strategies=np.array(strategies))
    save(out / "training-trace.json", trace)
    return params


def statistics(trials):
    return dict(
        errors=sum(row["errors"] for row in trials), words=sum(row["words"] for row in trials),
        exact=sum(row["errors"] == 0 for row in trials), sentences=len(trials),
        distance=float(np.mean([r["reference_distance"] for r in trials])),
        transforms=sum(r["transforms"] for r in trials),
        render_seconds=sum(r["seconds"] for r in trials),
        reward=float(np.mean([r["reward"] for r in trials])),
        frequency={strategy: sum(r["strategy"] == strategy for r in trials) for strategy in STRATEGIES},
    )


def read_policy(out, strategies=STRATEGIES):
    with np.load(out / "policy.npz") as artifact:
        if tuple(artifact["strategies"]) != strategies:
            raise ValueError("Saved policy strategy order does not match the renderer")
        return {name: artifact[name] for name in artifact.files if name != "strategies"}


def benchmark(out, repeats=5):
    tasks = load(out / "audio.json")
    fixed = load(out / "summary.json")["train_best_fixed"]
    route_names = ("baseline", "fixed", "fast_griffin", "policy")
    measurements = {route: [] for route in route_names}
    rng = np.random.default_rng(SEED)
    params = read_policy(out)
    checkpoint = Path(load(out / "protocol.json")["checkpoint"])
    voices = len(load(checkpoint.parent / "voices.json"))
    for row in tasks:
        with np.load(row["input"]) as data:
            spectra, duration = data["spectra"], data["durations"]
        actions = dict(baseline=BASELINE, fixed=fixed, fast_griffin="griffin-12", policy=row["strategy"])
        for strategy in set(actions.values()):
            synthesize(spectra, duration, strategy)
        samples = {route: [] for route in route_names}
        for _ in range(repeats):
            for route in rng.permutation(route_names):
                begin = perf_counter()
                strategy = actions[route]
                if route == "policy":
                    context = features(spectra, duration, row["voice_index"], voices)
                    strategy = STRATEGIES[routing_scores(context, params).argmax()]
                    if strategy != row["strategy"]:
                        raise ValueError("Policy replay differs from the evaluated action")
                synthesize(spectra, duration, strategy)
                samples[route].append(perf_counter() - begin)
        for route, values in samples.items():
            measurements[route].append(float(np.median(values)))
    summary = {route: dict(median_ms=1000 * float(np.median(values)),
                           total_seconds=float(np.sum(values))) for route, values in measurements.items()}
    save(out / "renderer-benchmark.json", dict(repeats=repeats, cases=len(tasks),
        scope="Warm CPU rendering from cached acoustic predictions, including policy features and forward pass",
        results=summary))
    print(summary, flush=True)


def fit(out):
    train_rows, train_x = data(out / "train")
    train_r = np.array([[trial["reward"] for trial in row["trials"]] for row in train_rows])
    params = train(train_x, train_r, out)
    constant = int(train_r.mean(axis=0).argmax())
    held, held_x = data(out / "heldout")
    held_r = np.array([[trial["reward"] for trial in row["trials"]] for row in held])
    routes = routing_scores(held_x, params).argmax(axis=1)
    choices = {strategy: np.full(len(held), i) for i, strategy in enumerate(STRATEGIES)}
    choices.update({"trained-policy": routes, "train-best-fixed": np.full(len(held), constant),
                    "oracle-on-heldout": held_r.argmax(axis=1)})
    stats = {key: statistics([row["trials"][index] for row, index in zip(held, picks)])
             for key, picks in choices.items()}
    stats["say"] = {key: sum(row["teacher_edits"][key] for row in held) for key in ("errors", "words")}
    stats["say"]["exact"] = sum(row["teacher_edits"]["errors"] == 0 for row in held)
    save(out / "summary.json", dict(train_best_fixed=STRATEGIES[constant],
                                   train_reward_means=dict(zip(STRATEGIES, train_r.mean(axis=0))),
                                   heldout=stats))
    cases = {row["uid"]: row for row in load(out / "heldout" / "cases.json")}
    audio_rows = []
    for idx, row in enumerate(held):
        case = dict(cases[row["uid"]])
        case["files"].update({label: row["trials"][choices[label][idx]]["wav"] for label in
                              (BASELINE, "trained-policy", "train-best-fixed")})
        case["strategy"] = STRATEGIES[routes[idx]]
        audio_rows.append(case)
    save(out / "audio.json", audio_rows)
    print(json.dumps(stats, indent=2), flush=True)


def render(out, text, voice, destination, strategy=None):
    checkpoint = Path(load(out / "protocol.json")["checkpoint"])
    vocab, voices, network = speech_model(checkpoint)
    lookup = {item["name"]: i for i, item in enumerate(voices)}
    if voice not in lookup:
        raise ValueError(f"Unknown voice {voice}")
    index = lookup[voice]
    spectra, duration = predict(network, vocab, text, index)
    if strategy is None:
        params = read_policy(out)
        context = features(spectra, duration, index, len(voices))
        strategy = STRATEGIES[routing_scores(context, params).argmax()]
    signal, work = synthesize(spectra, duration, strategy)
    write(destination, RATE, np.rint(signal * 32767).astype("<i2"))
    print(strategy, work, "frame transforms", destination)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    actions = cli.add_subparsers(dest="action", required=True)
    prep = actions.add_parser("prepare")
    prep.add_argument("out", type=Path)
    prep.add_argument("--count", type=int, default=56)
    score = actions.add_parser("verify")
    score.add_argument("folder", type=Path)
    score.add_argument("--threads", type=int, default=3)
    score.add_argument("--device", choices=("cpu", "mps"), default="cpu")
    learn = actions.add_parser("fit")
    learn.add_argument("out", type=Path)
    timing = actions.add_parser("benchmark")
    timing.add_argument("out", type=Path)
    speak = actions.add_parser("render")
    speak.add_argument("out", type=Path)
    speak.add_argument("text")
    speak.add_argument("voice")
    speak.add_argument("destination", type=Path)
    speak.add_argument("--strategy", choices=STRATEGIES)
    options = cli.parse_args()
    if options.action == "prepare":
        prepare(options.out, options.count)
    elif options.action == "verify":
        verify(options.folder, options.threads, options.device)
    elif options.action == "fit":
        fit(options.out)
    elif options.action == "benchmark":
        benchmark(options.out)
    else:
        render(options.out, options.text, options.voice, options.destination, options.strategy)
