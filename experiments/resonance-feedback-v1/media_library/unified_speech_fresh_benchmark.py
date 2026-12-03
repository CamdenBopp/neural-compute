"""Prospective 50-sentence comparison of connected, mild, and guarded speech rendering."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from . import unified_speech_say_timing as timing
from . import unified_speech_seam_search as search
from . import unified_speech_word_repair as repair
from .unified_speech_strategy import audio, capture_reference, load, save

ROOT = Path("artifacts/unified-model")
ARCHIVE = ROOT/"word-clarity-1"
OUT = ARCHIVE/"fresh-50"
SEED = 960417
MILD = (5,0.,.65)
ARMS = ("connected", "mild", "automatic")

SHORT = (
    "Did he get them?", "Can she hear him?", "Put the coat near me.",
    "We will choose that.", "They can read that.",
    "Can you see him?", "We can move them.", "She will pack that.",
    "Put them near me.", "Will they stop near me?",
    "Put the key near him.", "Pack the red cup.", "Read the pink book.",
    "You can hear them.", "She can see that.", "He did choose that.",
)
MEDIUM = (
    "Can you keep the coat near the gate?",
    "Did she pack the red book near me?",
    "Put the green cup with the blue coat.",
    "They will read the map near the road.",
    "What can we hear from the shop?",
    "Can you get the cup with the key?",
    "We can walk from the gate to the shop.",
    "Put the red shirt near the blue chair.",
    "Did they choose the blue coat near me?",
    "She can turn to see him near the farm.",
    "You can pack the book with the shirt.",
    "Did we hear the joke near the lake?",
    "We will stop near the map near the gate.",
    "They can put the pink coat with the cup.",
    "He will read the name from the book.",
    "You can hear me from the yard.",
    "We can see the red road from the farm.",
    "Will they move the green chair near him?",
)
LONG = (
    "We can see the red coat near the gate, then walk to the road.",
    "She will pack the book with the map, then turn near the shop.",
    "Did you hear the voice though she put the cup near the wall?",
    "They can keep the green cup though we will move the blue chair.",
    "Can he get the map from the shop then put the book near the gate?",
    "Put the pink shirt with the green coat, then move the chair near the tree.",
    "We can see the yard from the farm though they will stop near the lake.",
    "Did they run to the shop then turn though they can see the road?",
    "She will hear the joke near the gate, then read the name from the book.",
    "Can we get the red shirt from the chair though he will pack the coat?",
    "They can read the map near the wall though he will move the book.",
    "We will hear the song from the shop then walk to the gate with them.",
    "Can you see the green chair near the tree though they will move the coat?",
    "Put the cup near the blue book then move the map to the chair.",
    "Did she say the name near the lake though you can hear the voice from the road?",
    "We can pack the coat from the chair then put the green cup near the book.",
    "Will you choose the blue book though they can keep the pink cup near the gate?",
    "She will get the map from the shop, then put the red key with the coat.",
    "Can he read the name near the farm though they walk from the tree?",
    "They can stop near the gate, then turn to see the green coat near the wall.",
    "We can put the red cup near the chair, then pack the map with the book.",
    "Did he see the pink coat with the blue shirt near the road to the farm?",
    "You will hear them say the name near the gate though she will walk to the shop.",
    "We will turn near the wall then run to the farm with the green map.",
    "Can she get the shirt from the chair then put the coat near the book?",
    "Did you choose the pink cup then pack the red coat near the tree?",
    "We can keep the blue coat with the green shirt, then run to the lake.",
    "They will hear him from the shop, though he can see the gate from the yard.",
    "Did we put the key with the red cup then walk near the road?",
)


def reserve():
    records = set()
    paths = [
        ROOT/"say-voice-bank-1/prompts.json",
        ROOT/"say-head-eval-1/reference.json",
        ROOT/"standalone-teacher-data/teacher-training.json",
        Path("artifacts/source_filter/six-thousand/manifest.json"),
        ARCHIVE/"connected-word-test/audio.json",
    ]
    for folder in ("speech-strategy-confirm-1","speech-strategy-pilot-2"):
        for split in ("train","heldout"):
            paths.append(ROOT/folder/split/"cases.json")
    for path in paths:
        records.update(tuple(repair.tokenise(r["text"])) for r in load(path))
    for text,_ in load(ARCHIVE/"connected-word-bank/manifest.json")["word_carriers"].values():
        records.add(tuple(repair.tokenise(text)))
    vocab, inventory = repair.inventory()
    rng = np.random.default_rng(SEED)
    groups = (("short",SHORT,10,(3,6)),("medium",MEDIUM,15,(7,10)),("long",LONG,25,(11,22)))
    prompts = []
    rejected = []
    for name,texts,amount,limits in groups:
        accepted = []
        for text in texts:
            words = tuple(repair.tokenise(text))
            if words in records or not set(words)<=set(vocab) or not limits[0]<=len(words)<=limits[1]:
                rejected.append(text)
                continue
            accepted.append(text)
            records.add(words)
        if len(accepted)<amount:
            raise ValueError(f"{name} only has {len(accepted)} usable prompts, requires {amount}")
        chosen = rng.choice(accepted,size=amount,replace=False)
        prompts.extend((name,str(text)) for text in chosen)
    rng.shuffle(prompts)
    voices = rng.permutation(load(ARCHIVE/"voices.json"))
    rows = []
    for i,(group,text) in enumerate(prompts):
        index = int(voices[i % len(voices)])
        uid=f"new-{i+1:02d}"
        rows.append(dict(uid=uid,text=text,group=group,voice_index=index,voice=inventory[index]["name"],
                         reference=str(OUT/"references"/f"{uid}.wav")))
    return rows,rejected


def prepare():
    OUT.mkdir(exist_ok=True)
    (OUT/"references").mkdir(exist_ok=True)
    rows,rejected=reserve()
    save(OUT/"prompts.json",rows)
    save(OUT/"protocol.json",dict(seed=SEED,total=50,group_counts={"short":10,"medium":15,"long":25},
        word_count_definition="3–6, 7–10, and 11–22 known words respectively",
        normalized_exact_overlap_rejections=rejected,
        mild=search.parameters(MILD),search=tuple(search.parameters(x) for x in search.GRID),
        separator="The guarded selector sees base.en and Wav2vec2. A held-back Whisper small checkpoint scores word accuracy.",
        success="Exact held-back transcription and word-join severity at or below 1.0.",
        tolerance=load(ARCHIVE/"seam-verifier.json")["scales"]))

    def capture(row):
        path=Path(row["reference"])
        if not path.is_file():
            capture_reference(row,path)
        return row["uid"]

    with ThreadPoolExecutor(max_workers=5) as workers:
        for i,_ in enumerate(workers.map(capture,rows),1):
            if i%10==0:
                print(i,"/ 50 complete native references",flush=True)


def render():
    from scipy.io.wavfile import write
    from .unified_speech_connected_words import samples

    folder = OUT/"candidates"
    folder.mkdir(exist_ok=True)
    bank = samples(ARCHIVE/"connected-word-bank")
    aligner = timing.Aligner()
    scales = load(OUT/"protocol.json")["tolerance"]
    fixed = load(ARCHIVE/"seam-search/summary.json")["fixed"]
    base, mild = search.plan_key(search.BASE), search.plan_key(MILD)
    safe_plans = [search.plan_key(plan) for plan in search.GRID if plan[0]<=10 and plan[1]==0.]
    manifest = []
    for i,row in enumerate(load(OUT/"prompts.json"),1):
        uid = row["uid"]
        cached = folder/f"{uid}.json"
        if cached.is_file():
            manifest.append(load(cached))
            continue
        start = perf_counter()
        reference = Path(row["reference"])
        wave,spans = timing.timing(row["text"],row["voice_index"],bank,reference,aligner)
        waveform = folder/f"{uid}-connected.wav"
        repair.emit(waveform,wave)
        row.update(intervals=spans,files={"say":str(reference),"connected-words":str(waveform)})
        scores,waves,_ = search.render_options(row,bank,scales)
        best = min((k for k in scores if scores[k]["feasible"]),key=lambda k:scores[k]["rank"])
        safe = min((k for k in safe_plans if scores[k]["feasible"]),key=lambda k:scores[k]["rank"])
        routes = dict(connected=base,mild=mild,global_search=best,conservative=safe,calibrated_fixed=fixed)
        paths = {}
        for j,plan in enumerate(dict.fromkeys(routes.values())):
            file = folder/f"{uid}-{j}.wav"
            write(file,repair.RATE,np.rint(waves[plan]*32768).astype("<i2"))
            paths[plan] = str(file)
        row.update(files=paths,plans=routes,scores=scores,seconds=perf_counter()-start)
        save(cached,row)
        manifest.append(row)
        if i%5==0:
            print(i,"/ 50 rendered and compared",flush=True)
    save(OUT/"candidates.json",manifest)


def whisper_grades(rows, destination, checkpoint, device):
    import torch
    import whisper
    from scipy.signal import resample_poly
    from .unified_say_diagnostic_asr import edits,tokens

    pending = {}
    log = destination.with_suffix(".jsonl")
    if log.exists():
        for line in log.read_text().splitlines():
            item = json.loads(line)
            pending[item["uid"]] = item["grades"]
    if set(pending) != {r["uid"] for r in rows}:
        torch.set_num_threads(3)
        engine = whisper.load_model(str(Path.home()/".cache/whisper"/checkpoint),device="cpu")
        if device=="mps":
            engine.alignment_heads = engine.alignment_heads.to_dense()
            engine.to(device)
        for i,row in enumerate(rows,1):
            uid = row["uid"]
            if uid in pending:
                continue
            files = {}
            grades = []
            for arm,file in row["files"].items():
                if file not in files:
                    signal = resample_poly(audio(file).astype(np.float32),640,441)
                    with torch.inference_mode():
                        text = engine.transcribe(signal,language="en",fp16=False,temperature=0,
                             condition_on_previous_text=False,verbose=None)["text"].strip()
                    files[file] = text
                text = files[file]
                grades.append(dict(uid=uid,arm=arm,voice=row["voice"],group=row["group"],
                                   text=row["text"],transcript=text,**edits(tokens(row["text"]),tokens(text))))
            pending[uid] = grades
            with log.open("a") as stream:
                stream.write(json.dumps(dict(uid=uid,grades=grades))+"\n")
            if i%10==0:
                print(checkpoint,i,"/ 50 sentences scored",flush=True)
    save(destination,[g for row in rows for g in pending[row["uid"]]])


def route():
    rows = load(OUT/"candidates.json")
    tables = [{(x["uid"],x["arm"]):x for x in load(OUT/f"{name}.json")}
              for name in ("guard-whisper","guard-wav2vec2")]
    decisions = []
    mixture = []
    for row in rows:
        uid = row["uid"]
        base = row["plans"]["connected"]
        offered = dict.fromkeys(row["plans"][name] for name in
                                ("connected","global_search","conservative","calibrated_fixed"))
        chosen = min((key for key in offered if row["scores"][key]["feasible"] and
                     all(table[uid,key]["errors"]<=table[uid,base]["errors"] for table in tables)),
                     key=lambda key:(not row["scores"][key]["passes"],row["scores"][key]["rank"]))
        paths = {a:row["files"][row["plans"][a]] for a in ("connected","mild")}
        paths.update(automatic=row["files"][chosen],say=row["reference"])
        decision = {arm:row["scores"][row["plans"][arm]] for arm in ("connected","mild")}
        decision["automatic"] = row["scores"][chosen]
        decisions.append(dict(uid=uid,scores=decision,plan=chosen,fallback=chosen==base,
            guard_errors={arm:[table[uid,plan]["errors"] for table in tables] for arm,plan in
                          (("connected",base),("mild",row["plans"]["mild"]),("automatic",chosen))}))
        mixture.append(dict(uid=uid,voice=row["voice"],group=row["group"],text=row["text"],files=paths))
    save(OUT/"decisions.json",decisions)
    save(OUT/"selected-audio.json",mixture)
    print("Selected automatic versions and preserved the connected baseline on",sum(r["fallback"] for r in decisions),"clips",flush=True)


def summarize():
    rows = load(OUT/"selected-audio.json")
    decisions = {r["uid"]:r for r in load(OUT/"decisions.json")}
    held = {(r["uid"],r["arm"]):r for r in load(OUT/"heldback-whisper-small.json")}
    by_group = {}
    qualified = {}
    for label in ("all","short","medium","long"):
        by_group[label] = {}
        cases = [row for row in rows if label=="all" or row["group"]==label]
        for arm in (*ARMS,"say"):
            transcripts = [held[r["uid"],arm] for r in cases]
            joins = [decisions[r["uid"]]["scores"][arm] for r in cases] if arm!="say" else []
            stats = dict(sentences=len(cases),errors=sum(r["errors"] for r in transcripts),
                         words=sum(r["words"] for r in transcripts),exact=sum(r["errors"]==0 for r in transcripts))
            if joins:
                stats.update(joins=sum(r["passes"] for r in joins),
                             both=sum(g["errors"]==0 and j["passes"] for g,j in zip(transcripts,joins)),
                             median_join_score=float(np.median([j["score"] for j in joins])),
                             mean_reference_distance=float(np.mean([j["distance"] for j in joins])))
            by_group[label][arm] = stats
    for row in rows:
        qualified[row["uid"]] = {arm:bool(held[row["uid"],arm]["errors"]==0 and
                                    decisions[row["uid"]]["scores"][arm]["passes"]) for arm in ARMS}
    comparisons = {}
    baseline = [qualified[r["uid"]]["connected"] for r in rows]
    for arm in ("mild","automatic"):
        other = [qualified[r["uid"]][arm] for r in rows]
        comparisons[arm] = {"wins":sum(b and not a for a,b in zip(baseline,other)),
                            "losses":sum(a and not b for a,b in zip(baseline,other))}
    result = dict(groups=by_group, fallback=sum(v["fallback"] for v in decisions.values()),
                  per_clip_pass=qualified, paired_against_connected=comparisons)
    save(OUT/"results.json",result)
    print(by_group["all"],flush=True)
    blind(rows,qualified,decisions,held)


def blind(rows, qualified, decisions, held):
    from scipy.io.wavfile import read,write

    folder = OUT/"listen-blind"
    folder.mkdir(exist_ok=True)
    rng = np.random.default_rng(SEED+1)
    by_uid = {row["uid"]:row for row in rows}
    ids = list(rng.permutation(list(by_uid)))
    rules = [
        ("mild","connected", lambda q, a,b:q[a] and not q[b]),
        ("automatic","connected", lambda q, a,b:q[a] and not q[b]),
        ("mild","automatic", lambda q, a,b:q[a] and q[b]),
        ("mild","connected", lambda q, a,b:q[a] and q[b]),
    ]
    used, answer = set(), []
    for clip,(left,right,rule) in enumerate(rules,1):
        def eligible(uid):
            return uid not in used and by_uid[uid]["files"][left]!=by_uid[uid]["files"][right]
        choice = next((uid for uid in ids if eligible(uid) and rule(qualified[uid],left,right)),None)
        if choice is None:
            choice = next((uid for uid in ids if eligible(uid) and
                           (qualified[uid][left] or qualified[uid][right])),None)
        if choice is None:
            choice = next((uid for uid in ids if eligible(uid)),None)
        if choice is None:
            continue
        row = by_uid[choice]
        arms = list(rng.permutation([left,right]))
        clips = [read(row["files"][arm])[1] for arm in arms]
        target = folder/f"pair-{clip}.wav"
        write(target,repair.RATE,np.concatenate([clips[0],np.zeros(round(.8*repair.RATE),dtype=np.int16),clips[1]]))
        used.add(choice)
        answer.append(dict(pair=clip,uid=choice,voice=row["voice"],words=row["text"],
                      first=arms[0],second=arms[1],success={a:qualified[choice][a] for a in arms},
                      fallback=decisions[choice]["fallback"],
                      heldback_errors={a:held[choice,a]["errors"] for a in arms}))
    save(folder/"answer-key.json",answer)
    (folder/"LISTEN.md").write_text(
        "# Blind speech comparison\n\nEach file plays two versions of the same sentence, with a short pause between them. "
        "For each pair, report **first**, **second**, or **tie**. If neither is clear, say so. "
        "Focus on whether the words flow together and whether you can make them out.\n\n" +
        "\n".join(f"- [Pair {item['pair']}](pair-{item['pair']}.wav)" for item in answer) + "\n")


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage",choices=("prepare","render","guard-whisper","guard-wav2vec2",
                                  "route","heldback","summarize"),nargs="?",default="prepare")
    cli.add_argument("--device",choices=("cpu","mps"),default="mps")
    args=cli.parse_args()
    if args.stage=="guard-whisper":
        whisper_grades(load(OUT/"candidates.json"),OUT/"guard-whisper.json","base.en.pt",args.device)
    elif args.stage=="guard-wav2vec2":
        from .unified_say_diagnostic_asr import recognize_ctc
        save(OUT/"guard-wav2vec2.json",recognize_ctc(load(OUT/"candidates.json")))
    elif args.stage=="heldback":
        whisper_grades(load(OUT/"selected-audio.json"),OUT/"heldback-whisper-small.json","small.pt",args.device)
    else:
        {"prepare":prepare,"render":render,"route":route,"summarize":summarize}[args.stage]()
