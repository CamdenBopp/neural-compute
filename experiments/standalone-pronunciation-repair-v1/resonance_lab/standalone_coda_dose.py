"""Select conservative ending repairs on development speech and verify on fresh words."""
import argparse
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from statistics import median

import numpy as np
from scipy.io.wavfile import write
from scipy.signal import stft
import torch

from media_library.unified_speech_strategy import capture_reference, load, save
from media_library.unified_speech_word_repair import RATE, tokenise
from .final_stop_shape import pcm
from .standalone_aligned_coda import BG_ARM, SEEDS, Head, apply_suffix, feature
from .standalone_coda_repair import CODA_CONTRASTS, acoustic, archived_model, replace_ending
from .standalone_context_generalization import VOICES

DOSES = (0.125, 0.25, 0.5, 1.)
NEW = dict(
    jeep=("dʒ","iː","p"), ship=("ʃ","ɪ","p"), pet=("p","ɛ","t"), rat=("ɹ","æ","t"),
    cheek=("tʃ","iː","k"), week=("w","iː","k"), gold=("ɡ","oʊ","l","d"), sand=("s","æ","n","d"),
    dime=("d","aɪ","m"), rhyme=("ɹ","aɪ","m"), seal=("s","iː","l"), cool=("k","uː","l"),
)
FAMILIAR = dict(p="shop",t="gate",k="lake",d="yard",m="farm",l="wall")
MIN_MARGIN = 2.
LEXICAL_SLACK = .5


def key(dose,seed):
    return f"dose-{dose:g}-{seed}" if dose else BG_ARM


def seen_prompts(source,panel,prior):
    seen = {tuple(tokenise(r["text"])) for r in load(panel/"audio.json")}
    for name in ("manifest.json","../contrast-groups/manifest.json","../artifact-scale/manifest.json",
                 "../lj-limited-1/plan.json","../dectalk-sentences-1/manifest.json",
                 "../dectalk-sentences-plus-1000/manifest.json","../corpus-scale-1/manifest.json"):
        seen.update(tuple(tokenise(r if isinstance(r,str) else r["text"])) for r in load(source/name))
    for r in load(prior/"capture-plan.json"):
        seen.add(tuple(tokenise(r["text"])))
    return seen


def fresh_plan(source,panel,prior):
    train = load(prior/"protocol.json")
    held = set(CODA_CONTRASTS)|set(train["train_words"])|set(train["validation_words"])
    if held & set(NEW):
        raise ValueError("A prospective final word appears in an older evaluation or repair split")
    seen = seen_prompts(source,panel,prior)
    choices = []
    for i,word in enumerate(NEW):
        for voice in (1,2,3):
            question = (i+voice)%2==0
            template = ("Can {} see the {} {}?" if question else "{} will get the {} {}.")
            pool = [template.format(pron,color,word).capitalize()
                    for pron in ("we","you","they","she","he") for color in ("blue","green","pink","red")]
            pool.sort(key=lambda text:sha256(f"prospective-coda-v1/{voice}/{text}".encode()).digest())
            text = next(t for t in pool if tuple(tokenise(t)) not in seen)
            seen.add(tuple(tokenise(text)))
            choices.append(dict(uid=f"prospective-{word}-{voice}",text=text,word=word,voice=VOICES[voice],
                                voice_index=voice,pair_id=i,group="prospective"))
    return choices


@torch.inference_mode()
def render(panel,prior,out,split):
    source,module,model = archived_model(panel)
    protocol = load(prior/"protocol.json")
    lexicon = CODA_CONTRASTS if split=="dev" else NEW
    rows = [r for r in load(prior/"audio.json") if r["voice_index"]==1] if split=="dev" else fresh_plan(source,panel,prior)
    out.mkdir(parents=True,exist_ok=False)
    models = {}
    for seed in SEEDS:
        state = torch.load(prior/f"aligned-{seed}.pt",weights_only=True)
        net = Head(len(state["mean"])).eval()
        net.load_state_dict(state["weights"])
        models[seed] = net,state["mean"],state["std"]
    results, receipts = [], []
    for row in rows:
        uid,text,voice = row["uid"],row["text"],row["voice_index"]
        word = tokenise(text)[-1]
        spectra,duration = acoustic(module,model,row)
        spectra = model.bank.correct(spectra,text,voice)
        steps = (duration*RATE/module.hop).round().int().tolist()
        full = module.expand(spectra,steps)
        cut = round((sum(steps[:-1])-.5)*module.hop)

        def synth(spec):
            audio = module.norm(module.waveform(spec,(spec.shape[-1]-1)*module.hop/RATE))
            wave = module.apply_gain(audio,model.gain[str(voice)]["alpha"])
            return np.rint(np.clip(wave,-1,1)*32767).astype(np.int16)

        original = synth(full)
        if split=="dev":
            base_path = Path(row["files"][BG_ARM])
            if not np.array_equal(pcm(base_path),original):
                raise ValueError(f"The development control differs on {uid}")
        else:
            base_path = out/f"{uid}-{BG_ARM}.wav"
            write(base_path,RATE,original)
        files = {BG_ARM:str(base_path)}
        x = feature(spectra[-1],duration[-1],voice,lexicon[word][-2:],text.endswith("?"),
                    protocol["phonetic_categories"])
        ending = full[:,-steps[-1]:]
        for seed,(net,center,scale) in models.items():
            prediction,edge = net(((x-center)/scale)[None])
            boundary = float(edge[0].clamp(.22,.84))
            corrected = apply_suffix(ending,prediction[0],boundary)
            for dose in DOSES:
                arm = key(dose,seed)
                working = full.clone()
                working[:,-steps[-1]:] = torch.lerp(ending,corrected,dose) if dose<1 else corrected
                candidate = replace_ending(original,synth(working),cut)
                if len(candidate)!=len(original) or not np.array_equal(candidate[:cut],original[:cut]):
                    raise ValueError(f"Changed duration or prefix on {uid} / {arm}")
                if split=="dev" and dose==1:
                    path = Path(row["files"][f"aligned-{seed}"])
                    if not np.array_equal(candidate,pcm(path)):
                        raise ValueError(f"Did not reproduce the full-dose control on {uid} / {arm}")
                else:
                    path = out/f"{uid}-{arm}.wav"
                    write(path,RATE,candidate)
                files[arm] = str(path)
                receipts.append(dict(uid=uid,arm=arm,sha256=sha256(path.read_bytes()).hexdigest()))
        results.append(dict(row,word=word,files=files,generated_cut=cut))
    save(out/"audio.json",results)
    save(out/"render-receipts.json",receipts)
    save(out/"lexicon.json",lexicon)
    save(out/"protocol.json",dict(split=split,cases=len(results),doses=DOSES,seeds=SEEDS,
         gate=dict(min_final_phone_margin=MIN_MARGIN,min_blank_margin=MIN_MARGIN,
                   minimum_lexical_margin=LEXICAL_SLACK),
         rule="Reject all edits when the baseline passes the frozen phonetic gate. Otherwise use "
              "the passing candidate with highest inclusion margin, breaking ties by smaller dose and seed.",
         dose_tuning="Keep baseline unless a shared nonzero dose gains on development in aggregate "
                     "and causes no net joint-word regression under either seed."))


def stock_controls(out):
    from media_library.unified_speech_say_timing import Aligner,timeline

    rows = load(out/"audio.json")
    if load(out/"protocol.json")["split"]!="fresh":
        raise ValueError("Fresh stock controls require the prospective panel")
    aligner = Aligner()

    def capture(row):
        path = out/f"{row['uid']}-stock.wav"
        capture_reference(row,path)
        return path

    with ThreadPoolExecutor(max_workers=4) as pool:
        paths = list(pool.map(capture,rows))
    controls = []
    for row,path in zip(rows,paths,strict=True):
        wave = pcm(path)
        cuts = aligner.boundaries(path,tokenise(row["text"]))
        cut,_ = timeline(wave/32768,cuts)[-1]
        controls.append(dict(row,files={"stock":str(path)},generated_cut=cut))
    save(out/"stock.json",controls)


@torch.inference_mode()
def matched_controls(panel,prior,fresh,out):
    source,module,model = archived_model(panel)
    seen = seen_prompts(source,panel,prior)
    texts = [tokenise(r["text"]) for r in load(source/"manifest.json") if r["split"]=="train"]
    exposure = Counter(w for words in texts for w in words)
    final = Counter(words[-1] for words in texts)
    out.mkdir(parents=True,exist_ok=False)
    rows = []
    for row in load(fresh/"audio.json"):
        uid,word,voice = row["uid"],row["word"],row["voice_index"]
        prior_word = FAMILIAR[NEW[word][-1]]
        tokens = tokenise(row["text"])
        replacement = (*tokens[:-1],prior_word)
        if replacement in seen:
            continue
        seen.add(replacement)
        text = " ".join(replacement).capitalize()+row["text"][-1]
        path = out/f"{uid}-familiar.wav"
        wave = model.render(text,voice)
        write(path,RATE,np.rint(np.clip(wave,-1,1)*32767).astype(np.int16))
        rows.append(dict(row,text=text,word=prior_word,files={"familiar":str(path)},
                         original_word=word,original_text=row["text"]))
    if len({r["original_word"] for r in rows})!=len(NEW):
        raise ValueError("The matched comparison omits a prospective final word")

    def teacher(row):
        path = out/f"{row['uid']}-stock.wav"
        capture_reference(row,path)
        row["files"]["stock"]=str(path)

    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(teacher,rows))
    save(out/"candidates.json",rows)
    save(out/"word-exposure.json",{word:dict(any_position=exposure[word],final_position=final[word])
         for word in sorted(set(NEW)|set(FAMILIAR.values()))})


def summarize_matched(fresh,out):
    cases = {r["uid"]:r for r in load(out/"candidates.json")}
    result = {}
    for judge in ("whisper","grapheme"):
        low = [r for r in load(fresh/f"{judge}.json") if r["uid"] in cases and r["arm"] in (BG_ARM,"stock")]
        familiar = load(out/f"{judge}.json")
        if len(low)!=2*len(cases) or len(familiar)!=2*len(cases):
            raise ValueError(f"Missing matched evidence for {judge}")
        result[judge] = {}
        for label, entries in (("low_exposure",low),("familiar",familiar)):
            result[judge][label] = {(r["uid"],r["arm"]=="stock"):
                tokenise(r["transcript"])[-1:]==[cases[r["uid"]]["original_word" if label=="low_exposure" else "word"]]
                for r in entries}
    summary = {}
    for label in ("low_exposure","familiar"):
        for stock in (False,True):
            hits = {j:[v[label][uid,stock] for uid in cases] for j,v in result.items()}
            summary[f"{label}_{'stock' if stock else 'generated'}"] = dict(
                joint=sum(all(d) for d in zip(*hits.values())),**{j:sum(v) for j,v in hits.items()})
    save(out/"scores.json",dict(cases=len(cases),scores=summary))
    demo = cases.get("prospective-dime-3",next(iter(cases.values())))
    uid = demo["uid"]
    original = next(r for r in load(fresh/"candidates.json") if r["uid"]==uid)
    files = {"low_exposure_generated":original["files"][BG_ARM],"familiar_generated":demo["files"]["familiar"],
             "low_exposure_stock":original["files"]["stock"],"familiar_stock":demo["files"]["stock"]}
    pause = np.zeros(round(.5*RATE),dtype=np.int16)
    write(out/"listen-matched-exposure.wav",RATE,np.concatenate([
        part for path in files.values() for part in (pcm(path),pause)
    ]))
    save(out/"listening.json",dict(uid=uid,order=list(files),files=files,
                                  low_exposure=demo["original_text"],familiar=demo["text"]))
    print(summary,flush=True)


def phones(out):
    from .phone_contrast_score import run

    folder = out/"phone-crops"
    folder.mkdir(exist_ok=True)
    lexicon = load(out/"lexicon.json")
    pad = round(.08*RATE)
    controls = out/"stock.json"
    rows = load(out/"audio.json") + (load(controls) if controls.exists() else [])
    cases = []
    for row in rows:
        uid,word = row["uid"],row["word"]
        expected = lexicon[word]
        files = {}
        for arm,path in row["files"].items():
            destination = folder/f"{uid}-{arm}.wav"
            write(destination,RATE,np.pad(pcm(path)[row["generated_cut"]:],(pad,pad)))
            files[arm] = str(destination)
        cases.append(dict(row,files=files,word=word,alternate=f"{word} with its final phone removed",
            expected=expected,competitor=expected[:-1],prefix_options=[[]]))
    save(folder/"audio.json",cases)
    hypotheses = {word:[sequence] for word,sequence in lexicon.items()}
    hypotheses.update({f"without:{word}":[sequence[:-1]] for word,sequence in lexicon.items()})
    run(folder,folder,out/"phone-contrasts",synthetic_only=True,match_arm=BG_ARM,exact_lengths=True,audit_outputs=True,
        candidate_lexicon=hypotheses)


def passes(grade,word):
    lexical = grade["lexical_loglik"]
    word_cost = lexical[word]
    second = max(score for label,score in lexical.items() if label!=word and not label.startswith("without:"))
    return (word_cost-lexical[f"without:{word}"]>=MIN_MARGIN and
            word_cost-grade["blank_loglik"]>=MIN_MARGIN and word_cost-second>=LEXICAL_SLACK)


def route(out,dev):
    rows = load(out/"audio.json")
    words = load(out/"lexicon.json")
    stock = {r["uid"]:r for r in load(out/"stock.json")} if (out/"stock.json").exists() else {}
    data = {(r["uid"],r["arm"]):r for r in load(out/"phone-contrasts"/"grades.json")}
    receipts, selection = [], []
    fixed = load(dev/"frozen-dose.json")["dose"] if dev else None
    for row in rows:
        uid,word = row["uid"],row["word"]
        base_pass = passes(data[uid,BG_ARM],word)
        options = [(dose,seed) for dose in DOSES for seed in SEEDS if passes(data[uid,key(dose,seed)],word)]
        if base_pass or not options:
            picked = BG_ARM
        else:
            dose,seed = max(options,key=lambda p:(data[uid,key(*p)]["margin"],-p[0],-p[1]))
            picked = key(dose,seed)
        files = {BG_ARM:row["files"][BG_ARM],"gated":row["files"][picked]}
        if fixed is None:
            files.update(row["files"])
        else:
            for seed in SEEDS:
                files[f"fixed-{seed}"] = row["files"][key(fixed,seed)]
                files[f"full-dose-{seed}"] = row["files"][key(1.,seed)]
        if uid in stock:
            files.update(stock[uid]["files"])
        selection.append(dict(row,files=files))
        stock_grade = data[uid,"stock"] if uid in stock else None
        receipts.append(dict(uid=uid,base_pass=base_pass,edited=picked!=BG_ARM,picked=picked,
              passing_candidates=len(options),stock_pass=passes(stock_grade,word) if stock_grade else None,
              stock_wrong_requests=sum(passes(stock_grade,w) for w in words if w!=word) if stock_grade else None))
    save(out/"candidates.json",selection)
    save(out/"route.json",receipts)


def grade(out,judge):
    from media_library.unified_say_diagnostic_asr import recognize_ctc
    from media_library.unified_speech_fresh_benchmark import whisper_grades

    rows = load(out/"candidates.json")
    # Score each different WAV once. A policy that retains the original reuses its exact transcript.
    aliases, unique = {}, []
    for row in rows:
        by_path = {}
        for arm,path in row["files"].items():
            aliases[row["uid"],arm] = by_path.setdefault(path,arm)
        unique.append(dict(row,files={arm:path for path,arm in by_path.items()}))
    if judge=="whisper":
        raw=out/"whisper-unique.json"
        try:
            whisper_grades(unique,raw,"base.en.pt","mps")
        except RuntimeError:
            whisper_grades(unique,raw,"base.en.pt","cpu")
        scored=load(raw)
    else:
        scored=recognize_ctc(unique,batch_exact_lengths=True)
    grades={(r["uid"],r["arm"]):r for r in scored}
    save(out/f"{judge}.json",[dict(grades[uid,source],arm=arm) for (uid,arm),source in aliases.items()])


def audit(out,prior):
    clock = {(r["uid"],r["arm"].rsplit("-",1)[1]):r["boundary_fraction"]
             for r in load(prior/"render-receipts.json") if r["arm"].startswith("aligned-")}
    measurements = defaultdict(list)
    for row in load(out/"audio.json"):
        def analysis(path):
            tail = pcm(path)[row["generated_cut"]:].astype(np.float32)/32768
            _,t,s = stft(tail,fs=RATE,nperseg=256,noverlap=201,boundary="even")
            return t,np.abs(s),len(tail)/RATE
        t,base,length = analysis(row["files"][BG_ARM])
        for arm,path in row["files"].items():
            if arm==BG_ARM:
                continue
            cut = clock[row["uid"],arm.rsplit("-",1)[1]]*length
            before,after = t<cut-.015,t>cut+.015
            _,current,_ = analysis(path)
            error = current-base
            magnitudes = [float(np.linalg.norm(error[:,m])/np.linalg.norm(base[:,m])) for m in (before,after)]
            measurements[arm].append(magnitudes)
    save(out/"magnitude-change.json",{arm:dict(cases=len(v),median_before=median(x[0] for x in v),
        median_after=median(x[1] for x in v)) for arm,v in measurements.items()})


def summarize(out,*,dev):
    rows = {r["uid"]:r for r in load(out/"candidates.json")}
    arms = tuple(next(iter(rows.values()))["files"])
    expected = {(uid,arm) for uid in rows for arm in arms}
    hits, sentences = {}, {}
    for judge in ("whisper","grapheme"):
        result = load(out/f"{judge}.json")
        if len(result)!=len(expected) or {(r["uid"],r["arm"]) for r in result}!=expected:
            raise ValueError(f"Missing or duplicated {judge} grades")
        hits[judge] = {(r["uid"],r["arm"]):tokenise(r["transcript"])[-1:]==[rows[r["uid"]]["word"]]
                       for r in result}
        sentences[judge] = {arm:dict(exact=sum(r["errors"]==0 for r in result if r["arm"]==arm),
                                     errors=sum(r["errors"] for r in result if r["arm"]==arm),
                                     words=sum(r["words"] for r in result if r["arm"]==arm)) for arm in arms}
    baseline = [all(v[uid,BG_ARM] for v in hits.values()) for uid in rows]
    decisions = load(out/"route.json")
    report = {}
    for arm in arms:
        joint = [all(v[uid,arm] for v in hits.values()) for uid in rows]
        report[arm] = dict(joint=sum(joint),rescue=sum(not a and b for a,b in zip(baseline,joint)),
                           regress=sum(a and not b for a,b in zip(baseline,joint)),
                           **{j:sum(r[uid,arm] for uid in rows) for j,r in hits.items()})
    outcomes = [dict(r, before={j:int(v[r["uid"],BG_ARM]) for j,v in hits.items()},
                     after={j:int(v[r["uid"],"gated"]) for j,v in hits.items()})
                for r in decisions if r["edited"]]
    save(out/"scores.json",dict(cases=len(rows),routes=sum(r["edited"] for r in decisions),
        baseline_gate=sum(r["base_pass"] for r in decisions),
        stock_gate=sum(r["stock_pass"] is True for r in decisions),
        stock_wrong_requests=sum(r["stock_wrong_requests"] or 0 for r in decisions),arms=report,
        sentence_metrics=sentences,changed_cases=outcomes))
    if dev:
        def delta(dose,seed):
            arm=report[key(dose,seed)]
            return arm["rescue"]-arm["regress"]
        eligible=[d for d in DOSES if all(delta(d,s)>=0 for s in SEEDS) and sum(delta(d,s) for s in SEEDS)>0]
        fixed=max(eligible,key=lambda d:(sum(delta(d,s) for s in SEEDS),-d)) if eligible else 0
        save(out/"frozen-dose.json",dict(dose=fixed,eligible=eligible,net={str(d):[delta(d,s) for s in SEEDS] for d in DOSES}))
    else:
        demo = rows[decisions[0]["uid"]]
        # If none were eligible, play a controlled original/partial/full comparison instead.
        chosen=next((r for r in decisions if r["edited"]),None)
        if chosen:
            demo=rows[chosen["uid"]]
            order=(BG_ARM,"gated","full-dose-4981","stock")
        else:
            original=next(r for r in load(out/"audio.json") if r["uid"]==demo["uid"])
            demo=dict(demo,files=dict(demo["files"],partial=original["files"][key(.25,4981)]))
            order=(BG_ARM,"partial","full-dose-4981","stock")
        pause=np.zeros(round(.5*RATE),dtype=np.int16)
        write(out/"listen-prospective-coda.wav", RATE,np.concatenate([
            part for a in order for part in (pcm(demo["files"][a]),pause)
        ]))
        save(out/"listening.json",dict(uid=demo["uid"],text=demo["text"],order=order,
                                      files={a:demo["files"][a] for a in order}))
    print(report,flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage",choices=("render","stock","phones","route","whisper","grapheme","audit","summarize",
                                    "matched","whisper-matched","grapheme-matched","summarize-matched"))
    p.add_argument("panel",type=Path)
    p.add_argument("prior",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--split",choices=("dev","fresh"),required=True)
    p.add_argument("--dev",type=Path)
    a=p.parse_args()
    if a.stage=="render":
        render(a.panel,a.prior,a.out,a.split)
    elif a.stage=="stock":
        stock_controls(a.out)
    elif a.stage=="phones":
        phones(a.out)
    elif a.stage=="route":
        if a.split=="fresh" and a.dev is None:
            p.error("Fresh routing requires --dev with the frozen development choice")
        route(a.out,a.dev)
    elif a.stage=="summarize":
        summarize(a.out,dev=a.split=="dev")
    elif a.stage=="audit":
        audit(a.out,a.prior)
    elif a.stage=="matched":
        matched_controls(a.panel,a.prior,a.out,a.out/"matched")
    elif a.stage=="summarize-matched":
        summarize_matched(a.out,a.out/"matched")
    elif a.stage.endswith("-matched"):
        grade(a.out/"matched",a.stage.removesuffix("-matched"))
    else:
        grade(a.out,a.stage)
