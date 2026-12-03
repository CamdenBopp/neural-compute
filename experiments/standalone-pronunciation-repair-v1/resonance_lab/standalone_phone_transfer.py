"""Compare temporally structured and pooled pronunciation conditioning on held-out words."""
import argparse
from collections import Counter,defaultdict
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from statistics import median

import numpy as np
from scipy.io.wavfile import write
from scipy.signal import resample_poly
import torch
import torch.nn.functional as F
from torch import nn

from media_library.unified_speech_strategy import load,save
from media_library.unified_speech_word_repair import RATE,time_scale,tokenise
from .final_stop_shape import pcm
from .phone_clock_oracle import forced_path
from .standalone_coda_dose import NEW,seen_prompts
from .standalone_coda_repair import acoustic,archived_model,replace_ending
from .standalone_context_generalization import VOICES
from .standalone_lexical_adaptation import COLORS,PRONOUNS,capture_plan,digest,phone_score

FRAMES=96
BINS=129
COARSE=32
KINDS=("pooled","sequence")
SEEDS=(8111,8112)
STEPS=680


@torch.inference_mode()
def align(bank,out):
    from huggingface_hub import hf_hub_download
    from transformers import Wav2Vec2FeatureExtractor,Wav2Vec2ForCTC
    from .phone_feedback_score import MODEL,REVISION

    out.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(3)
    device="mps" if torch.backends.mps.is_available() else "cpu"
    fe=Wav2Vec2FeatureExtractor.from_pretrained(MODEL,revision=REVISION,local_files_only=True)
    net=Wav2Vec2ForCTC.from_pretrained(MODEL,revision=REVISION,local_files_only=True).eval().to(device)
    vocab=load(Path(hf_hub_download(MODEL,"vocab.json",revision=REVISION,local_files_only=True)))
    lex=load(bank/"lexicon.json")
    hashes=load(bank/"capture-checksums.json")
    pad=960
    receptive,stride=1,1
    for width,factor in zip(net.config.conv_kernel,net.config.conv_stride,strict=True):
        receptive+=(width-1)*stride
        stride*=factor
    rows=[]
    for i,row in enumerate(load(bank/"teacher-alignments.json"),1):
        path=Path(row["path"])
        if sha256(path.read_bytes()).hexdigest()!=hashes[row["uid"]]:
            raise ValueError(f"Changed training recording {row['uid']}")
        signal=pcm(path)[row["start"]:row["stop"]]
        wave=np.pad(resample_poly(signal.astype(np.float32)/32768,640,441),pad)
        features=fe(wave,sampling_rate=16000,return_tensors="pt")
        logits=net(**{k:v.to(device) for k,v in features.items()}).logits.cpu()[0].log_softmax(-1).numpy()
        phones=lex[row["word"]]
        track=forced_path(logits,[vocab[p] for p in phones],net.config.pad_token_id)
        positions=(np.arange(len(track))*stride+(receptive-1)/2-pad)*RATE/16000
        supports=[positions[track==j] for j in range(1,2*len(phones),2)]
        cuts=[max(1,min(len(signal)-1,round((a[-1]+b[0])*.5))) for a,b in zip(supports[:-1],supports[1:],strict=True)]
        edges=[0,*cuts,len(signal)]
        if any(a>=b for a,b in zip(edges[:-1],edges[1:],strict=True)):
            raise ValueError(f"Degenerate phone alignment for {row['uid']}")
        rows.append(dict(row,phones=phones,phone_edges=edges))
        if i%48==0:
            print(i,"teacher phone paths",flush=True)
    save(out/"phone-alignments.json",rows)
    save(out/"alignment-protocol.json",dict(model=MODEL,revision=REVISION,emission_steps_ms=1000*stride/16000,
        source=bank.name,n=len(rows)))


def holdout(panel,bank,scale,out):
    source,module,_=archived_model(panel)
    previous=bank.parent/"standalone-coda-dose-fresh-1"
    used=seen_prompts(source,panel,bank)
    for path in (scale/"heldout-plan.json",scale/"stock-local"/"training-plan.json",
                 scale/"training-plan.json",previous/"audio.json"):
        used.update(tuple(tokenise(row["text"])) for row in load(path))
    alignment=load(out/"phone-alignments.json")
    trained={r["word"] for r in alignment if not r["validation"]}
    withheld={r["word"] for r in alignment if r["validation"]}
    if trained & (withheld|set(NEW)) or withheld & set(NEW):
        raise ValueError("A test word appears in the phone-transfer training data")
    rows=[]
    for i,word in enumerate(sorted(withheld)):
        for voice in (1,2,3):
            frame=("Can {} hear that {} {}?","{} can choose the {} {}.")[(i+voice)%2]
            options=sorted(((p,c) for p in PRONOUNS for c in COLORS),
                           key=lambda pair:digest(f"phone-transfer-v1/{word}/{voice}/{pair}"))
            for pronoun,color in options:
                text=frame.format(pronoun,color,word).capitalize()
                key=tuple(tokenise(text))
                if key not in used:
                    used.add(key)
                    break
            else:
                raise ValueError(f"No held prompt for {word}/{voice}")
            rows.append(dict(uid=f"phone-transfer-{word}-{voice}",text=text,word=word,
                             voice=VOICES[voice],voice_index=voice))
    capture_plan(module,rows,out/"stock")


def duration_prior(rows):
    by_phone=defaultdict(list)
    by_position=defaultdict(list)
    for row in rows:
        for i,(phone,samples) in enumerate(zip(row["phones"],np.diff(row["phone_edges"]),strict=True)):
            position="final" if i+1==len(row["phones"]) else "initial" if i==0 else "inside"
            by_phone[phone].append(int(samples))
            by_position[phone,position].append(int(samples))
    return dict(by_phone={k:median(v) for k,v in by_phone.items()},
                by_position={"|".join(k):median(v) for k,v in by_position.items()},
                fallback=median(v for samples in by_phone.values() for v in samples))


def phone_edges(phones,timing):
    amounts=[]
    for i,phone in enumerate(phones):
        position="final" if i+1==len(phones) else "initial" if i==0 else "inside"
        amounts.append(timing["by_position"].get(f"{phone}|{position}",
                       timing["by_phone"].get(phone,timing["fallback"])))
    return np.r_[0.,np.cumsum(amounts)/sum(amounts)]


def phone_condition(phones,indices,timing):
    edges=torch.tensor(phone_edges(phones,timing),dtype=torch.float32)
    centers=(torch.arange(FRAMES)+.5)/FRAMES
    active=torch.searchsorted(edges[1:-1],centers)
    padded=["#"]+list(phones)+["#"]
    encoded=torch.tensor([indices.get(p,indices["?"]) for p in padded])
    blocks=[F.one_hot(encoded[active+offset],num_classes=len(indices)).float() for offset in (0,1,2)]
    for block in blocks:
        block[:,indices["?"]]=0
    spans=edges[active+1]-edges[active]
    local=(centers-edges[active])/spans
    return torch.cat((*blocks,local[:,None],spans[:,None]),dim=1).T


def features(prior_spectrum,duration,voice,phones,indices,timing):
    coarse=F.adaptive_avg_pool2d(prior_spectrum[None,None],(COARSE,FRAMES))[0,0]
    temporal=phone_condition(phones,indices,timing)
    speaker=F.one_hot(torch.tensor(voice-1),num_classes=3).float()[:,None].expand(-1,FRAMES)
    global_data=torch.cat((coarse,speaker,torch.linspace(0,1,FRAMES)[None],
                           torch.full((1,FRAMES),float(duration.log()))))
    return {
        "sequence":torch.cat((global_data,temporal)),
        "pooled":torch.cat((global_data,temporal.mean(dim=1,keepdim=True).expand_as(temporal))),
    }


@torch.inference_mode()
def data(panel,out):
    _,module,base=archived_model(panel)
    analysis=import_module("evaluate_batch")
    aligned=load(out/"phone-alignments.json")
    fit=[r for r in aligned if not r["validation"]]
    index={p:i for i,p in enumerate(["#","?"]+sorted({p for r in fit for p in r["phones"]}))}
    timing=duration_prior(fit)
    feature_sets={kind:[] for kind in KINDS}
    ref,baseline,held=[],[],[]
    for row in aligned:
        voice=row["voice_index"]
        pred,durations=acoustic(module,base,row)
        pri=base.bank.correct(pred,row["text"],voice)[-1].clamp(0,9)
        target=pcm(row["path"])[row["start"]:row["stop"]]
        count=round(float(durations[-1])*RATE/module.hop)*module.hop
        resized=time_scale(target.astype(np.float64),count)/32768
        spec=torch.log1p(8*torch.stft(torch.tensor(resized,dtype=torch.float32),analysis.fft,module.hop,
                     window=analysis.window,return_complex=True).abs())
        store=F.interpolate(spec[None],FRAMES,mode="linear",align_corners=True)[0]
        encoded=features(pri,durations[-1],voice,row["phones"],index,timing)
        for kind,x in encoded.items():
            feature_sets[kind].append(x)
        ref.append(store)
        baseline.append(pri)
        held.append(row["validation"])
    torch.save(dict(x={kind:torch.stack(xs) for kind,xs in feature_sets.items()},ref=torch.stack(ref),
               base=torch.stack(baseline),held=torch.tensor(held)),out/"dataset.pt")
    save(out/"protocol.json",dict(phones=index,timing=timing,train_word_types=sorted({r["word"] for r in fit}),
        withheld_word_types=sorted({r["word"] for r in aligned if r["validation"]}),updates=STEPS,seeds=SEEDS,
        train_cases=len(fit),reference_cases=sum(held),
        inference="Frozen model predicts duration and unchanged carrier. A phoneme-conditioned residual "
                  "adjusts only the final-word magnitude.",
        comparison="The two arms see the same pronunciation features and have identical parameter counts. "
                   "The pooled arm averages the phone features over time. The sequence arm keeps their "
                   "positions from the deterministic phone-duration prior estimated from training audio."))


class Head(nn.Module):
    def __init__(self,width):
        super().__init__()
        self.net=nn.Sequential(nn.Conv1d(width,96,5,padding=2),nn.SiLU(),
            nn.Conv1d(96,96,5,padding=2),nn.SiLU(),nn.Conv1d(96,BINS,1))
        nn.init.zeros_(self.net[-1].weight)
        nn.init.zeros_(self.net[-1].bias)

    def forward(self,x):
        return self.net(x)


def fit(out,device):
    torch.set_num_threads(3)
    if device=="mps":
        torch.mps.set_per_process_memory_fraction(.34)
    data=torch.load(out/"dataset.pt",weights_only=True)
    held=data["held"]
    train=torch.where(~held)[0]
    val=torch.where(held)[0].to(device)
    prior,target=data["base"].to(device),data["ref"].to(device)
    logs=[]
    each=torch.linspace(0,1,FRAMES,device=device)
    taper=.5-.5*torch.cos(torch.pi*(each/.14).clamp(0,1))
    for seed in SEEDS:
        for kind in KINDS:
            torch.manual_seed(seed)
            sampling=torch.Generator().manual_seed(seed+17)
            x=data["x"][kind]
            avg=torch.zeros(x.shape[1])
            scale=torch.ones(x.shape[1])
            avg[:COARSE]=x[train,:COARSE].mean((0,2))
            scale[:COARSE]=x[train,:COARSE].std((0,2)).clamp_min(.08)
            x=((x-avg[:,None])/scale[:,None]).to(device)
            net=Head(x.shape[1]).to(device)
            opt=torch.optim.AdamW(net.parameters(),lr=.0015)
            for _ in range(STEPS):
                batch=train[torch.randint(len(train),(24,),generator=sampling)].to(device)
                error=prior[batch]+taper*net(x[batch])-target[batch]
                loss=error.abs().mean()+.35*error.diff(dim=2).abs().mean()+.15*error.diff(dim=1).abs().mean()
                opt.zero_grad()
                loss.backward()
                opt.step()
            with torch.inference_mode():
                pred=(prior[val]+taper*net(x[val])).clamp(0,9)
                logs.append(dict(seed=seed,arm=kind,validation_mae=float((pred-target[val]).abs().mean().cpu()),
                   baseline_mae=float((prior[val]-target[val]).abs().mean().cpu()),
                   params=sum(p.numel() for p in net.parameters())))
            torch.save(dict(weights={n:v.cpu() for n,v in net.state_dict().items()},avg=avg,scale=scale),
                       out/f"{kind}-{seed}.pt")
            print(logs[-1],flush=True)
    save(out/"fit.json",logs)


def audit_timing(out):
    prior=load(out/"protocol.json")["timing"]
    cases=[r for r in load(out/"phone-alignments.json") if r["validation"]]
    estimated,uniform=[],[]
    for row in cases:
        cuts=np.asarray(row["phone_edges"],dtype=float)
        measured=cuts[1:-1]/cuts[-1]
        clock=phone_edges(row["phones"],prior)[1:-1]
        evenly_spaced=np.linspace(0,1,len(cuts))[1:-1]
        estimated.extend((1000*abs(clock-measured)*cuts[-1]/RATE).tolist())
        uniform.extend((1000*abs(evenly_spaced-measured)*cuts[-1]/RATE).tolist())
    save(out/"timing-audit.json",dict(held_words=len({r["word"] for r in cases}),held_captures=len(cases),
         internal_boundaries=len(estimated),relative_prior_median_abs_ms=median(estimated),
         uniform_median_abs_ms=median(uniform)))


@torch.inference_mode()
def render(panel,bank,scale,out):
    _,module,base=archived_model(panel)
    meta=load(out/"protocol.json")
    lex=load(bank/"lexicon.json")|NEW
    held=load(out/"stock"/"training-plan.json")
    cases=[dict(r,cohort="unseen_word",stock=r["path"]) for r in held]
    cases.extend(dict(r,cohort="short_context",stock=r["files"]["stock"]) for r in load(scale/"audio.json")
                 if r["cohort"]=="local_context_shift")
    nets={}
    for kind in KINDS:
        for seed in SEEDS:
            state=torch.load(out/f"{kind}-{seed}.pt",weights_only=True)
            model=Head(len(state["avg"])).eval()
            model.load_state_dict(state["weights"])
            nets[kind,seed]=model,state["avg"],state["scale"]
    rows,receipts=[],[]
    phase=torch.linspace(0,1,FRAMES)
    taper=.5-.5*torch.cos(torch.pi*(phase/.14).clamp(0,1))
    for row in cases:
        uid,voice,text=row["uid"],row["voice_index"],row["text"]
        word=tokenise(text)[-1]
        pred,times=acoustic(module,base,row)
        p=base.bank.correct(pred,text,voice)
        lengths=(times*RATE/module.hop).round().int().tolist()
        cut=round((sum(lengths[:-1])-.5)*module.hop)

        def emit(spec):
            magnitude=module.expand(spec,lengths)
            wave=module.norm(module.waveform(magnitude,(magnitude.shape[-1]-1)*module.hop/RATE))
            wave=module.apply_gain(wave,base.gain[str(voice)]["alpha"])
            return np.rint(np.clip(wave,-1,1)*32767).astype(np.int16)

        normal=emit(p)
        if row["cohort"]=="short_context":
            original=Path(row["files"]["full"])
            if not np.array_equal(normal,pcm(original)):
                raise ValueError(f"Original baseline differs at {uid}")
        else:
            original=out/f"{uid}-full.wav"
            write(original,RATE,normal)
        files={"full":str(original),"stock":row["stock"]}
        prior=p[-1].clamp(0,9)
        encoded=features(prior,times[-1],voice,lex[word],meta["phones"],meta["timing"])
        candidates={f"{kind}-{seed}":(kind,seed,encoded[kind]) for kind,seed in nets}
        if row["cohort"]=="unseen_word":
            reversed_context=features(prior,times[-1],voice,tuple(reversed(lex[word])),
                                      meta["phones"],meta["timing"])["sequence"]
            candidates["reversed-8111"]=("sequence",8111,reversed_context)
        for arm,(kind,seed,feature) in candidates.items():
            model,avg,scale_by_feature=nets[kind,seed]
            changed=p.clone()
            changed[-1]=(prior+taper*model(((feature-avg[:,None])/scale_by_feature[:,None])[None])[0]).clamp(0,9)
            wave=replace_ending(normal,emit(changed),cut)
            if len(wave)!=len(normal) or not np.array_equal(wave[:cut],normal[:cut]):
                raise ValueError(f"Changed carrier or frame count for {uid}/{arm}")
            file=out/f"{uid}-{arm}.wav"
            write(file,RATE,wave)
            files[arm]=str(file)
            receipts.append(dict(uid=uid,arm=arm,sha256=sha256(file.read_bytes()).hexdigest()))
        rows.append(dict(row,files=files,word=word,phones=lex[word],generated_cut=cut,
                         unknown_phones=sorted(set(lex[word])-set(meta["phones"]))))
    save(out/"audio.json",rows)
    save(out/"render-receipts.json",receipts)


def grade(scale,out,judge):
    from media_library.unified_say_diagnostic_asr import recognize_ctc
    from media_library.unified_speech_fresh_benchmark import whisper_grades

    rows=load(out/"audio.json")
    short={r["uid"] for r in rows if r["cohort"]=="short_context"}
    reused=[r for r in load(scale/f"{judge}.json") if r["uid"] in short and r["arm"] in ("full","stock")]
    fresh=[dict(r,group=r["cohort"],files={a:f for a,f in r["files"].items()
                         if r["uid"] not in short or a not in ("full","stock")}) for r in rows]
    if judge=="whisper":
        raw=out/"whisper-new.json"
        try:
            whisper_grades(fresh,raw,"base.en.pt","mps")
        except RuntimeError:
            whisper_grades(fresh,raw,"base.en.pt","cpu")
        scored=load(raw)
    else:
        scored=recognize_ctc(fresh,batch_exact_lengths=True)
    save(out/f"{judge}.json",reused+scored)


def phone_crops(out):
    from media_library.unified_speech_say_timing import Aligner,timeline

    folder=out/"phone-crops"
    folder.mkdir(exist_ok=True)
    aligner=Aligner()
    pad=round(.08*RATE)
    rows=[]
    for ordinal,r in enumerate(load(out/"audio.json")):
        if r["cohort"]!="unseen_word":
            continue
        uid=r["uid"]
        stock=r["files"]["stock"]
        stock_cut=timeline(pcm(stock)/32768,aligner.boundaries(stock,tokenise(r["text"])))[-1][0]
        files={}
        for arm,path in r["files"].items():
            cut=stock_cut if arm=="stock" else r["generated_cut"]
            clip=folder/f"{uid}-{arm}.wav"
            write(clip,RATE,np.pad(pcm(path)[cut:],(pad,pad)))
            files[arm]=str(clip)
        phones=r["phones"]
        rows.append(dict(r,files=files,pair_id=ordinal,expected=phones,competitor=phones[:-1],
                         alternate=f"{r['word']} minus last phoneme",prefix_options=[[]]))
    save(folder/"audio.json",rows)


def summarize(out):
    rows={r["uid"]:r for r in load(out/"audio.json")}
    expected={(uid,a) for uid,r in rows.items() for a in r["files"]}
    judges={}
    for judge in ("whisper","grapheme"):
        records=load(out/f"{judge}.json")
        scores={(r["uid"],r["arm"]):r for r in records}
        if len(records)!=len(expected) or set(scores)!=expected:
            raise ValueError(f"Incomplete grades for {judge}")
        judges[judge]=scores

    def final(records,uid,arm):
        return tokenise(records[uid,arm]["transcript"])[-1:]==[rows[uid]["word"]]

    def joint(uid,arm):
        return all(final(r,uid,arm) for r in judges.values())

    summary={}
    for cohort in ("unseen_word","short_context"):
        ids=[uid for uid,r in rows.items() if r["cohort"]==cohort]
        arms={}
        for arm in rows[ids[0]]["files"]:
            hits=[uid for uid in ids if joint(uid,arm)]
            arms[arm]=dict(joint=len(hits),joint_word_types=len({rows[u]["word"] for u in hits}),
                by_judge={j:dict(final=sum(final(x,uid,arm) for uid in ids),
                    exact=sum(x[uid,arm]["errors"]==0 for uid in ids),errors=sum(x[uid,arm]["errors"] for uid in ids))
                    for j,x in judges.items()})
        paired={}
        for seed in SEEDS:
            old,new=f"pooled-{seed}",f"sequence-{seed}"
            paired[str(seed)]=dict(rescues=sum(not joint(u,old) and joint(u,new) for u in ids),
                regressions=sum(joint(u,old) and not joint(u,new) for u in ids))
        summary[cohort]=dict(cases=len(ids),arms=arms,sequence_vs_pooled=paired)
    save(out/"scores.json",summary)
    options=[(uid,seed) for uid,row in rows.items() if row["cohort"]=="unseen_word"
             for seed in SEEDS if joint(uid,f"sequence-{seed}") and not joint(uid,"full")]
    picked,seed=options[0] if options else (next(iter(rows)),SEEDS[0])
    demo=rows[picked]
    order=("full",f"pooled-{seed}",f"sequence-{seed}","stock")
    pause=np.zeros(round(.5*RATE),dtype=np.int16)
    write(out/"listen-phone-transfer.wav",RATE,np.concatenate([
        part for arm in order for part in (pcm(demo["files"][arm]),pause)
    ]))
    save(out/"listening.json",dict(uid=demo["uid"],text=demo["text"],order=order,selected_for_gain=bool(options)))
    for k,r in summary.items():
        print(k,{a:v["joint"] for a,v in r["arms"].items()},flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=("align","holdout","data","fit","render","whisper","grapheme",
                                    "phone-crops","phones","timing-audit","summarize"))
    p.add_argument("panel",type=Path)
    p.add_argument("bank",type=Path)
    p.add_argument("scale",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--device",choices=("cpu","mps"),default="mps" if torch.backends.mps.is_available() else "cpu")
    a=p.parse_args()
    if a.stage=="align":
        align(a.bank,a.out)
    elif a.stage=="holdout":
        holdout(a.panel,a.bank,a.scale,a.out)
    elif a.stage=="data":
        data(a.panel,a.out)
    elif a.stage=="fit":
        fit(a.out,a.device)
    elif a.stage=="render":
        render(a.panel,a.bank,a.scale,a.out)
    elif a.stage=="phone-crops":
        phone_crops(a.out)
    elif a.stage=="phones":
        phone_score(a.out)
    elif a.stage=="timing-audit":
        audit_timing(a.out)
    elif a.stage=="summarize":
        summarize(a.out)
    else:
        grade(a.scale,a.out,a.stage)
