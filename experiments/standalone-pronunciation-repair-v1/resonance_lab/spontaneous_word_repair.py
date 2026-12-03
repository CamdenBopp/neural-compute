"""Apply generated-donor repair to naturally occurring standalone word errors."""
import argparse
from collections import Counter
from hashlib import sha256
from pathlib import Path

import numpy as np
from scipy.io.wavfile import write

from media_library.unified_speech_strategy import load, save
from media_library.unified_speech_word_repair import RATE, time_scale, tokenise
from .final_stop_shape import pcm
from .phone_localization import Observer, readout, replace
from .source_filter_targeted import pronunciation_bank
from .standalone_context_generalization import SOURCE
from .standalone_medial_repair import PANEL, CALIBRATION, TRANSFER, base_wave

ROOT = Path("artifacts/resonance")
ARCHIVES = ("standalone-context-generalization-1","standalone-coda-dose-fresh-1",
            "standalone-acoustic-adaptation-1","standalone-exposure-scale-1",
            "standalone-context-robustness-1","learned-source-filter-1")
COLORS = set("red blue green pink brown tall short".split())
VERBS = set("move pack say see hear choose take put read get keep walk stop pick".split())
IGNORE = set("a an the from to near did will can does not you he she we they it this that those and though then me him them".split())
ARMS = ("baseline","first-word","ranked-word","gated-word","donor-checked-word","routed-phone")
VERIFIED = ("accepted-word","accepted-phone")
MAX_CASES = 24


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def at_position(reference,transcript,position):
    from media_library.unified_say_diagnostic_asr import edits

    difference = edits(reference,tokenise(transcript))
    if any(i==position for i,_ in difference["deletions"]):
        return None
    changed = {i:new for i,_,new in difference["substitutions"]}
    return changed.get(position,reference[position])


def donor_prompts(word):
    if word in VERBS:
        return ("Will you {} the blue coat near the wall?","Can she {} the green book near the gate?",
                "They can {} the red shirt near the road?"),2
    if word in COLORS:
        return ("Can you see the {} coat near the wall?","They can hear the {} book near the gate.",
                "Will she see the {} shirt near the road?"),4
    return ("Can you see the red {} near the wall?","They can see the blue {} near the gate.",
            "Will she see the green {} near the road?"),5


def plan(out):
    out.mkdir(parents=True,exist_ok=True)
    exposure = Counter(w for r in load(SOURCE/"manifest.json") if r["split"]=="train" for w in tokenise(r["text"]))
    movies, seen = [], set()
    for archive in ARCHIVES:
        p = ROOT/archive
        w = {r["uid"]:r["transcript"] for r in load(p/"whisper.json") if r["arm"]=="full"}
        g = {r["uid"]:r["transcript"] for r in load(p/"grapheme.json") if r["arm"]=="full"}
        for row in load(p/"audio.json"):
            uid = row["uid"]
            key = (tuple(tokenise(row["text"])),row["voice_index"])
            if uid not in w or uid not in g or key in seen or "full" not in row["files"]:
                continue
            seen.add(key)
            ref = list(key[0])
            path = row["files"]["full"]
            for i,word in enumerate(ref):
                if word in IGNORE or not word.isascii() or not word.isalpha():
                    continue
                guesses = [at_position(ref,tx,i) for tx in (w[uid],g[uid])]
                agree_wrong = all(g!=word for g in guesses)
                agree_right = all(g==word for g in guesses)
                if not (agree_wrong or agree_right):
                    continue
                frames,position = donor_prompts(word)
                donors = [fmt.format(word) for fmt in frames]
                if any(tokenise(text)==ref for text in donors):
                    continue
                movies.append(dict(uid=f"{archive}-{uid}-{i}",word=word,text=row["text"],word_position=i,
                    voice_index=row["voice_index"],voice=row["voice"],source=path,archive=archive,
                    transcript_pair=[w[uid],g[uid]],reported_words=guesses,baseline_hash=digest(path),
                    exposure=exposure[word],cohort=("familiar_error" if exposure[word]>=50 else "sparse_error")
                    if agree_wrong else "correct_control",donors=donors,donor_position=position))
    chosen, used = [], set()
    for group in ("familiar_error","sparse_error","correct_control"):
        possible = [r for r in movies if r["cohort"]==group]
        possible.sort(key=lambda r:(not (r["reported_words"][0]==r["reported_words"][1] and r["reported_words"][0]),
                                    sha256(f"spontaneous-v1/{r['uid']}".encode()).digest()))
        usage = Counter()
        for row in possible:
            key = tuple(tokenise(row["text"])),row["voice_index"]
            if key in used or usage[row["word"]]>=3:
                continue
            chosen.append(row)
            used.add(key)
            usage[row["word"]]+=1
            if sum(r["cohort"]==group for r in chosen)==MAX_CASES:
                break
    lex = pronunciation_bank(sorted({w for r in chosen for text in [r["text"],*r["donors"]] for w in tokenise(text)}))
    save(out/"plan.json",chosen)
    save(out/"lexicon.json",lex)
    save(out/"selection.json",dict(pool=Counter(r["cohort"] for r in movies),chosen=Counter(r["cohort"] for r in chosen),
          archive_utterances=len(seen),same_wrong_word=sum(r["cohort"]!="correct_control" and
              r["reported_words"][0]==r["reported_words"][1] and r["reported_words"][0] is not None for r in chosen)))
    print(Counter(r["cohort"] for r in chosen),flush=True)


def prepare(out):
    from .standalone_coda_repair import archived_model

    _,module,model = archived_model(PANEL)
    folder = out/"donors"
    folder.mkdir(exist_ok=True)
    manifest,cache = [],{}
    for row in load(out/"plan.json"):
        original,edges = base_wave(module,model,row)
        if digest(row["source"])!=row["baseline_hash"] or not np.array_equal(original,pcm(row["source"])):
            raise ValueError(f"Frozen source model failed to reproduce {row['uid']}")
        word_pos = row["word_position"]
        donors = []
        for text in row["donors"]:
            key = text,row["voice_index"]
            if key not in cache:
                fresh,bounds = base_wave(module,model,dict(row,text=text))
                prefix = sha256(f"{key}".encode()).hexdigest()[:20]
                path = folder/f"{prefix}.wav"
                write(path,RATE,fresh)
                i = row["donor_position"]
                cache[key] = dict(path=str(path),text=text,slot=i,bounds=bounds[i:i+2],sha256=digest(path))
            donors.append(cache[key])
        manifest.append(dict(row,bounds=edges[word_pos:word_pos+2],donors=donors))
    save(out/"prepared.json",manifest)


def screen(out):
    obs = Observer()
    lex = load(out/"lexicon.json")
    threshold = load(CALIBRATION)["connected"]["threshold"]
    cache, records = {}, []
    for row in load(out/"prepared.json"):
        roles = [dict(path=row["source"],text=row["text"],slot=row["word_position"],
                      bounds=row["bounds"],sha256=row["baseline_hash"]),*row["donors"]]
        candidates = []
        for item in roles:
            path = item["path"]
            if path not in cache:
                if digest(path)!=item["sha256"]:
                    raise ValueError(f"Changed audio for {path}")
                wave = pcm(path)
                cache[path] = obs.emissions(wave),len(wave)
            emissions,length = cache[path]
            text = tokenise(item["text"])
            index = item["slot"]
            prefix = [p for w in text[:index] for p in lex[w]]
            suffix = [p for w in text[index+1:] for p in lex[w]]
            target = lex[text[index]]
            first,last = item["bounds"]
            scores = readout(obs,emissions,target,target,length,(prefix,),first,suffix)
            flag = scores["edit_margin"]>threshold and 0<=scores["center_sample"]<last-first
            candidates.append(dict(scores,flag=flag))
        best = min(range(3),key=lambda i:candidates[i+1]["edit_margin"])
        records.append(dict(uid=row["uid"],baseline=candidates[0],donors=candidates[1:],best=best))
        if len(records)%12==0:
            print(len(records),"spontaneous cases screened",flush=True)
    save(out/"screen.json",records)
    save(out/"protocol.json",dict(threshold=threshold,calibration_sha256=digest(CALIBRATION)))


def render(out):
    from .standalone_phone_transfer import phone_edges

    timing = load(TRANSFER)["timing"]
    lex = load(out/"lexicon.json")
    screens = {r["uid"]:r for r in load(out/"screen.json")}
    threshold = load(out/"protocol.json")["threshold"]
    folder = out/"edits"
    folder.mkdir(exist_ok=True)
    rows, receipts = [], []
    for row in load(out/"prepared.json"):
        uid = row["uid"]
        score = screens[uid]
        original = pcm(row["source"])
        lo,hi = row["bounds"]
        edges = phone_edges(lex[row["word"]],timing)
        target = np.rint(lo+edges*(hi-lo)).astype(int)
        flagged = score["baseline"]["flag"]
        donor_passes = score["donors"][score["best"]]["edit_margin"]<=threshold
        slot = score["baseline"]["slot"]
        candidates = {"first-word":(0,None),"ranked-word":(score["best"],None),
                      "gated-word":(score["best"],None) if flagged else None,
                      "donor-checked-word":(score["best"],None) if flagged and donor_passes else None,
                      "routed-phone":(score["best"],slot) if flagged else None}
        files = {"baseline":row["source"]}
        cache = {}
        for arm,key in candidates.items():
            if key is None:
                files[arm] = row["source"]
                continue
            if key not in cache:
                index,which_phone = key
                donor = row["donors"][index]
                d0,d1 = donor["bounds"]
                source = pcm(donor["path"])
                if which_phone is None:
                    start,stop,a,b = lo,hi,d0,d1
                else:
                    donor_edges = np.rint(d0+edges*(d1-d0)).astype(int)
                    start,stop = target[which_phone:which_phone+2].tolist()
                    a,b = donor_edges[which_phone:which_phone+2].tolist()
                fitted = time_scale(source[a:b].astype(np.float64),stop-start)
                wave = replace(original,start,stop,fitted)
                if not np.array_equal(wave[:start],original[:start]) or not np.array_equal(wave[stop:],original[stop:]):
                    raise ValueError(f"Samples changed outside the selected edit in {uid}/{arm}")
                path = folder/f"{uid}-{index}-{which_phone}.wav"
                write(path,RATE,wave)
                cache[key] = str(path),[start,stop]
            files[arm],bounds = cache[key]
            receipts.append(dict(uid=uid,arm=arm,anchor=key,bounds=bounds,sha256=digest(files[arm])))
        rows.append(dict(row,group=row["cohort"],files=files))
    save(out/"audio.json",rows)
    save(out/"receipts.json",receipts)


def grade(out,judge):
    from media_library.unified_say_diagnostic_asr import recognize_ctc
    from media_library.unified_speech_fresh_benchmark import whisper_grades

    rows = load(out/"verified-audio.json")
    if judge=="whisper":
        path = out/"whisper.json"
        try:
            whisper_grades(rows,path,"base.en.pt","mps")
        except RuntimeError:
            whisper_grades(rows,path,"base.en.pt","cpu")
    else:
        save(out/"grapheme.json",recognize_ctc(rows,batch_exact_lengths=True))


def verify_edits(out):
    obs = Observer()
    lex = load(out/"lexicon.json")
    limit = load(out/"protocol.json")["threshold"]
    routing = {r["uid"]:r for r in load(out/"screen.json")}
    rows, decisions = [], []
    for row in load(out/"audio.json"):
        uid = row["uid"]
        files = row["files"].copy()
        old = files["baseline"]
        baseline = routing[uid]["baseline"]["edit_margin"]
        tokens = tokenise(row["text"])
        pos = row["word_position"]
        target = lex[row["word"]]
        prefix = [p for w in tokens[:pos] for p in lex[w]]
        suffix = [p for w in tokens[pos+1:] for p in lex[w]]
        donor = row["donors"][routing[uid]["best"]]
        files["donor-only"] = donor["path"]
        for source,label in zip(("donor-checked-word","routed-phone"),VERIFIED,strict=True):
            proposal = files[source]
            if proposal==old:
                files[label] = old
                decisions.append(dict(uid=uid,arm=label,accepted=False,margin_before=baseline,margin_after=None))
                continue
            wave = pcm(proposal)
            assessment = readout(obs,obs.emissions(wave),target,target,len(wave),(prefix,),row["bounds"][0],suffix)
            new = assessment["edit_margin"]
            accepted = new<=limit and new<baseline
            files[label] = proposal if accepted else old
            decisions.append(dict(uid=uid,arm=label,accepted=accepted,margin_before=baseline,margin_after=new))
        rows.append(dict(row,files=files,ranked_donor=donor))
    save(out/"verified-audio.json",rows)
    save(out/"acceptance.json",decisions)


def summarize(out):
    rows = load(out/"verified-audio.json")
    arms = ARMS+VERIFIED
    expected = {(r["uid"],arm) for r in rows for arm in (*arms,"donor-only")}
    judges = {}
    for name in ("whisper","grapheme"):
        scored = load(out/f"{name}.json")
        records = {(r["uid"],r["arm"]):r for r in scored}
        if len(scored)!=len(expected) or records.keys()!=expected:
            raise ValueError(f"Incomplete {name} grades")
        judges[name] = records
    local = {r["uid"]:r for r in load(out/"screen.json")}

    def words(row,arm):
        return [at_position(tokenise(row["text"]),records[row["uid"],arm]["transcript"],row["word_position"])
                for records in judges.values()]

    def hit(row,arm):
        return all(w==row["word"] for w in words(row,arm))

    def donor_correct(row):
        donor = row["ranked_donor"]
        return all(at_position(tokenise(donor["text"]),r[row["uid"],"donor-only"]["transcript"],donor["slot"])
                   ==row["word"] for r in judges.values())

    report = {}
    successful = []
    for cohort in ("familiar_error","sparse_error","correct_control"):
        subset = [r for r in rows if r["cohort"]==cohort]
        wrong = [r for r in subset if all(w!=r["word"] for w in words(r,"baseline"))]
        same_wrong = [r for r in wrong if words(r,"baseline")[0] is not None and len(set(words(r,"baseline")))==1]
        correct = [r for r in subset if hit(r,"baseline")]
        variants = {}
        for arm in arms:
            gains = [r for r in wrong if hit(r,arm)]
            losses = [r for r in correct if not hit(r,arm)]
            variants[arm] = dict(joint_words=sum(hit(r,arm) for r in subset),recovered=len(gains),
                recovered_same_wrong=sum(hit(r,arm) for r in same_wrong),lost_correct=len(losses),
                gained_cases=[r["uid"] for r in gains],lost_cases=[r["uid"] for r in losses],
                changed=sum(r["files"][arm]!=r["files"]["baseline"] for r in subset),
                both_exact_sentences=sum(all(records[r["uid"],arm]["errors"]==0 for records in judges.values()) for r in subset),
                word_errors={name:sum(records[r["uid"],arm]["errors"] for r in subset) for name,records in judges.items()})
            if arm in ("accepted-phone","accepted-word","routed-phone","gated-word","ranked-word") and cohort!="correct_control":
                successful.extend((r,arm) for r in gains)
        report[cohort] = dict(total=len(subset),twice_wrong=len(wrong),same_wrong=len(same_wrong),
            twice_correct=len(correct),flagged=sum(local[r["uid"]]["baseline"]["flag"] for r in subset),
            donor_recognized=sum(donor_correct(r) for r in subset),
            word_total=sum(len(tokenise(r["text"])) for r in subset),variants=variants)
        print(cohort,report[cohort],flush=True)
    save(out/"scores.json",report)
    possible = [pair for arm in ("accepted-phone","accepted-word","routed-phone","gated-word","ranked-word")
                for pair in successful if pair[1]==arm]
    row,best = possible[0] if possible else (rows[0],None)
    pause = np.zeros(round(.5*RATE),dtype=np.int16)
    order = ("baseline","first-word","ranked-word","routed-phone","accepted-word","accepted-phone")
    write(out/"listen-spontaneous-repair.wav",RATE,np.concatenate([
        v for arm in order for v in (pcm(row["files"][arm]),pause)
    ]))
    save(out/"listening.json",dict(uid=row["uid"],text=row["text"],word=row["word"],
        original_transcripts={name:stats[row["uid"],"baseline"]["transcript"] for name,stats in judges.items()},
        selected_for_gain=best,order=order))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=("plan","prepare","screen","render","verify-edits","whisper","grapheme","summarize"))
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    if args.stage in ("whisper","grapheme"):
        grade(args.out,args.stage)
    else:
        globals()[args.stage.replace("-","_")](args.out)
