"""Adapt the standalone sentence model with matched connected-speech lexical exposure."""
import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from importlib import import_module
from itertools import product
from pathlib import Path
from subprocess import TimeoutExpired
from tempfile import TemporaryDirectory

import numpy as np
from scipy.io.wavfile import write
from scipy.signal import resample_poly
import torch
import torch.nn.functional as F

from media_library.unified_speech_strategy import load, save
from media_library.unified_speech_word_repair import RATE, tokenise
from .final_stop_shape import pcm
from .standalone_coda_dose import FAMILIAR, NEW, seen_prompts
from .standalone_coda_repair import acoustic, archived_model
from .standalone_context_generalization import VOICES

ARMS = ("target_exposure","familiar_control")
SEEDS = (7151,7152)
STEPS = 360
TRAINABLE = ("voice.embedding.","context.")
ACOUSTIC_TRAINABLE = ("voice.timeline.","voice.acoustics.","voice.duration.")
FRAMES = (
    "Can {} get the {} {}?", "Will {} see that {} {}?",
    "{} can choose the {} {}.", "{} will get that {} {}.",
    "Did {} see a {} {}?", "{} can see that {} {}.",
)
PRONOUNS = ("we","he","she","you","they")
COLORS = ("red","blue","green","pink")


def digest(s):
    return sha256(s.encode()).digest()


def make_plan(source,panel,prior,prospective):
    blocked = seen_prompts(source,panel,prior)
    blocked.update(tuple(tokenise(r["text"])) for r in load(prospective/"audio.json"))
    blocked.update(tuple(tokenise(r["text"])) for r in load(prospective/"matched"/"candidates.json"))
    paired = []
    for word,phones in NEW.items():
        control = FAMILIAR[phones[-1]]
        for voice,frame in product((1,2,3),range(len(FRAMES))):
            options = list(product(PRONOUNS,COLORS))
            options.sort(key=lambda pair:digest(f"connected-exposure-v1/{word}/{voice}/{frame}/{pair}"))
            for pronoun,color in options:
                utterances = [FRAMES[frame].format(pronoun,color,w).capitalize() for w in (word,control)]
                keys = [tuple(tokenise(t)) for t in utterances]
                if any(t in blocked for t in keys):
                    continue
                blocked.update(keys)
                break
            else:
                raise ValueError(f"No unseen pair for {word}/{voice}/{frame}")
            for arm,ending,text in zip(ARMS,(word,control),utterances,strict=True):
                uid = f"{word}-{voice}-{frame}-{arm}"
                paired.append(dict(uid=uid,arm=arm,pair=f"{word}-{voice}-{frame}",voice_index=voice,
                    voice=VOICES[voice],word=ending,text=text,target_word=word))
    return paired


def capture(panel,prior,prospective,out):
    source,module,_ = archived_model(panel)
    rows = make_plan(source,panel,prior,prospective)

    capture_plan(module,rows,out)


def capture_plan(module,rows,out):
    from media_library.unified_say_collect import speak,trim

    out.mkdir(parents=True,exist_ok=True)
    recordings = out/"teacher"
    recordings.mkdir(exist_ok=True)
    for row in rows:
        module.inputs(row["text"])
        row["path"] = str(recordings/f"{row['uid']}.wav")
    file = out/"training-plan.json"
    if file.exists() and load(file)!=rows:
        raise ValueError("Existing captures were made with a different plan")
    save(file,rows)

    def capture_batch(batch):
        with TemporaryDirectory() as t:
            try:
                first = speak(batch[0]["voice"],batch,Path(t))
                if len(first)!=len(batch):
                    raise ValueError("Unexpected stock capture count")
            except (ValueError,TimeoutExpired):
                first = [speak(row["voice"],[row],Path(t))[0] for row in batch]
        for row,clip in zip(batch,first,strict=True):
            wave = resample_poly(trim(clip).astype(np.float64),1,2)
            write(row["path"],RATE,np.rint(np.clip(wave,-32768,32767)).astype(np.int16))

    batches = []
    for voice in (1,2,3):
        pending = [r for r in rows if r["voice_index"]==voice and not Path(r["path"]).exists()]
        batches.extend(pending[i:i+6] for i in range(0,len(pending),6))
    with ThreadPoolExecutor(max_workers=5) as workers:
        list(workers.map(capture_batch,batches))
    for row in rows:
        pcm(row["path"])
    save(out/"capture-hashes.json",{r["uid"]:sha256(Path(r["path"]).read_bytes()).hexdigest() for r in rows})
    print(len(rows),"teacher clips captured",flush=True)


@torch.inference_mode()
def align(panel,out):
    from media_library.unified_speech_say_timing import Aligner,timeline

    _,module,_ = archived_model(panel)
    analysis = import_module("evaluate_batch")
    enroll = out/"aligned"
    enroll.mkdir(exist_ok=True)
    aligner = Aligner()
    rows = load(out/"training-plan.json")
    hashes = load(out/"capture-hashes.json")
    receipts = []
    for i,row in enumerate(rows,1):
        file = Path(row["path"])
        if sha256(file.read_bytes()).hexdigest()!=hashes[row["uid"]]:
            raise ValueError(f"Teacher WAV changed for {row['uid']}")
        x = pcm(file).astype(np.float32)/32768
        nominal = aligner.boundaries(file,tokenise(row["text"]))
        intervals = timeline(x,nominal)
        spectrum = torch.log1p(8*torch.stft(torch.from_numpy(x),analysis.fft,module.hop,
                                          window=analysis.window,return_complex=True).abs())
        spectra,durations = [],[]
        for a,b in intervals:
            start,stop = round(a/module.hop),round(b/module.hop)
            if not 0<=start<stop<=spectrum.shape[-1]:
                raise ValueError(f"Invalid teacher span on {row['uid']}")
            spectra.append(F.interpolate(spectrum[None,:,start:stop],96,mode="linear",align_corners=True)[0])
            durations.append((b-a)/RATE)
        dest = enroll/f"{row['uid']}.npz"
        np.savez(dest,s=torch.stack(spectra).numpy().astype(np.float16),d=np.array(durations,dtype=np.float32))
        receipts.append(dict(uid=row["uid"],path=str(dest),intervals=intervals,
                             sha256=sha256(dest.read_bytes()).hexdigest()))
        if i%48==0:
            print(i,"/",len(rows),"teacher alignments",flush=True)
    save(out/"alignment.json",receipts)


def data(panel,out):
    source,module,_ = archived_model(panel)
    rows = load(out/"training-plan.json")
    receipt = {r["uid"]:r for r in load(out/"alignment.json")}
    if set(receipt)!={r["uid"] for r in rows}:
        raise ValueError("Incomplete training alignments")
    if any(sha256(Path(r["path"]).read_bytes()).hexdigest()!=r["sha256"] for r in receipt.values()):
        raise ValueError("An aligned training target has changed")
    needed = [r for r in load(source/"manifest.json") if r["split"]=="train"]
    archive = sorted(needed,key=lambda r:digest("connected-exposure-replay-v1/"+r["id"]))[:192]

    def assemble(plan):
        arrays = ([],[],[],[],[])
        for text,voice,path in plan:
            indices, flags = module.inputs(text)
            with np.load(path) as teacher:
                spectra = torch.from_numpy(teacher["s"])
                durations = torch.from_numpy(teacher["d"].astype(np.float32))
            if len(spectra)!=len(indices):
                raise ValueError(f"Mismatched aligned text at {path}")
            arrays[0].append(indices)
            arrays[1].append(flags)
            arrays[2].append(torch.full((len(indices),),voice,dtype=torch.long))
            arrays[3].append(spectra)
            arrays[4].append(durations)
        return tuple(torch.cat(parts) for parts in arrays)

    inputs = {}
    for arm in ARMS:
        # Both matched arms emphasize their sentence-final words equally.
        # A quarter of the sampled exposure examples are penultimate to preserve the transition.
        subset = [r for r in rows if r["arm"]==arm]
        block = assemble((r["text"],r["voice_index"],receipt[r["uid"]]["path"]) for r in subset)
        finals = block[1][:,1].bool()
        last = torch.where(finals)[0]
        inputs[arm] = dict(target=tuple(a[last] for a in block),
                           preceding=tuple(a[last-1] for a in block))
    inputs["replay"] = assemble((r["text"],r["voice"],source/"aligned"/f"{r['id']}-{r['voice']}.npz") for r in archive)
    torch.save(inputs,out/"dataset.pt")
    save(out/"replay-training.json",archive)
    save(out/"protocol.json",dict(training_sentences_per_arm=sum(r["arm"]==ARMS[0] for r in rows),
         shared_archive_replay_sentences=len(archive),seeds=SEEDS,steps=STEPS,
         source_checkpoint=load(panel/"protocol.json")["sha256"],new_words=list(NEW),
         objective="Original spectral, timing, and detail losses with the same updates and replay. "
                   "Only the embeddings and contextual network train. Acoustic and waveform heads stay frozen.",
         samples_per_step=dict(final=24,preceding=8,archive_replay=32)))


def train(panel,out,device,*,dataset=None,train_acoustics=False,arms=ARMS,updates=STEPS,snapshots=(),
          previous_word_dropout=0.):
    _,_, base = archived_model(panel)
    fit6000 = import_module("fit6000")
    torch.set_num_threads(3)
    if device=="mps":
        torch.mps.set_per_process_memory_fraction(.38)
    data = torch.load(dataset if dataset is not None else out/"dataset.pt",weights_only=True)
    trainable = TRAINABLE+ACOUSTIC_TRAINABLE if train_acoustics else TRAINABLE
    base.model.to(device)
    baseline = {name:t.detach().cpu().clone() for name,t in base.model.state_dict().items()}
    trace = []
    for seed in SEEDS:
        for arm in arms:
            base.model.load_state_dict(baseline)
            for name,p in base.model.named_parameters():
                p.requires_grad_(name.startswith(trainable))
            rates = [{"params":base.model.voice.embedding.parameters(),"lr":.004},
                     {"params":base.model.context.parameters(),"lr":.00036}]
            if train_acoustics:
                decoder = [p for name,p in base.model.named_parameters() if name.startswith(ACOUSTIC_TRAINABLE)]
                rates.append({"params":decoder,"lr":.00012})
            opt = torch.optim.AdamW(rates,weight_decay=0.)
            generator = torch.Generator().manual_seed(seed)
            augmentation = torch.Generator().manual_seed(seed+30000)
            target,preceding,replay = data[arm]["target"],data[arm]["preceding"],data["replay"]
            cumulative = 0.
            for update in range(updates):
                draws = [torch.randint(len(b[0]),(n,),generator=generator)
                         for b,n in ((target,24),(preceding,8),(replay,32))]
                batch = [torch.cat((t[draws[0]],p[draws[1]],r[draws[2]]))
                         for t,p,r in zip(target,preceding,replay,strict=True)]
                if previous_word_dropout:
                    indices = batch[0][:len(draws[0])]
                    mask = torch.rand(len(indices),generator=augmentation)<previous_word_dropout
                    indices[mask,0] = indices[mask,1]
                batch = [item.to(device) for item in batch]
                cumulative += float(fit6000.step(base.model,opt,batch))
                if (update+1)%90==0:
                    trace.append(dict(seed=seed,arm=arm,step=update+1,loss=cumulative/90))
                    print(trace[-1],flush=True)
                    cumulative = 0.
                if update+1 in snapshots:
                    snapshot = {name:p.detach().cpu() for name,p in base.model.state_dict().items()
                                if name.startswith(trainable)}
                    torch.save(snapshot,out/f"{arm}-{seed}-{update+1}.pt")
            final = {name:t.detach().cpu() for name,t in base.model.state_dict().items()}
            if any(not torch.equal(p,baseline[n]) for n,p in final.items() if not n.startswith(trainable)):
                raise ValueError("A frozen parameter moved during targeted adaptation")
            state = {name:p for name,p in final.items() if name.startswith(trainable)}
            torch.save(state,out/f"{arm}-{seed}.pt")
    save(out/"fit.json",trace)
    save(out/"fit-runtime.json",dict(device=device,torch=torch.__version__,
        trainable=sum(p.numel() for n,p in baseline.items() if n.startswith(trainable)),
        frozen=sum(p.numel() for n,p in baseline.items() if not n.startswith(trainable))))


def evaluation_rows(panel,prospective):
    fresh = [dict(r,cohort="new_word",baseline=r["files"]["full"],stock=r["files"]["stock"])
             for r in load(prospective/"candidates.json")]
    familiar = [dict(r,cohort="familiar_replay_check",baseline=r["files"]["full"],stock=None)
                for r in load(panel/"audio.json") if r["syntax"]==r["familiar_syntax"]]
    return fresh+familiar


@torch.inference_mode()
def render(panel,prospective,out):
    _,_, base = archived_model(panel)
    original = {n:p.clone() for n,p in base.model.state_dict().items()}
    models = {(arm,seed):torch.load(out/f"{arm}-{seed}.pt",weights_only=True) for arm,seed in product(ARMS,SEEDS)}
    rows=[]
    for row in evaluation_rows(panel,prospective):
        uid,text,voice = row["uid"],row["text"],row["voice_index"]
        baseline = pcm(row["baseline"])
        base.model.load_state_dict(original)
        expected = np.rint(np.clip(base.render(text,voice),-1,1)*32767).astype(np.int16)
        if not np.array_equal(baseline,expected):
            raise ValueError(f"Original renderer differs for {uid}")
        files = {"full":row["baseline"]}
        if row["stock"]:
            files["stock"] = row["stock"]
        for (arm,seed),weights in models.items():
            base.model.load_state_dict(weights,strict=False)
            wave = base.render(text,voice)
            path = out/f"{uid}-{arm}-{seed}.wav"
            write(path,RATE,np.rint(np.clip(wave,-1,1)*32767).astype(np.int16))
            files[f"{arm}-{seed}"] = str(path)
        rows.append(dict(row,files=files,word=tokenise(text)[-1]))
    save(out/"audio.json",rows)
    save(out/"render-hashes.json",{f"{r['uid']}/{arm}":sha256(Path(path).read_bytes()).hexdigest()
         for r in rows for arm,path in r["files"].items()})


def score(panel,prospective,out,judge):
    from media_library.unified_say_diagnostic_asr import recognize_ctc
    from media_library.unified_speech_fresh_benchmark import whisper_grades

    rows=load(out/"audio.json")
    fresh={r["uid"] for r in rows if r["cohort"]=="new_word"}
    familiar={r["uid"] for r in rows}-fresh
    reused=[r for r in load(prospective/f"{judge}.json") if r["uid"] in fresh and r["arm"] in ("full","stock")]
    reused+=[r for r in load(panel/f"{judge}.json") if r["uid"] in familiar and r["arm"]=="full"]
    generated=[dict(r,files={a:path for a,path in r["files"].items() if a not in ("full","stock")}) for r in rows]
    if judge=="whisper":
        path=out/"whisper-new.json"
        try:
            whisper_grades(generated,path,"base.en.pt","mps")
        except RuntimeError:
            whisper_grades(generated,path,"base.en.pt","cpu")
        latest=load(path)
    else:
        latest=recognize_ctc(generated,batch_exact_lengths=True)
    save(out/f"{judge}.json",reused+latest)


@torch.inference_mode()
def phone_crops(panel,prospective,out):
    _,module,base=archived_model(panel)
    original={n:p.clone() for n,p in base.model.state_dict().items()}
    models={f"{arm}-{seed}":torch.load(out/f"{arm}-{seed}.pt",weights_only=True)
            for arm,seed in product(ARMS,SEEDS)}
    stock={r["uid"]:r["generated_cut"] for r in load(prospective/"stock.json")}
    folder=out/"phone-crops"
    folder.mkdir(exist_ok=True)
    pad=round(.08*RATE)
    cases=[]
    for row in load(out/"audio.json"):
        if row["cohort"]!="new_word":
            continue
        uid,word=row["uid"],row["word"]
        files={}
        for arm,file in row["files"].items():
            wave=pcm(file)
            if arm=="stock":
                cut=stock[uid]
            else:
                base.model.load_state_dict(models.get(arm,original),strict=arm=="full")
                _,duration=acoustic(module,base,row)
                steps=(duration*RATE/module.hop).round().int().tolist()
                if len(wave)!=(sum(steps)-1)*module.hop:
                    raise ValueError(f"Cannot reproduce the ending clock on {uid}/{arm}")
                cut=round((sum(steps[:-1])-.5)*module.hop)
            cropped=folder/f"{uid}-{arm}.wav"
            write(cropped,RATE,np.pad(wave[cut:],(pad,pad)))
            files[arm]=str(cropped)
        expected=list(NEW[word])
        cases.append(dict(row,files=files,expected=expected,competitor=expected[:-1],
                          alternate=f"{word} without its final phoneme",prefix_options=[[]]))
    save(folder/"audio.json",cases)


def phone_score(out,*,match_arm="full"):
    from .phone_contrast_score import run

    folder=out/"phone-crops"
    run(folder,folder,out/"phone-contrasts",synthetic_only=True,match_arm=match_arm,
        exact_lengths=True,audit_outputs=True)


def summarize(out):
    rows={r["uid"]:r for r in load(out/"audio.json")}
    coverage={(uid,arm) for uid,r in rows.items() for arm in r["files"]}
    scores={}
    for judge in ("whisper","grapheme"):
        data=load(out/f"{judge}.json")
        scores[judge]={(r["uid"],r["arm"]):r for r in data}
        if len(data)!=len(coverage) or set(scores[judge])!=coverage:
            raise ValueError(f"Missing grades for {judge}")
    results={}
    for cohort in ("new_word","familiar_replay_check"):
        uids=[uid for uid,row in rows.items() if row["cohort"]==cohort]
        body,joint_by_arm={},{}
        for arm in rows[uids[0]]["files"]:
            stats, flags = {},[]
            for judge,items in scores.items():
                subset=[items[uid,arm] for uid in uids]
                correct=[tokenise(r["transcript"])[-1:]==[rows[r["uid"]]["word"]] for r in subset]
                flags.append(correct)
                stats[judge]=dict(final=sum(correct),exact=sum(r["errors"]==0 for r in subset),
                                  errors=sum(r["errors"] for r in subset),words=sum(r["words"] for r in subset))
            joint = [all(p) for p in zip(*flags,strict=True)]
            joint_by_arm[arm]=joint
            recovered_words = {rows[uid]["word"] for uid,passed in zip(uids,joint,strict=True) if passed}
            body[arm]=dict(joint_final=sum(joint),judges=stats,
                           word_types_with_joint=len(recovered_words))
        for arm,joint in joint_by_arm.items():
            baseline=joint_by_arm["full"]
            body[arm]["rescued_vs_original"] = sum(not a and b for a,b in zip(baseline,joint,strict=True))
            body[arm]["regressed_vs_original"] = sum(a and not b for a,b in zip(baseline,joint,strict=True))
        results[cohort]=dict(cases=len(uids),arms=body)
    save(out/"scores.json",results)
    demo=rows["prospective-dime-3"]
    order=("full","familiar_control-7151","target_exposure-7151","stock")
    pause=np.zeros(round(.5*RATE),dtype=np.int16)
    write(out/"listen-lexical-exposure.wav",RATE,np.concatenate([
        part for arm in order for part in (pcm(demo["files"][arm]),pause)
    ]))
    save(out/"listening.json",dict(uid=demo["uid"],order=order,text=demo["text"]))
    both_seeds = [row for uid,row in rows.items() if row["cohort"]=="new_word" and all(
        tokenise(data[uid,f"target_exposure-{seed}"]["transcript"])[-1:]==[row["word"]]
        for data in scores.values() for seed in SEEDS
    )]
    if both_seeds:
        recovered=both_seeds[0]
        recovered_order=("full","target_exposure-7151","target_exposure-7152","stock")
        write(out/"listen-recovered-word.wav",RATE,np.concatenate([
            part for arm in recovered_order for part in (pcm(recovered["files"][arm]),pause)
        ]))
        save(out/"recovered-listening.json",dict(uid=recovered["uid"],text=recovered["text"],
                                                order=recovered_order))
    print(results,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=("capture","align","data","train","render","whisper","grapheme",
                                    "phone-crops","phones","summarize"))
    p.add_argument("panel",type=Path)
    p.add_argument("prior",type=Path)
    p.add_argument("prospective",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--device",choices=("mps","cpu"),default="mps" if torch.backends.mps.is_available() else "cpu")
    a=p.parse_args()
    if a.stage=="capture":
        capture(a.panel,a.prior,a.prospective,a.out)
    elif a.stage=="align":
        align(a.panel,a.out)
    elif a.stage=="data":
        data(a.panel,a.out)
    elif a.stage=="train":
        train(a.panel,a.out,a.device)
    elif a.stage=="render":
        render(a.panel,a.prospective,a.out)
    elif a.stage=="summarize":
        summarize(a.out)
    elif a.stage=="phone-crops":
        phone_crops(a.panel,a.prospective,a.out)
    elif a.stage=="phones":
        phone_score(a.out)
    else:
        score(a.panel,a.prospective,a.out,a.stage)
