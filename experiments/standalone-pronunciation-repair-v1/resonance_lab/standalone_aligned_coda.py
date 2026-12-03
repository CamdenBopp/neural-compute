"""Train a text-only final consonant repair against independently aligned targets."""
import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from statistics import mean, median
from subprocess import TimeoutExpired
from tempfile import TemporaryDirectory

import numpy as np
from scipy.io.wavfile import write
from scipy.signal import resample_poly
import torch
import torch.nn.functional as F
from torch import nn

from media_library.unified_speech_strategy import load, save
from media_library.unified_speech_word_repair import RATE, time_scale, tokenise
from .final_stop_shape import pcm
from .phone_clock_oracle import forced_path
from .standalone_coda_repair import CODA_CONTRASTS, acoustic, archived_model, replace_ending
from .standalone_ending_spectral_ceiling import logmag, resize

CORPUS = {
    "p": "cap cup tap top lip map mop chip",
    "t": "boat coat pot foot light night pit vet",
    "k": "book back cake kick lock rock sock peak",
    "d": "seed bead road red wood shed fed thread",
    "m": "gum drum team thumb jam name warm time",
    "l": "bowl doll fall tall well shell veil peel",
}
VOICES = ("Ava (Premium)", "Nathan (Enhanced)", "Daniel")
CARRIERS = ("They will get the blue {}.", "Can you see the red {}?")
SHAPE = (65, 32)
BASE_SHAPE = (32, 24)
SEEDS = (4981, 4982)
STEPS = 400
ARMS = ("fixed", "aligned", "aligned_fixed_clock")
BG_ARM = "full"
PHONE_FOLD = "coda-word-split-v1"


def collect(panel, out):
    from media_library.unified_say_collect import speak, trim

    out.mkdir(parents=True, exist_ok=True)
    stock = out / "training-wav"
    stock.mkdir(exist_ok=True)
    held = {tokenise(r["text"])[-1] for r in load(panel / "audio.json")}
    vocabulary = {w for words in CORPUS.values() for w in words.split()}
    if held & vocabulary:
        raise ValueError("Evaluation word appears in repair data")
    rows = []
    for phone, entries in CORPUS.items():
        words = entries.split()
        index = sorted(words, key=lambda w:sha256(f"{PHONE_FOLD}/{w}".encode()).digest())
        val_words = set(index[:2])
        for word in words:
            for voice, name in enumerate(VOICES, 1):
                for frame, phrase in enumerate(CARRIERS):
                    uid = f"{word}-{voice}-{frame}"
                    rows.append(dict(uid=uid, voice=name, voice_index=voice, frame=frame, word=word,
                        coda=phone, text=phrase.format(word), validation=word in val_words,
                        path=str(stock / f"{uid}.wav")))
    plan = out / "capture-plan.json"
    if plan.exists() and rows != load(plan):
        raise ValueError("The existing captures were planned with different inputs")
    save(plan, rows)

    def capture(batch):
        with TemporaryDirectory() as scratch:
            try:
                clips = speak(batch[0]["voice"], batch, Path(scratch))
                if len(clips) != len(batch):
                    raise ValueError("Wrong stock capture count")
            except (ValueError, TimeoutExpired):
                clips = [speak(row["voice"], [row], Path(scratch))[0] for row in batch]
            for row, audio in zip(batch, clips, strict=True):
                wave = resample_poly(trim(audio).astype(np.float64), 1, 2)
                write(row["path"], RATE, np.rint(np.clip(wave,-32768,32767)).astype(np.int16))

    batches = []
    for voice in range(1, 4):
        selected = [r for r in rows if r["voice_index"] == voice and not Path(r["path"]).exists()]
        batches.extend(selected[i:i+6] for i in range(0,len(selected),6))
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(capture,batches))
    save(out / "capture-checksums.json", {row["uid"]:sha256(Path(row["path"]).read_bytes()).hexdigest()
                                       for row in rows})
    print(len(rows), "stock training clips captured", flush=True)


@torch.inference_mode()
def align(out):
    from huggingface_hub import hf_hub_download
    from transformers import Wav2Vec2FeatureExtractor, Wav2Vec2ForCTC

    from .donor_phone_audit import pronunciations
    from .phone_feedback_score import MODEL, REVISION

    torch.set_num_threads(3)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    fe = Wav2Vec2FeatureExtractor.from_pretrained(MODEL, revision=REVISION, local_files_only=True)
    net = Wav2Vec2ForCTC.from_pretrained(MODEL, revision=REVISION, local_files_only=True).eval().to(device)
    codes = load(Path(hf_hub_download(MODEL,"vocab.json",revision=REVISION,local_files_only=True)))
    rows = load(out / "capture-plan.json")
    capture_hashes = load(out / "capture-checksums.json")
    lexicon = pronunciations(sorted({word for row in rows for word in tokenise(row["text"])}), codes)
    lexicon.update(CODA_CONTRASTS)
    pad = 960
    receptive, stride = 1, 1
    for width, factor in zip(net.config.conv_kernel,net.config.conv_stride,strict=True):
        receptive += (width-1)*stride
        stride *= factor
    accepted, rejected = [], []
    for i, row in enumerate(rows, 1):
        if sha256(Path(row["path"]).read_bytes()).hexdigest() != capture_hashes[row["uid"]]:
            raise ValueError(f"The training recording changed for {row['uid']}")
        guide = tokenise(row["text"])
        last = lexicon[row["word"]]
        if last[-1] != row["coda"]:
            raise ValueError(f"Unexpected last phone for {row['word']}: {last}")
        sequence = [p for word in guide for p in lexicon[word]]
        signal = pcm(row["path"])
        wave = np.pad(resample_poly(signal.astype(np.float32)/32768,640,441),pad)
        data = fe(wave,sampling_rate=16000,return_tensors="pt")
        logits = net(**{k:v.to(device) for k,v in data.items()}).logits.cpu()[0].log_softmax(-1)
        route = forced_path(logits.numpy(),[codes[p] for p in sequence],net.config.pad_token_id)
        centers = (np.arange(len(route))*stride+(receptive-1)/2-pad)*RATE/16000

        def edge(before):
            a = centers[route == 2*before-1]
            b = centers[route == 2*before+1]
            return round((a[-1]+b[0])/2)

        start = max(0,edge(len(sequence)-len(last)))
        coda = edge(len(sequence)-1)
        stop = len(signal)
        fraction = (coda-start)/max(stop-start,1)
        if not 0.22 <= fraction <= .84 or stop-start < round(.115*RATE):
            rejected.append(dict(uid=row["uid"], start=start,coda=coda,stop=stop,fraction=fraction))
            continue
        accepted.append(dict(row,start=start,coda_start=coda,stop=stop,boundary_fraction=fraction))
        if i%48==0:
            print(i,"/",len(rows),"teacher phone maps",flush=True)
    save(out / "teacher-alignments.json", accepted)
    save(out / "rejected-alignments.json", rejected)
    save(out / "lexicon.json", lexicon)
    save(out / "alignment-protocol.json",dict(model=MODEL,revision=REVISION,conv_stride=stride,window_pad=pad))
    print(len(accepted),"accepted alignments,",len(rejected),"rejected",flush=True)


def feature(spectrum, duration, voice, phones, question, categories):
    pooled = F.adaptive_avg_pool2d(spectrum[None,None],BASE_SHAPE).flatten()
    identity = torch.tensor([
        *[float(phones[-1]==p) for p in CORPUS],
        *[float(phones[-2]==p) for p in categories], *[float(voice==i) for i in range(1,4)],
        float(question), float(np.log(duration))],dtype=torch.float32)
    return torch.cat((pooled,identity))


def segment(matrix, fraction, count):
    # Interpolate on a coda-relative grid bounded by the final frame.
    position = torch.linspace(fraction,1,count,device=matrix.device)*(matrix.shape[-1]-1)
    lower = position.floor().long()
    upper = (lower+1).clamp_max(matrix.shape[-1]-1)
    return torch.lerp(matrix[...,lower],matrix[...,upper],position-lower)


def bins(matrix):
    return F.adaptive_avg_pool2d(matrix[None,None],SHAPE)[0,0]


@torch.inference_mode()
def data(panel,out):
    _, module, model = archived_model(panel)
    analysis = import_module("evaluate_batch")
    rows = load(out/"teacher-alignments.json")
    lex = load(out/"lexicon.json")
    categories = sorted({lex[r["word"]][-2] for r in rows if not r["validation"]})
    train_words = {r["word"] for r in rows if not r["validation"]}
    test_words = {tokenise(r["text"])[-1] for r in load(panel/"audio.json")}
    val_words = {r["word"] for r in rows if r["validation"]}
    if train_words & (test_words | val_words) or test_words & val_words:
        raise ValueError("An evaluation label leaks across splits")
    for p in CORPUS:
        if len({r["word"] for r in rows if not r["validation"] and r["coda"]==p}) < 3:
            raise ValueError(f"Too few training words survive for consonant {p}")
    fixed = float(np.median([r["boundary_fraction"] for r in rows if not r["validation"]]))
    inputs, aligned, unaligned, clock, val = [], [], [], [], []
    for row in rows:
        spectrum,duration = acoustic(module,model,row)
        spec = model.bank.correct(spectrum,row["text"],row["voice_index"])[-1]
        source = pcm(row["path"])[row["start"]:row["stop"]]
        count = round(duration[-1].item()*RATE/module.hop)*module.hop
        planned = time_scale(source.astype(np.float64),count)
        stock = logmag(torch.stft(torch.tensor(planned,dtype=torch.float32)/32768,analysis.fft,module.hop,
                                   window=analysis.window,return_complex=True))
        inputs.append(feature(spec,duration[-1],row["voice_index"],lex[row["word"]][-2:],
                              row["text"].endswith("?"),categories))
        for anchor, target in ((row["boundary_fraction"],aligned),(fixed,unaligned)):
            target.append(bins(segment(stock,anchor,SHAPE[-1])))
        clock.append(row["boundary_fraction"])
        val.append(row["validation"])
    torch.save(dict(x=torch.stack(inputs),aligned=torch.stack(aligned),fixed=torch.stack(unaligned),
                    clock=torch.tensor(clock),val=torch.tensor(val)),out/"dataset.pt")
    save(out/"protocol.json",dict(cases=len(rows),train_words=sorted(train_words),validation_words=sorted(val_words),
        evaluation_words=sorted(test_words),phonetic_categories=categories,fixed_cut=fixed,seeds=SEEDS,steps=STEPS,
        frozen_checkpoint_sha256=load(panel/"protocol.json")["sha256"],
        training_target="Log magnitudes of the word ending, at fixed or aligned coda-relative positions. "
                        "The stock phone alignment is used for supervision only.",
        split="Disjoint final words across repair fitting, validation, and inference benchmark. "
              "The underlying full renderer has seen the evaluation words.",shape=SHAPE))


class Head(nn.Module):
    def __init__(self,width):
        super().__init__()
        self.latent = nn.Sequential(nn.Linear(width,128),nn.SiLU(),nn.Linear(128,128),nn.SiLU())
        self.magnitude = nn.Linear(128,int(np.prod(SHAPE)))
        self.clock = nn.Linear(128,1)

    def forward(self,x):
        latent = self.latent(x)
        return self.magnitude(latent).reshape(-1,*SHAPE), self.clock(latent).flatten().sigmoid()


def fit(out):
    torch.set_num_threads(3)
    torch.use_deterministic_algorithms(True)
    data = torch.load(out/"dataset.pt",weights_only=True)
    train = torch.where(~data["val"])[0]
    val = torch.where(data["val"])[0]
    width = int(np.prod(BASE_SHAPE))
    x = data["x"]
    mean,std = torch.zeros(x.shape[1]),torch.ones(x.shape[1])
    mean[:width] = x[train,:width].mean(0)
    std[:width] = x[train,:width].std(0).clamp_min(.1)
    x = (x-mean)/std
    logs = []
    for seed in SEEDS:
        for arm in ("fixed","aligned"):
            torch.manual_seed(seed)
            generator = torch.Generator().manual_seed(seed+14)
            model = Head(x.shape[1])
            opt = torch.optim.AdamW(model.parameters(),lr=.0014)
            y = data[arm]
            clock = data["clock"]
            for _ in range(STEPS):
                ids = train[torch.randint(len(train),(32,),generator=generator)]
                magnitude,edge = model(x[ids])
                e = magnitude-y[ids]
                change = e[:,:,1:]-e[:,:,:-1]
                loss = e.square().mean()+.45*change.square().mean()+2*(edge-clock[ids]).square().mean()
                opt.zero_grad()
                loss.backward()
                opt.step()
            with torch.inference_mode():
                magnitude,edge = model(x[val])
                logs.append(dict(arm=arm,seed=seed,val_spectrum_rmse=float((magnitude-y[val]).square().mean().sqrt()),
                    val_clock_mae=float((edge-clock[val]).abs().mean()),
                    val_fixed_clock_mae=float((load(out/"protocol.json")["fixed_cut"]-clock[val]).abs().mean())))
            torch.save(dict(weights=model.state_dict(),mean=mean,std=std),out/f"{arm}-{seed}.pt")
            print(logs[-1],flush=True)
    save(out/"fit.json",logs)


def apply_suffix(original,prediction,fraction):
    normalized = torch.linspace(0,1,original.shape[-1])
    indices = ((normalized-fraction)/(1-fraction)).clamp(0,1)
    lookup = indices*(prediction.shape[-1]-1)
    left = lookup.floor().long()
    right = (left+1).clamp_max(prediction.shape[-1]-1)
    upsampled = F.interpolate(prediction[None,None],size=(original.shape[0],prediction.shape[-1]),
                              mode="bilinear",align_corners=True)[0,0]
    spectrum = torch.lerp(upsampled[:,left],upsampled[:,right],lookup-left).clamp(0,9)
    p = ((normalized-fraction)/.06).clamp(0,1)
    mask = .5-.5*torch.cos(p*torch.pi)
    return torch.lerp(original,spectrum,mask)


def coda_medians(out):
    grouped = defaultdict(list)
    for row in load(out/"teacher-alignments.json"):
        if not row["validation"]:
            grouped[row["coda"]].append(row["boundary_fraction"])
    return {phone:median(bounds) for phone,bounds in grouped.items()}


@torch.inference_mode()
def render(panel, prior, out, *, phone_median=False):
    _,module,model = archived_model(panel)
    protocol = load(out/"protocol.json")
    lex = load(out/"lexicon.json")
    models = {}
    kinds = ("aligned",) if phone_median else ("fixed", "aligned")
    for seed in SEEDS:
        for arm in kinds:
            state = torch.load(out/f"{arm}-{seed}.pt",weights_only=True)
            head = Head(len(state["mean"])).eval()
            head.load_state_dict(state["weights"])
            models[arm,seed] = head,state["mean"],state["std"]
    earlier = {r["uid"]:r for r in load(prior/"audio.json")}
    clocks = coda_medians(out) if phone_median else {}
    target = out/"phone-median" if phone_median else out
    target.mkdir(exist_ok=True)
    receipts, rows = [], []
    for row in load(panel/"audio.json"):
        uid,text,voice = row["uid"],row["text"],row["voice_index"]
        word = tokenise(text)[-1]
        if word not in CODA_CONTRASTS or (phone_median and voice!=1):
            continue
        spectra,duration = acoustic(module,model,row)
        spectra = model.bank.correct(spectra,text,voice)
        steps = (duration*RATE/module.hop).round().int().tolist()
        expanded = module.expand(spectra,steps)
        old = pcm(row["files"]["full"])
        cut = round((sum(steps[:-1])-.5)*module.hop)

        def synth(spec):
            audio = module.norm(module.waveform(spec,(spec.shape[-1]-1)*module.hop/RATE))
            audio = module.apply_gain(audio,model.gain[str(voice)]["alpha"])
            return np.rint(np.clip(audio,-1,1)*32767).astype(np.int16)

        if not np.array_equal(old,synth(expanded)):
            raise ValueError(f"Original synthesis differs on {uid}")
        x = feature(spectra[-1],duration[-1],voice,lex[word][-2:],text.endswith("?"),protocol["phonetic_categories"])
        files = {BG_ARM:row["files"]["full"],"broad":earlier[uid]["files"]["coda-4221"]}
        variants = ("aligned_phone_median",) if phone_median else ARMS
        for seed in SEEDS:
            for arm in variants:
                kind = "fixed" if arm=="fixed" else "aligned"
                net,mean,std = models[kind,seed]
                pred,edge = net(((x-mean)/std)[None])
                boundary = float(edge[0].clamp(.22,.84)) if arm=="aligned" else protocol["fixed_cut"]
                if phone_median:
                    boundary = clocks[lex[word][-1]]
                spec = expanded.clone()
                spec[:,-steps[-1]:] = apply_suffix(expanded[:,-steps[-1]:],pred[0],boundary)
                new = replace_ending(old,synth(spec),cut)
                if len(new)!=len(old) or not np.array_equal(new[:cut],old[:cut]):
                    raise ValueError(f"Changed duration or prefix of {uid}")
                name = f"{arm}-{seed}"
                path = target/f"{uid}-{name}.wav"
                write(path,RATE,new)
                files[name] = str(path)
                receipts.append(dict(uid=uid,arm=name,boundary_fraction=boundary,
                                     sha256=sha256(path.read_bytes()).hexdigest()))
        rows.append(dict(row,files=files,generated_cut=cut,word=word))
    save(target/"audio.json",rows)
    save(target/"render-receipts.json",receipts)
    if phone_median:
        save(target/"clock-prior.json",dict(phone_fraction=clocks,
            protocol="Exploratory Ava-only ablation. Clock is each phoneme's fit-set median."))


def grade(prior,out,judge):
    from media_library.unified_say_diagnostic_asr import recognize_ctc
    from media_library.unified_speech_fresh_benchmark import whisper_grades

    rows = load(out/"audio.json")
    allowed = {r["uid"] for r in rows}
    baselines = {"full":"full","coda-4221":"broad"}
    old = [dict(r,arm=baselines[r["arm"]]) for r in load(prior/f"{judge}.json")
           if r["uid"] in allowed and r["arm"] in baselines]
    fresh = [dict(r,files={k:v for k,v in r["files"].items() if k not in baselines.values()}) for r in rows]
    if judge=="whisper":
        path = out/"whisper-new.json"
        try:
            whisper_grades(fresh,path,"base.en.pt","mps")
        except RuntimeError:
            whisper_grades(fresh,path,"base.en.pt","cpu")
        new = load(path)
    else:
        new = recognize_ctc(fresh,batch_exact_lengths=True)
    save(out/f"{judge}.json",old+new)


def phonetic(out,swap):
    from .phone_contrast_score import run

    crops = out/"phone-crops"
    crops.mkdir(exist_ok=True)
    stock = {r["uid"]:r["files"]["stock"] for r in load(swap/"audio.json")}
    clocks = {r["uid"]:r["stock_cut"] for r in load(swap/"receipts.json")}
    cases = []
    for row in load(out/"audio.json"):
        uid = row["uid"]
        if uid not in stock:
            continue
        files = {}
        for arm,path in dict(row["files"],stock=stock[uid]).items():
            cut = clocks[uid] if arm=="stock" else row["generated_cut"]
            file = crops/f"{uid}-{arm}.wav"
            pad = round(.08*RATE)
            write(file,RATE,np.pad(pcm(path)[cut:],(pad,pad)))
            files[arm] = str(file)
        phones = list(CODA_CONTRASTS[row["word"]])
        cases.append(dict(row,files=files,expected=phones,competitor=phones[:-1],
                          alternate=f"{row['word']} without its coda",prefix_options=[[]]))
    save(crops/"audio.json",cases)
    run(crops,crops,out/"phone-contrasts",synthetic_only=True,match_arm=BG_ARM,exact_lengths=True,audit_outputs=True)


def clock_audit(panel, out, landmarks):
    _, module, _ = archived_model(panel)
    clock = {r["uid"]:r for r in load(landmarks/"landmarks.json")}
    errors = defaultdict(list)
    for row in load(out/"render-receipts.json"):
        if row["uid"] not in clock:
            continue
        target = clock[row["uid"]]
        half_hop = module.hop / 2
        predicted = row["boundary_fraction"]*(target["samples"]-half_hop)+half_hop
        errors[row["arm"]].append(1000*abs(predicted-target["coda_boundary"])/RATE)
    priors = coda_medians(out)
    for target in clock.values():
        half_hop = module.hop / 2
        predicted = priors[target["phones"][-1]]*(target["samples"]-half_hop)+half_hop
        errors["exploratory_phone_median"].append(1000*abs(predicted-target["coda_boundary"])/RATE)
    save(out/"clock-audit.json",{arm:dict(mean_abs_ms=mean(v),median_abs_ms=median(v),cases=len(v))
                                 for arm,v in errors.items()})


def summarize(out):
    rows = {r["uid"]:r for r in load(out/"audio.json")}
    arms = tuple(next(iter(rows.values()))["files"])
    expected = {(uid,arm) for uid in rows for arm in arms}
    receipts = load(out/"render-receipts.json")
    fresh = {(uid,arm) for uid,arm in expected if arm not in ("full","broad")}
    if len(receipts)!=len(fresh) or {(r["uid"],r["arm"]) for r in receipts}!=fresh:
        raise ValueError("Incomplete waveform receipts")
    for receipt in receipts:
        uid,arm = receipt["uid"],receipt["arm"]
        audio = Path(rows[uid]["files"][arm])
        if sha256(audio.read_bytes()).hexdigest()!=receipt["sha256"]:
            raise ValueError(f"Changed waveform for {uid} / {arm}")
    by_judge = {}
    for judge in ("whisper","grapheme"):
        grades = load(out/f"{judge}.json")
        if len(grades)!=len(expected) or {(r["uid"],r["arm"]) for r in grades}!=expected:
            raise ValueError(f"Incomplete {judge} scores")
        by_judge[judge] = {(r["uid"],r["arm"]):tokenise(r["transcript"])[-1:]==[rows[r["uid"]]["word"]]
                           for r in grades}
    results = {}
    cohorts = {"all":list(rows),"Ava":[u for u,r in rows.items() if r["voice_index"]==1],
               "Nathan_and_Daniel":[u for u,r in rows.items() if r["voice_index"]!=1]}
    for uid,row in rows.items():
        cohorts.setdefault(f"word:{row['word']}",[]).append(uid)
    for label, ids in cohorts.items():
        groups = {}
        for arm in arms:
            hits = {j:[r[u,arm] for u in ids] for j,r in by_judge.items()}
            joint = [all(v) for v in zip(*hits.values())]
            base = [all(r[u,BG_ARM] for r in by_judge.values()) for u in ids]
            groups[arm] = dict(whisper=sum(hits["whisper"]),grapheme=sum(hits["grapheme"]),joint=sum(joint),
                               rescue=sum(not a and b for a,b in zip(base,joint)),
                               regress=sum(a and not b for a,b in zip(base,joint)))
        results[label]=dict(cases=len(ids),arms=groups)
    save(out/"scores.json",results)
    demo = rows["action-04-1-question"]
    if "aligned_phone_median-4981" in arms:
        order = ("full","aligned_phone_median-4981","aligned_phone_median-4982")
    else:
        order = ("full","broad","fixed-4981","aligned-4981","aligned_fixed_clock-4981")
    pause = np.zeros(round(.5*RATE),dtype=np.int16)
    write(out/"listen-aligned-coda.wav",RATE,np.concatenate([
        part for arm in order for part in (pcm(demo["files"][arm]),pause)
    ]))
    save(out/"listening.json",dict(uid=demo["uid"],text=demo["text"],order=order))
    print(results["all"],flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=("collect","align","data","fit","render","whisper","grapheme","phones",
                                    "clock-audit","summarize"))
    p.add_argument("panel",type=Path)
    p.add_argument("prior",type=Path)
    p.add_argument("swap",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--landmarks",type=Path)
    p.add_argument("--phone-median",action="store_true")
    a=p.parse_args()
    if a.stage=="collect":
        collect(a.panel,a.out)
    elif a.stage=="align":
        align(a.out)
    elif a.stage=="data":
        data(a.panel,a.out)
    elif a.stage=="fit":
        fit(a.out)
    elif a.stage=="render":
        render(a.panel,a.prior,a.out,phone_median=a.phone_median)
    elif a.stage=="phones":
        phonetic(a.out/"phone-median" if a.phone_median else a.out,a.swap)
    elif a.stage=="clock-audit":
        if a.landmarks is None:
            p.error("the clock-audit stage requires --landmarks")
        clock_audit(a.panel,a.out,a.landmarks)
    elif a.stage=="summarize":
        summarize(a.out/"phone-median" if a.phone_median else a.out)
    else:
        grade(a.prior,a.out/"phone-median" if a.phone_median else a.out,a.stage)
