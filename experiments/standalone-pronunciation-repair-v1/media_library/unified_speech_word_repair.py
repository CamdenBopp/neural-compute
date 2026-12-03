"""Repair known-word speech with a learned acoustic anchor and a recorded-unit control."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import re
from time import perf_counter

import numpy as np
from scipy.io.wavfile import read, write
from scipy.signal import resample_poly

from .speech_render import FFT, HOP, RATE, interpolate, synthesize
from .unified_speech_strategy import ROOT, load, save

PRIOR = ROOT / "speech-strategy-confirm-1"
BANK = ROOT / "say-voice-bank-1"
VOCABULARY = ROOT / "say-head-study-3f4j32do" / "vocabulary.json"
SEED = 651286
FRAMES = 48
ARMS = ("fixed-anchor", "learned-anchor", "recorded-units")


def inventory():
    return load(VOCABULARY), load(VOCABULARY.parent / "voices.json")


def tokenise(text):
    return re.findall("[a-z]+", text.lower())


def normalized(signal):
    level = np.sqrt(np.mean(signal**2))
    scale = min(.085 / max(level, 1e-7), .92 / max(np.max(abs(signal)), 1e-7))
    return signal * scale


def emit(path, signal):
    write(path, RATE, np.rint(np.clip(signal, -1, 1)*32767).astype("<i2"))


def capture(out):
    from subprocess import TimeoutExpired
    from tempfile import TemporaryDirectory

    from .unified_say_collect import speak, trim

    vocab, voices = inventory()
    examples = load(PRIOR / "heldout" / "cases.json")
    selected = sorted({r["voice_index"] for r in examples})
    out.mkdir(parents=True, exist_ok=True)
    folder = out / "captures"
    folder.mkdir(exist_ok=True)

    def batch(voice, start):
        dest = folder / f"{voice:03d}-{start:03d}.npz"
        if dest.exists():
            return
        words = vocab[start:start+7]
        items = [{"text": word+"."} for word in words]
        name = voices[voice]["name"]
        with TemporaryDirectory() as scratch:
            path = Path(scratch)
            try:
                clips = speak(name, items, path)
            except (ValueError, TimeoutExpired):
                clips = []
                for item in items:
                    try:
                        clips.extend(speak(name, [item], path))
                    except TimeoutExpired:
                        clips.extend(speak(name, [item], path))
        assert len(clips) == len(items)
        units = {}
        for word, clip in zip(words, clips):
            unit = normalized(resample_poly(trim(clip).astype(np.float64), 1, 2) / 32768)
            units[word] = np.rint(unit * 32767).astype("<i2")
        atomic = dest.with_suffix(".writing.npz")
        np.savez_compressed(atomic, **units)
        atomic.replace(dest)
        print(name, start+len(words), "/", len(vocab), "words", flush=True)

    batches = [(i, k) for i in selected for k in range(0, len(vocab), 7)]
    with ThreadPoolExecutor(max_workers=6) as pool:
        for result in pool.map(lambda args: batch(*args), batches):
            pass
    save(out / "voices.json", selected)
    save(out / "protocol.json", dict(seed=SEED, source="Local macOS say, isolated words only",
       checkpoint=load(PRIOR/"protocol.json")["checkpoint"], anchor_renders=list(ARMS),
       vocabulary=len(vocab), voices=[voices[i]["name"] for i in selected],
       training=str(BANK), evaluation_manifest=str(PRIOR/"heldout"/"cases.json"),
       anchor_timing="Fixed and learned spectral corrections preserve the original predicted lengths.",
       unit_timing="Recorded-unit control keeps native word lengths with short joins."))


def units(out):
    samples = {}
    for path in sorted((out/"captures").glob("[0-9]*-[0-9]*.npz")):
        voice = int(path.stem.split("-")[0])
        if "writing" in path.name:
            continue
        with np.load(path) as bundle:
            samples.update({(voice, word):bundle[word] for word in bundle.files})
    return samples


def unit_spectrum(pcm):
    signal = pcm.astype(np.float64) / 32768
    padded = np.pad(signal, FFT//2, mode="reflect")
    frames = np.lib.stride_tricks.sliding_window_view(padded, FFT)[::HOP]
    window = np.hanning(FFT+1)[:-1]
    spectrum = np.log1p(8*abs(np.fft.rfft(frames*window))).T
    return interpolate(spectrum, FRAMES).astype(np.float32)


def anchors(samples, vocabulary, voices):
    table = np.zeros((len(voices), len(vocabulary), FFT//2+1, FRAMES), dtype=np.float32)
    index = {word:i for i, word in enumerate(vocabulary)}
    for (voice, word), pcm in samples.items():
        table[voice,index[word]] = unit_spectrum(pcm)
    return table


def time_scale(signal, target):
    """Compress or stretch short words by matching their overlapping waveform segments."""
    frame = min(round(.024 * RATE), len(signal)//2, target//2)
    source_end, target_end = len(signal)-frame, target-frame
    if target == len(signal):
        return signal
    positions = [*range(0, target_end, frame//2), target_end]
    output = np.empty(target, dtype=np.float64)
    output[:frame] = signal[:frame]
    previous = 0
    for offset in positions[1:]:
        overlap = previous+frame-offset
        desired = round(offset * source_end / target_end)
        if offset == target_end:
            best = source_end
        else:
            radius = round(.005 * RATE)
            choices = np.arange(max(0,desired-radius), min(source_end,desired+radius)+1)
            sections = np.lib.stride_tricks.sliding_window_view(signal, overlap)[choices]
            tail = output[offset:offset+overlap]
            correlation = np.einsum("ij,j->i", sections, tail)
            energy = np.einsum("ij,ij->i", sections, sections) * np.dot(tail, tail)
            matching = correlation / np.sqrt(np.maximum(energy, 1e-20))
            best = choices[np.argmax(matching - .03 * abs(choices-desired)/radius)]
        patch = signal[best:best+frame]
        fade = .5 - .5*np.cos(np.linspace(0,np.pi,overlap))
        output[offset:offset+overlap] = output[offset:offset+overlap]*(1-fade)+patch[:overlap]*fade
        output[offset+overlap:offset+frame] = patch[overlap:]
        previous = offset
    return output


def original_word_samples(durations):
    """Use the original renderer's frame rounding and sentence-length convention."""
    lengths = np.array([max(3, round(d * RATE / HOP)) * HOP
                        for d in np.clip(durations, .06, 1.4)], dtype=int)
    lengths[-1] -= HOP
    return lengths


def scale_with_edges(signal, target):
    edge = min(round(.071 * RATE), len(signal)//4, target//3)
    middle = time_scale(signal[edge:-edge], target - 2 * edge)
    return np.concatenate((signal[:edge], middle, signal[-edge:]))


def original_pace(text, samples, voice, durations, protect_edges=True):
    words = tokenise(text)
    if len(words) != len(durations):
        raise ValueError("Provide one original duration per word")
    scale = scale_with_edges if protect_edges else time_scale
    clips = []
    for word, length in zip(words, original_word_samples(durations)):
        source = samples[voice, word].astype(np.float64) / 32768
        placed = scale(source, int(length)).copy()
        # Keep the word boundaries at their exact sample positions.
        edge = min(round(.003 * RATE), len(placed)//8)
        ramp = .5 - .5*np.cos(np.linspace(0, np.pi, edge))
        placed[:edge] *= ramp
        placed[-edge:] *= ramp[::-1]
        clips.append(placed)
    return normalized(np.concatenate(clips))


def join(samples, words, voice, pauses=(), durations=None):
    pieces = []
    for i, word in enumerate(words):
        part = samples[voice, word].astype(np.float64) / 32768
        if durations is not None:
            planned = .80 * durations[i] * RATE + .20 * len(part)
            target = round(np.clip(planned, .58*len(part), 1.18*len(part)))
            part = time_scale(part, target)
        if not pieces:
            pieces.append(part)
            continue
        if i-1 in pauses:
            pieces.extend((np.zeros(round(.09 * RATE)), part))
            continue
        edge = min(round(.009 * RATE), len(pieces[-1])//5, len(part)//5)
        fade = np.linspace(0, 1, edge)
        pieces[-1] = np.r_[pieces[-1][:-edge], pieces[-1][-edge:]*(1-fade)+part[:edge]*fade]
        pieces.append(part[edge:])
    return normalized(np.concatenate(pieces))


def phrase(text, samples, voice, durations=None):
    breaks = {len(tokenise(text[:mark.start()]))-1 for mark in re.finditer("[,;]", text)}
    return join(samples, tokenise(text), voice, breaks, durations)


def preview(out):
    ref = load(PRIOR/"heldout"/"cases.json")[0]
    samples = units(out)
    required = {(ref["voice_index"], word) for word in tokenise(ref["text"])}
    if not required <= samples.keys():
        raise RuntimeError(f"Missing words for preview: {required - samples.keys()}")
    file = out/"green-coat-recorded-units.wav"
    emit(file, phrase(ref["text"], samples, ref["voice_index"]))
    print(ref["text"], file, flush=True)


def feature(network, ids, flags, speaker):
    import mlx.core as mx

    words = network.words(ids).reshape(len(ids), -1)
    voice = network.voice_adapter.speakers(speaker)
    return mx.concatenate((words, flags, voice), axis=1)


def gate_model(inputs):
    import mlx.core as mx
    import mlx.nn as nn

    gate = nn.Sequential(nn.Linear(inputs, 64), nn.GELU(), nn.Linear(64, 32))
    gate.layers[-1].weight = mx.zeros_like(gate.layers[-1].weight)
    gate.layers[-1].bias = mx.full((32,), 1.2)
    return gate


def blend(gate, features, base, anchor):
    import mlx.core as mx

    weight = mx.sigmoid(gate(features)).reshape(-1, 4, 8)
    band = mx.minimum(mx.arange(base.shape[1]) * 4 // base.shape[1], 3)
    x = mx.linspace(0, 7, FRAMES)
    left = mx.floor(x).astype(mx.int32)
    t = x-left
    controls = weight[:, band, :]
    amount = controls[:, :, left]*(1-t) + controls[:, :, mx.minimum(left+1, 7)]*t
    return base + amount*(anchor-base), amount


def fit_and_render(out, steps):
    import mlx.core as mx
    import mlx.nn as nn
    import mlx.optimizers as optim

    from . import unified_core as core
    from .unified_say_train import bank
    from .unified_speech_strategy import speech_model

    protocol = load(out/"protocol.json")
    vocabulary, voices, network = speech_model(Path(protocol["checkpoint"]))
    scope = load(out/"voices.json")
    samples = units(out)
    assert set(samples) == {(voice, word) for voice in scope for word in vocabulary}
    anchor = mx.array(anchors(samples, vocabulary, voices))
    corpus, limits, _ = bank(BANK, vocabulary, [voices[i] for i in scope])
    rng = np.random.default_rng(SEED)
    mx.random.seed(SEED)
    picks = np.concatenate([rng.choice(np.arange(start, start+count), min(count,420),
                                      replace=False) for start, count in limits])
    choose_voice = np.asarray(scope)[corpus[2][picks]]
    id_all, flags_all, voices_all = (mx.array(x) for x in (corpus[0][picks], corpus[1][picks], choose_voice))
    target = mx.array(interpolate(corpus[3][picks], FRAMES).astype(np.float32))
    anchors_all = anchor[voices_all, id_all[:,1]]
    predicted, features = [], []
    for offset in range(0, len(picks), 192):
        part = slice(offset, offset+192)
        args = (id_all[part], flags_all[part], voices_all[part])
        predicted.append(network.named_speech(*args)[0])
        features.append(feature(network, *args))
        mx.eval(predicted[-1],features[-1])
    predicted, features = mx.concatenate(predicted), mx.concatenate(features)
    mx.eval(predicted, features, anchors_all, target)
    gate = gate_model(features.shape[1])

    def objective(model, x, regular, recorded, truth):
        chosen, amount = blend(model, x, regular, recorded)
        gap = chosen - truth
        attack = gap[:,:,1:] - gap[:,:,:-1]
        return mx.mean(gap**2) + .55 * mx.mean(attack**2) + .01 * mx.mean((amount-.72)**2)

    loss = nn.value_and_grad(gate, objective)
    optimizer = optim.Adam(.002)
    trace = []
    for step in range(1, steps+1):
        idx = mx.array(rng.integers(len(picks),size=96))
        value, derivatives = loss(gate, features[idx], predicted[idx], anchors_all[idx], target[idx])
        optimizer.update(gate, derivatives)
        mx.eval(gate.parameters(), optimizer.state, value)
        if step in (1, steps) or step % 150 == 0:
            trace.append(dict(step=step, loss=value.item()))
            print(trace[-1], flush=True)
        if step == steps*3//5:
            optimizer.learning_rate = .00065
    gate.save_weights(str(out/"anchor-gate.safetensors"))
    save(out/"training.json", dict(words=len(picks), words_per_voice=420, trace=trace,
                                  parameters=sum(p.size for p in gate.parameters()["layers"][0].values())+
                                             sum(p.size for p in gate.parameters()["layers"][2].values())))
    (out/"renders").mkdir(exist_ok=True)
    rows = load(PRIOR/"audio.json")
    for row in rows:
        voice_index = row["voice_index"]
        ids, flags = (mx.array(x) for x in core.speech_inputs(row["text"],1,vocabulary))
        speaker = mx.full((len(ids),), voice_index,dtype=mx.int32)
        base, log_duration = network.named_speech(ids, flags, speaker)
        spoken = anchor[speaker, ids[:,1]]
        output, weight = blend(gate, feature(network,ids,flags,speaker),base,spoken)
        lengths = np.exp(np.clip(np.asarray(log_duration),-3,1))
        sources = {"fixed-anchor":np.asarray(.15 * base + .85 * spoken),
                   "learned-anchor":np.asarray(output)}
        files = {"say":row["files"]["say"], "baseline":row["files"]["griffin-12"]}
        start = perf_counter()
        signals = {key:synthesize(value,lengths,"griffin-12")[0] for key,value in sources.items()}
        signals["recorded-units"] = phrase(row["text"], samples, voice_index)
        row["render_seconds_all_three"] = perf_counter() - start
        for key, signal in signals.items():
            path = out/"renders"/f"{row['uid']}-{key}.wav"
            emit(path,signal)
            files[key] = str(path)
        row["files"] = files
        row["mean_learned_anchor"] = float(mx.mean(weight).item())
    save(out/"audio.json", rows)
    print(len(rows), "rendered source-matched comparisons", flush=True)


def score(out, device):
    import torch
    import whisper

    from .unified_say_diagnostic_asr import edits, summarize, tokens
    from .unified_speech_strategy import audio, log_mel, reference_distance

    torch.set_num_threads(3)
    rows = load(out/"audio.json")
    trainer = whisper.load_model(str(Path.home()/".cache/whisper/base.en.pt"),device="cpu")
    if device == "mps":
        trainer.alignment_heads = trainer.alignment_heads.to_dense()
        trainer.to(device)
    cache = {row["uid"]:row for row in map(json.loads,(PRIOR/"heldout"/"rollouts.jsonl").read_text().splitlines())}
    log = out/"recognition.jsonl"
    completed = {x["uid"] for x in map(json.loads,log.read_text().splitlines())} if log.exists() else set()
    for row in rows:
        uid = row["uid"]
        if uid in completed:
            continue
        gold = tokens(row["text"])
        ref = audio(row["files"]["say"])
        target = [log_mel(ref, fft) for fft in (256,512)]
        result = []
        for name, file in row["files"].items():
            waveform = audio(file)
            if name == "say":
                transcript = cache[uid]["teacher_transcript"]
            elif name == "baseline":
                transcript = next(x["transcript"] for x in cache[uid]["trials"] if x["strategy"]=="griffin-12")
            else:
                signal = resample_poly(waveform.astype(np.float32),640,441)
                with torch.inference_mode():
                    transcript = trainer.transcribe(signal,language="en",fp16=False,temperature=0,
                          condition_on_previous_text=False,verbose=None)["text"].strip()
            result.append(dict(uid=uid, text=row["text"], voice=row["voice"],group=row["group"],
                               arm=name, transcript=transcript, **edits(gold,tokens(transcript)),
                               distance=reference_distance(waveform,ref,target)))
        with log.open("a") as file:
            file.write(json.dumps(dict(uid=uid,result=result))+"\n")
        completed.add(uid)
        if len(completed)%8 == 0 or len(completed)==len(rows):
            print(len(completed), "/",len(rows),"Whisper cases",flush=True)
    all_rows = [r for row in map(json.loads,log.read_text().splitlines()) for r in row["result"]]
    groups = {"all":all_rows}
    groups.update({name:[r for r in all_rows if r["group"]==name] for name in ("short","long")})
    groups["heldout-without-requested-phrase"] = [r for r in all_rows if r["text"]!=rows[0]["text"]]
    scores = summarize(groups)
    for group,cases in groups.items():
        for arm,value in scores[group].items():
            value["reference_distance"] = float(np.mean([r["distance"] for r in cases if r["arm"]==arm]))
    save(out/"whisper-summary.json",scores)
    save(out/"whisper-utterances.json",all_rows)
    print({name:(value["errors"],value["words"]) for name,value in scores["all"].items()},flush=True)


def pace(out):
    destination = out/"paced-test"
    destination.mkdir(exist_ok=True)
    rows = load(out/"audio.json")
    samples = units(out)
    for row in rows:
        with np.load(row["input"]) as data:
            lengths = data["durations"]
        signal = phrase(row["text"],samples,row["voice_index"],lengths)
        path = destination/f"{row['uid']}.wav"
        emit(path,signal)
        row["files"] = {"say":row["files"]["say"], "paced-units":str(path)}
    save(destination/"audio.json",rows)


def match_timing(out):
    destination = out/"original-timing-test"
    destination.mkdir(exist_ok=True)
    rows = load(out/"audio.json")
    samples = units(out)
    for row in rows:
        with np.load(row["input"]) as data:
            durations = data["durations"]
        files = {key:row["files"][key] for key in ("say", "baseline")}
        baseline_samples = len(read(files["baseline"])[1])
        for name, protected in (("original-timing", True), ("uniform-timing", False)):
            signal = original_pace(row["text"], samples, row["voice_index"], durations, protected)
            if len(signal) != baseline_samples:
                raise ValueError(f"Original timing length differs for {row['uid']}")
            path = destination/f"{row['uid']}-{name}.wav"
            emit(path, signal)
            files[name] = str(path)
        row["files"] = files
        row["word_samples"] = original_word_samples(durations).tolist()
    save(destination/"audio.json", rows)
    print(len(rows), "original schedules matched sample for sample", flush=True)


def generate(out,text,voice_name,destination,mode):
    vocab, voices = inventory()
    voice = next((i for i, item in enumerate(voices) if item["name"]==voice_name),None)
    if voice not in load(out/"voices.json"):
        raise ValueError("Choose a speaker covered by this repair experiment")
    samples = units(out)
    if mode == "recorded-units":
        signal = phrase(text,samples,voice)
    else:
        import mlx.core as mx

        from .unified_core import speech_inputs
        from .unified_speech_strategy import speech_model

        _, _, network = speech_model(Path(load(out/"protocol.json")["checkpoint"]))
        ids, flags = map(mx.array,speech_inputs(text,1,vocab))
        speaker = mx.full((len(ids),),voice,dtype=mx.int32)
        base, duration = network.named_speech(ids,flags,speaker)
        lengths = np.exp(np.clip(np.asarray(duration),-3,1))
        if mode == "paced-units":
            emit(destination,phrase(text,samples,voice,lengths))
            return
        if mode in ("original-timing", "uniform-timing"):
            emit(destination, original_pace(text, samples, voice, lengths, mode=="original-timing"))
            return
        if mode == "whisper-trained-selector":
            from .unified_speech_strategy import features, read_policy, routing_scores
            from .unified_speech_word_rlvr import ACTIONS

            policy = read_policy(out/"rlvr-policy",ACTIONS)
            context = features(np.asarray(base),lengths,voice,len(voices))
            mode = ACTIONS[routing_scores(context,policy).argmax()]
        spectrum = base
        if mode != "baseline":
            anchor = mx.array(np.stack([unit_spectrum(samples[voice,word]) for word in tokenise(text)]))
            if mode == "fixed-anchor":
                spectrum = .15 * base + .85 * anchor
            else:
                f = feature(network,ids,flags,speaker)
                gate = gate_model(f.shape[1])
                gate.load_weights(str(out/"anchor-gate.safetensors"))
                spectrum,_ = blend(gate,f,base,anchor)
        signal = synthesize(np.asarray(spectrum),lengths,"griffin-12")[0]
    emit(destination,signal)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    commands=parser.add_subparsers(dest="action",required=True)
    commands.add_parser("capture")
    commands.add_parser("preview")
    commands.add_parser("pace")
    commands.add_parser("match-timing")
    fit=commands.add_parser("fit")
    fit.add_argument("--steps",type=int,default=900)
    verify=commands.add_parser("score")
    verify.add_argument("--device",choices=("cpu","mps"),default="mps")
    demo=commands.add_parser("render")
    demo.add_argument("text")
    demo.add_argument("voice")
    demo.add_argument("destination",type=Path)
    demo.add_argument("--mode",choices=(*ARMS, "paced-units", "original-timing", "uniform-timing", "whisper-trained-selector"),default="fixed-anchor")
    args=parser.parse_args()
    if args.action=="capture":
        capture(args.out)
    elif args.action=="preview":
        preview(args.out)
    elif args.action=="pace":
        pace(args.out)
    elif args.action=="match-timing":
        match_timing(args.out)
    elif args.action=="fit":
        fit_and_render(args.out,args.steps)
    elif args.action=="score":
        score(args.out,args.device)
    else:
        generate(args.out,args.text,args.voice,args.destination,args.mode)
