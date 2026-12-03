"""Train a suffix-only spectral and duration correction on the frozen sentence model."""
import argparse
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import subprocess
import sys

import numpy as np
from scipy.io.wavfile import write
import torch
import torch.nn.functional as F
from torch import nn

from media_library.unified_speech_strategy import load, save
from media_library.unified_speech_word_repair import RATE, tokenise
from .final_stop_shape import pcm
from .standalone_context_generalization import SOURCE
from .standalone_ending_swap import FADE

SHAPE = (32, 24)
SEEDS = (4221, 4224)
STEPS = 360
PHONES = ("p", "t", "k", "b", "d", "g", "f", "v", "s", "z", "S", "Z", "T", "D", "tS", "dZ",
          "m", "n", "N", "l", "r", "R", "w", "j", "h")
VARIANTS = ("uniform", "coda", "timing", "coda_timing")
CODA_CONTRASTS = {
    "farm": ("f", "ɑːɹ", "m"), "yard": ("j", "ɑːɹ", "d"),
    "shop": ("ʃ", "ɑː", "p"), "wall": ("w", "ɔː", "l"),
    "lake": ("l", "eɪ", "k"), "gate": ("ɡ", "eɪ", "t"),
}


class Repair(nn.Module):
    def __init__(self):
        super().__init__()
        count = int(np.prod(SHAPE))
        self.net = nn.Sequential(nn.Linear(count + len(PHONES) + 6, 128), nn.SiLU(),
                                 nn.Linear(128, 128), nn.SiLU())
        self.spectrum = nn.Linear(128, count)
        self.duration = nn.Linear(128, 1)
        nn.init.zeros_(self.spectrum.weight)
        nn.init.zeros_(self.spectrum.bias)
        nn.init.zeros_(self.duration.weight)
        nn.init.zeros_(self.duration.bias)

    def forward(self, x):
        y = self.net(x)
        return self.spectrum(y).reshape(-1, *SHAPE), self.duration(y).flatten()


def archived_model(panel):
    source = SOURCE.resolve()
    if sha256((source / "weights.pt").read_bytes()).hexdigest() != load(panel / "protocol.json")["sha256"]:
        raise ValueError("Source checkpoint changed")
    sys.path.insert(0, str(source))
    module = import_module("synth6000")
    return source, module, module.Synth()


def phones(word):
    surface = subprocess.check_output(["espeak-ng", "-q", "-v", "en-us", "-x", "--sep=|", word], text=True)
    return tuple(p.strip("' ,") for p in surface.strip().split("|"))


def coda_features(form):
    suffix = []
    for phone in reversed(form):
        if phone not in PHONES:
            break
        suffix.append(phone)
    return [float(phone in suffix) for phone in PHONES]


def coarse(x):
    return F.adaptive_avg_pool2d(x[None, None], SHAPE)[0, 0]


def envelope(n):
    t = torch.linspace(0, 1, n)
    return (.5 - .5 * torch.cos(torch.pi * ((t - .24) / .25).clamp(0, 1)))


def replace_ending(original, candidate, cut):
    if min(len(original), len(candidate)) - cut <= FADE:
        raise ValueError("The final word is too short for the matched transition")
    tail = candidate[cut:].copy()
    ramp = .5 - .5 * np.cos(np.linspace(0, np.pi, FADE))
    tail[:FADE] = np.rint((1 - ramp) * original[cut:cut + FADE] + ramp * tail[:FADE])
    return np.concatenate((original[:cut], tail))


def features(spectrum, duration, voice, form, question):
    return torch.cat((coarse(spectrum).flatten(), torch.tensor([
        *coda_features(form), *[float(voice == i) for i in range(4)],
        np.log(float(duration)), float(question)
    ], dtype=torch.float32)))


@torch.inference_mode()
def acoustic(module, model, row):
    ids, flags = module.inputs(row["text"])
    voice = row["voice_index"]
    spectral, times = model.model(ids, flags, torch.full_like(ids[:, 0], voice))
    return spectral, times.clamp(.06, 1.5)


def freeze_data(panel, out):
    source, module, model = archived_model(panel)
    out.mkdir(parents=True, exist_ok=False)
    cases = load(panel / "audio.json")
    hold = {tokenise(r["text"])[-1] for r in cases}
    rows = [r for r in load(source / "manifest.json") if r["split"] == "train"]
    words = sorted({tokenise(r["text"])[-1] for r in rows} | hold)
    lexicon = {w: phones(w) for w in words}
    selected = []
    for word in words:
        if word in hold:
            continue
        eligible = [r for r in rows if tokenise(r["text"])[-1] == word]
        eligible.sort(key=lambda r: sha256(("coda-fit-1:" + r["id"]).encode()).digest())
        selected.extend(eligible[:210])
    feeds, residuals, ratios, validation, manifest = [], [], [], [], []
    for i, row in enumerate(selected):
        voice = row["voice"]
        tokens = tokenise(row["text"])
        word = tokens[-1]
        spec, durations = acoustic(module, model, dict(row, voice_index=voice))
        original = model.bank.correct(spec[-2:], " ".join(tokens[-2:]), voice)[-1]
        path = source / "aligned" / f"{row['id']}-{voice}.npz"
        with np.load(path) as teacher:
            target = torch.from_numpy(teacher["s"][-1].astype(np.float32))
            actual = float(teacher["d"][-1])
        feeds.append(features(original, durations[-1], voice, lexicon[word], row["text"].endswith("?")))
        residuals.append(coarse(target - original))
        ratios.append(np.log(actual / float(durations[-1])))
        val = int(sha256(("coda-validation-1:" + row["id"]).encode()).hexdigest(), 16) % 5 == 0
        validation.append(val)
        manifest.append(dict(id=row["id"], voice=voice, word=word, path=str(path), validation=val))
        if (i + 1) % 400 == 0:
            print(i + 1, "/", len(selected), "final-word controls", flush=True)
    torch.save(dict(x=torch.stack(feeds), y=torch.stack(residuals), ratio=torch.tensor(ratios, dtype=torch.float32),
                    validation=torch.tensor(validation)), out / "training-data.pt")
    save(out / "training-manifest.json", manifest)
    save(out / "protocol.json", dict(
        correction_training_rows=len(manifest), final_words_excluded_from_correction=sorted(hold),
        base_checkpoint_sha256=load(panel / "protocol.json")["sha256"], espeak_phones=lexicon,
        fit_seeds=SEEDS, updates=STEPS, shape=SHAPE,
        teacher="Archived word-aligned 11,025 Hz synthetic training spectrograms and durations.",
        coda_loss="Increased loss weight in the latter part of the word only for targets with a "
                  "pronunciation-final consonant. No measured coda boundary supplied.",
        split="The correction never trains on the seven evaluation words in final position. The original "
              "6,000-sentence model and spectral detail bank have seen those words.",
    ))


def fit(out):
    torch.use_deterministic_algorithms(True)
    data = torch.load(out / "training-data.pt", weights_only=True)
    x, y, ratio = (data[k] for k in ("x", "y", "ratio"))
    train = torch.where(~data["validation"])[0]
    val = torch.where(data["validation"])[0]
    mean, std = x[train].mean(0), x[train].std(0).clamp_min(.06)
    coda_start = int(np.prod(SHAPE))
    phone_data = x[:, coda_start:coda_start + len(PHONES)]
    has_coda = phone_data.sum(1) > 0
    x = (x - mean) / std
    mask = envelope(SHAPE[1])
    late = (torch.linspace(0, 1, SHAPE[1]) - .52).clamp_min(0) / .48
    logs = []
    for seed in SEEDS:
        for arm in ("uniform", "coda"):
            torch.manual_seed(seed)
            sampler = torch.Generator().manual_seed(seed + 11)
            model = Repair()
            optimizer = torch.optim.AdamW(model.parameters(), lr=.0015)
            for _ in range(STEPS):
                indices = train[torch.randint(len(train), (48,), generator=sampler)]
                delta, length = model(x[indices])
                weights = (1 + 3 * late * has_coda[indices, None]) if arm == "coda" else torch.ones(len(indices), SHAPE[1])
                weights = weights[:, None, :]
                error = (mask * delta - y[indices]).square()
                loss = (error * weights).mean() / weights.mean() + .4 * F.mse_loss(length, ratio[indices])
                optimizer.zero_grad()
                loss.backward()
                optimizer.step()
            with torch.inference_mode():
                delta, length = model(x[val])
                error = (delta * mask - y[val]).square()
                logs.append(dict(seed=seed, arm=arm, val_rmse=float(error.mean().sqrt()),
                                 val_tail_rmse=float(error[:, :, -8:].mean().sqrt()),
                                 val_length_rmse=float(F.mse_loss(length, ratio[val]).sqrt())))
            torch.save(dict(weights=model.state_dict(), mean=mean, std=std), out / f"{arm}-{seed}.pt")
            print(logs[-1], flush=True)
    save(out / "fit.json", logs)
    protocol = load(out / "protocol.json")
    support = dict(zip(PHONES, phone_data[train].sum(0).int().tolist(), strict=True))
    coverage = {
        word: {phone: support[phone] for phone, active in
               zip(PHONES, coda_features(protocol["espeak_phones"][word]), strict=True) if active}
        for word in protocol["final_words_excluded_from_correction"]
    }
    save(out / "validation-and-support.json", dict(
        train=len(train), validation=len(val), fit=logs, correction_training_coda_support=coverage,
        uncorrected=dict(rmse=float(y[val].square().mean().sqrt()),
                         tail_rmse=float(y[val, :, -8:].square().mean().sqrt()),
                         length_rmse=float(ratio[val].square().mean().sqrt())),
    ))


@torch.inference_mode()
def render(panel, out):
    _, module, model = archived_model(panel)
    lexicon = load(out / "protocol.json")["espeak_phones"]
    models = {}
    for seed in SEEDS:
        for arm in ("uniform", "coda"):
            archive = torch.load(out / f"{arm}-{seed}.pt", weights_only=True)
            net = Repair().eval()
            net.load_state_dict(archive["weights"])
            models[arm, seed] = net, archive["mean"], archive["std"]
    rows, cuts = [], []
    for row in load(panel / "audio.json"):
        uid, text, voice = row["uid"], row["text"], row["voice_index"]
        spec, duration = acoustic(module, model, row)
        spec = model.bank.correct(spec, text, voice)
        lengths = (duration * RATE / module.hop).round().int().tolist()
        cut = round((sum(lengths[:-1]) - .5) * module.hop)

        def synth(spectra, steps):
            magnitude = module.expand(spectra, steps)
            wave = module.norm(module.waveform(magnitude, (magnitude.shape[1] - 1) * module.hop / RATE))
            wave = module.apply_gain(wave, model.gain[str(voice)]["alpha"])
            return np.rint(32767 * np.clip(wave, -1, 1)).astype(np.int16)

        base = pcm(row["files"]["full"])
        if not np.array_equal(base, synth(spec, lengths)):
            raise ValueError(f"Unmodified full renderer differs on {uid}")
        form = lexicon[tokenise(text)[-1]]
        x = features(spec[-1], duration[-1], voice, form, text.endswith("?"))
        files = {"full": row["files"]["full"]}
        for seed in SEEDS:
            for variant in VARIANTS:
                arm = "uniform" if variant == "uniform" else "coda"
                net, mean, std = models[arm, seed]
                residual, ratio = net(((x - mean) / std)[None])
                output, lengths_new = spec.clone(), lengths.copy()
                if variant != "timing":
                    correction = F.interpolate(residual[None], spec.shape[-2:], mode="bilinear",
                                               align_corners=False)[0, 0]
                    output[-1] = (spec[-1] + envelope(spec.shape[-1]) * correction.clamp(-1.5, 1.5)).clamp_min(0)
                if variant in ("timing", "coda_timing"):
                    lengths_new[-1] = max(3, round(lengths[-1] * ratio[0].clamp(-.35, .35).exp().item()))
                candidate = synth(output, lengths_new)
                path = out / f"{uid}-{variant}-{seed}.wav"
                write(path, RATE, replace_ending(base, candidate, cut))
                files[f"{variant}-{seed}"] = str(path)
        rows.append(dict(row, files=files))
        cuts.append(dict(uid=uid, cut=cut))
        if len(rows) % 12 == 0:
            print(len(rows), "utterances rendered", flush=True)
    save(out / "audio.json", rows)
    save(out / "cuts.json", cuts)


def grade(panel, out, judge):
    from media_library.unified_say_diagnostic_asr import recognize_ctc
    from media_library.unified_speech_fresh_benchmark import whisper_grades

    rows = load(out / "audio.json")
    prior = [r for r in load(panel / f"{judge}.json") if r["arm"] == "full"]
    fresh = [dict(r, files={k: v for k, v in r["files"].items() if k != "full"}) for r in rows]
    if judge == "whisper":
        raw = out / "whisper-new.json"
        try:
            whisper_grades(fresh, raw, "base.en.pt", "mps")
        except RuntimeError:
            whisper_grades(fresh, raw, "base.en.pt", "cpu")
        newer = load(raw)
    else:
        newer = recognize_ctc(fresh, batch_exact_lengths=True)
    save(out / f"{judge}.json", prior + newer)


def phone_audit(out, stock):
    from .phone_contrast_score import run

    folder = out / "phone-crops"
    folder.mkdir(exist_ok=True)
    cuts = {r["uid"]: r["cut"] for r in load(out / "cuts.json")}
    stock_rows = {r["uid"]: r["files"]["stock"] for r in load(stock / "audio.json")}
    stock_cuts = {r["uid"]: r["stock_cut"] for r in load(stock / "receipts.json")}
    silence = round(.08 * RATE)
    crops = []
    for row in load(out / "audio.json"):
        uid = row["uid"]
        word = tokenise(row["text"])[-1]
        if uid not in stock_rows or word not in CODA_CONTRASTS:
            continue
        files = {}
        for arm, path in dict(row["files"], stock=stock_rows[uid]).items():
            cut = stock_cuts[uid] if arm == "stock" else cuts[uid]
            clip = folder / f"{uid}-{arm}.wav"
            write(clip, RATE, np.pad(pcm(path)[cut:], (silence, silence)))
            files[arm] = str(clip)
        expected = list(CODA_CONTRASTS[word])
        crops.append(dict(row, word=word, alternate=f"{word} without its final phoneme",
                          expected=expected, competitor=expected[:-1], prefix_options=[[]], files=files))
    save(folder / "audio.json", crops)
    run(folder, folder, out / "phone-contrasts", synthetic_only=True, match_arm="full",
        exact_lengths=True, audit_outputs=True)


def summarize(out):
    rows = {r["uid"]: r for r in load(out / "audio.json")}
    cuts = {r["uid"]: r["cut"] for r in load(out / "cuts.json")}
    endings = {}
    report = {}
    for uid, row in rows.items():
        base = pcm(row["files"]["full"])
        for arm, path in row["files"].items():
            audio = pcm(path)
            if not np.array_equal(base[:cuts[uid]], audio[:cuts[uid]]):
                raise ValueError(f"Generated prefix changed for {uid} / {arm}")
            if arm.startswith(("uniform", "coda-")) and len(base) != len(audio):
                raise ValueError(f"Spectral-only arm has a duration mismatch on {uid} / {arm}")
    for judge in ("whisper", "grapheme"):
        grades = {(r["uid"], r["arm"]):r for r in load(out / f"{judge}.json")}
        if set(grades) != {(uid, arm) for uid, row in rows.items() for arm in row["files"]}:
            raise ValueError(f"Missing grade in {judge}")
        endings[judge] = {(uid, arm): tokenise(r["transcript"])[-1:] == tokenise(rows[uid]["text"])[-1:]
                          for (uid, arm), r in grades.items()}
        report[judge] = grades
    groups = {"all": list(rows), "Ava": [uid for uid, r in rows.items() if r["voice_index"] == 1],
              "Nathan_and_Daniel": [uid for uid, r in rows.items() if r["voice_index"] != 1]}
    for uid, row in rows.items():
        groups.setdefault(f"word:{tokenise(row['text'])[-1]}", []).append(uid)
    by_group = {}
    for group, ids in groups.items():
        arms = {}
        for arm in next(iter(rows.values()))["files"]:
            joint = [all(endings[j][uid, arm] for j in endings) for uid in ids]
            base = [all(endings[j][uid, "full"] for j in endings) for uid in ids]
            arms[arm] = dict(cases=len(ids), joint_final=sum(joint),
                             joint_rescued=sum(a and not b for a, b in zip(joint, base)),
                             joint_regressed=sum(b and not a for a, b in zip(joint, base)),
                             judges={judge: dict(final=sum(endings[judge][uid, arm] for uid in ids),
                                                 exact=sum(g[uid, arm]["errors"] == 0 for uid in ids),
                                                 errors=sum(g[uid, arm]["errors"] for uid in ids))
                                     for judge, g in report.items()})
        by_group[group] = arms
    save(out / "scores.json", by_group)
    print({k: (v["joint_final"], v["joint_rescued"], v["joint_regressed"])
           for k, v in by_group["all"].items()}, flush=True)
    example = rows["action-04-1-question"]
    order = ("full", "uniform-4221", "coda-4221", "timing-4221", "coda_timing-4221")
    pause = np.zeros(round(.5 * RATE), dtype=np.int16)
    write(out / "listen-coda-repair.wav", RATE, np.concatenate([
        part for arm in order for part in (pcm(example["files"][arm]), pause)
    ]))
    save(out / "listening.json", dict(uid=example["uid"], text=example["text"], order=order))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=("data", "fit", "render", "whisper", "grapheme", "phones", "summarize"))
    parser.add_argument("panel", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--stock", type=Path)
    args = parser.parse_args()
    stage = args.stage
    if stage == "data":
        freeze_data(args.panel, args.out)
    elif stage == "fit":
        fit(args.out)
    elif stage == "render":
        render(args.panel, args.out)
    elif stage == "summarize":
        summarize(args.out)
    elif stage == "phones":
        if args.stock is None:
            parser.error("the phones stage requires --stock from the matched ending swap")
        phone_audit(args.out, args.stock)
    else:
        grade(args.panel, args.out, stage)
