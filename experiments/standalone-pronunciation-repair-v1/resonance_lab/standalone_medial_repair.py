"""Test local pronunciation repair on recognizable standalone sentence substitutions."""
import argparse
from hashlib import sha256
from itertools import product
from pathlib import Path

import numpy as np
from scipy.io.wavfile import write

from media_library.unified_speech_strategy import load, save
from media_library.unified_speech_word_repair import RATE, time_scale, tokenise
from .final_stop_shape import pcm
from .phone_localization import Observer, readout, replace
from .source_filter_targeted import pronunciation_bank
from .standalone_context_generalization import SOURCE, VOICES

ROOT = Path("artifacts/resonance")
PANEL = ROOT/"standalone-context-generalization-1"
PAIRS = (("he","she"),("she","we"),("say","see"))
COLORS = ("red","blue","green","pink")
NOUNS = ("book","coat","chair","map","shirt","cup","key","road","gate","tree","shop","wall")
BASE = ("clean","direct-alternate","planted","sham")
CASES_PER_PAIR = 6
LOCATIONS = ("yard","farm","wall","gate")
CALIBRATION = ROOT/"phone-localization-1"/"scores.json"
TRANSFER = ROOT/"standalone-phone-transfer-1"/"protocol.json"
REPAIRS = ("routed-phone","oracle-phone","whole-word")
CROSS = ("cross-routed","cross-oracle","cross-donor")


def digest(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def plan(out):
    out.mkdir(parents=True,exist_ok=True)
    used = {tuple(tokenise(r["text"])) for r in load(SOURCE/"manifest.json")+load(PANEL/"audio.json")}
    pairs = sorted({w for pair in PAIRS for w in pair} | {"can","you","the","we","see","near",*COLORS,*NOUNS,*LOCATIONS})
    lex = pronunciation_bank(pairs)
    rows = []
    for pair_id,(first,second) in enumerate(PAIRS):
        a,b = lex[first],lex[second]
        slots = [i for i,(x,y) in enumerate(zip(a,b,strict=True)) if x!=y]
        if len(slots)!=1:
            raise ValueError(f"Not a one-phone pair: {first}/{second}")
        position = 2 if pair_id==2 else 1
        frame = "Can you {} the {} {} near the {}?" if pair_id==2 else "Can {} see the {} {} near the {}?"
        options = sorted(product(COLORS,NOUNS,LOCATIONS),key=lambda x:sha256(f"medial-v1/{pair_id}/{x}".encode()).digest())
        chosen = 0
        for color,noun,location in options:
            if noun==location:
                continue
            phrases = [frame.format(word,color,noun,location) for word in (first,second)]
            keys = [tuple(tokenise(text)) for text in phrases]
            if any(k in used for k in keys):
                continue
            used.update(keys)
            for side,voice in product((0,1),(1,2,3)):
                text,alternate_text = phrases[side],phrases[1-side]
                word,alternate = keys[side][position],keys[1-side][position]
                prefix = tuple(p for token in keys[side][:position] for p in lex[token])
                suffix = tuple(p for token in keys[side][position+1:] for p in lex[token])
                rows.append(dict(uid=f"medial-{pair_id}-{chosen}-{side}-{voice}",pair=pair_id,side=side,
                    word=word,alternate=alternate,text=text,alternate_text=alternate_text,word_position=position,
                    expected=lex[word],competitor=lex[alternate],expected_slot=slots[0],prefix=prefix,suffix=suffix,
                    voice_index=voice,voice=VOICES[voice],group="standalone-medial"))
            chosen+=1
            if chosen==CASES_PER_PAIR:
                break
        if chosen!=CASES_PER_PAIR:
            raise ValueError(f"Too few unseen sentence pairs for {first}/{second}")
    save(out/"plan.json",rows)


def base_wave(module,base,row):
    from .standalone_coda_repair import acoustic

    pred,times = acoustic(module,base,row)
    voice = row["voice_index"]
    adjusted = base.bank.correct(pred,row["text"],voice)
    durations = (times*RATE/module.hop).round().int().tolist()
    magnitude = module.expand(adjusted,durations)
    wave = module.norm(module.waveform(magnitude,(magnitude.shape[-1]-1)*module.hop/RATE))
    wave = module.apply_gain(wave,base.gain[str(voice)]["alpha"])
    wave = np.rint(np.clip(wave,-1,1)*32767).astype(np.int16)
    cuts = [0,*[round((x-.5)*module.hop) for x in np.cumsum(durations)[:-1]],len(wave)]
    return wave,cuts


def render(out):
    from .standalone_coda_repair import archived_model

    _,module,base = archived_model(PANEL)
    folder = out/"base"
    folder.mkdir(exist_ok=True)
    rendered = []
    input_rows = load(out/"plan.json")
    by_text = {(row["text"],row["voice_index"]):base_wave(module,base,row) for row in input_rows}
    for row in input_rows:
        uid,voice = row["uid"],row["voice_index"]
        original,cuts = by_text[row["text"],voice]
        alternate,alt_cuts = by_text[row["alternate_text"],voice]
        pos = row["word_position"]
        start,stop = cuts[pos:pos+2]
        lo,hi = alt_cuts[pos:pos+2]
        target = original[start:stop].astype(np.float64)
        fitted = time_scale(alternate[lo:hi].astype(np.float64),stop-start)
        # Control for the edit and duration adjustment with the same word.
        sham = time_scale(time_scale(target,hi-lo),stop-start)
        files = {}
        for arm,wave in (("clean",original),("direct-alternate",alternate),
                        ("planted",replace(original,start,stop,fitted)),("sham",replace(original,start,stop,sham))):
            path = folder/f"{uid}-{arm}.wav"
            write(path,RATE,wave)
            if arm in ("planted","sham") and (not np.array_equal(wave[:start],original[:start])
                                            or not np.array_equal(wave[stop:],original[stop:])):
                raise ValueError(f"Changed unrelated audio for {uid}/{arm}")
            files[arm] = str(path)
        rendered.append(dict(row,files=files,bounds=[start,stop],alternate_bounds=[lo,hi]))
    save(out/"audio.json",rendered)
    save(out/"audio-hashes.json",{f"{r['uid']}/{a}":digest(p) for r in rendered for a,p in r["files"].items()})


def locate(out):
    observer = Observer()
    rows = load(out/"audio.json")
    hashes = load(out/"audio-hashes.json")
    threshold = load(CALIBRATION)["connected"]["threshold"]
    records = []
    for i,row in enumerate(rows,1):
        prefix = row["prefix"]
        prefixes = (prefix,["ə" if token=="æ" and j==1 else token for j,token in enumerate(prefix)])
        for arm in ("clean","planted","sham"):
            path = row["files"][arm]
            if digest(path)!=hashes[f"{row['uid']}/{arm}"]:
                raise ValueError(f"Unexpected change to {row['uid']}/{arm}")
            signal = pcm(path)
            start,stop = row["bounds"]
            result = readout(observer,observer.emissions(signal),row["expected"],row["competitor"],len(signal),
                            prefixes,start,row["suffix"])
            inside = 0<=result["center_sample"]<stop-start
            records.append(dict(uid=row["uid"],arm=arm,**result,window_contains_center=inside,
                               flag=result["edit_margin"]>threshold and inside))
        if i%18==0:
            print(i,"/",len(rows),"medial cases screened",flush=True)
    save(out/"localization.json",records)
    save(out/"localization-protocol.json",dict(calibration=str(CALIBRATION),threshold=threshold,
         calibration_sha256=digest(CALIBRATION),gate="Frozen margin plus estimated event center inside the target word."))


def repair(out):
    from .standalone_coda_repair import archived_model
    from .standalone_phone_transfer import phone_edges

    _,module,model = archived_model(PANEL)
    timing = load(TRANSFER)["timing"]
    scored = {r["uid"]:r for r in load(out/"localization.json") if r["arm"]=="planted"}
    folder = out/"repair"
    folder.mkdir(exist_ok=True)
    rows,receipts = [],[]
    for row in load(out/"audio.json"):
        uid = row["uid"]
        requested = scored[uid]
        original = pcm(row["files"]["planted"])
        newly_rendered,cuts = base_wave(module,model,row)
        if not np.array_equal(newly_rendered,pcm(row["files"]["clean"])):
            raise ValueError(f"Regenerated donor differs from initial clean render for {uid}")
        low,high = row["bounds"]
        if cuts[row["word_position"]:row["word_position"]+2]!=[low,high]:
            raise ValueError(f"Changed phoneme host word boundaries for {uid}")
        edges = np.rint(phone_edges(row["expected"],timing)*(high-low)+low).astype(int)
        files,cache = {},{}
        route_slot = requested["slot"] if requested["flag"] else None
        for arm,slot in (("routed-phone",route_slot),("oracle-phone",row["expected_slot"]),("whole-word",-1)):
            if slot is None:
                path = row["files"]["planted"]
                bounds = None
            else:
                if slot not in cache:
                    at,stop = (low,high) if slot==-1 else edges[slot:slot+2].tolist()
                    wave = replace(original,at,stop,newly_rendered[at:stop])
                    if not np.array_equal(wave[:at],original[:at]) or not np.array_equal(wave[stop:],original[stop:]):
                        raise ValueError(f"Changed waveform outside the repaired interval for {uid}/{arm}")
                    path = folder/f"{uid}-slot-{slot}.wav"
                    write(path,RATE,wave)
                    cache[slot] = str(path),[at,stop]
                path,bounds = cache[slot]
            files[arm] = path
            receipts.append(dict(uid=uid,arm=arm,slot=slot,bounds=bounds,sha256=digest(path)))
        rows.append(dict(row,files=files))
    save(out/"repair.json",rows)
    save(out/"repair-receipts.json",receipts)


def cross_context(out):
    from .standalone_coda_repair import archived_model
    from .standalone_phone_transfer import phone_edges

    _,module,model = archived_model(PANEL)
    timing = load(TRANSFER)["timing"]
    scored = {r["uid"]:r for r in load(out/"localization.json") if r["arm"]=="planted"}
    folder = out/"cross"
    folder.mkdir(exist_ok=True)
    rows,receipts = [],[]
    for row in load(out/"audio.json"):
        uid = row["uid"]
        tokens = tokenise(row["text"])
        frame = "Will we {} the {} {} near the {}?" if row["pair"]==2 else "Did {} see that {} {} near the {}?"
        donor_text = frame.format(row["word"],tokens[4],tokens[5],tokens[-1])
        donor,donor_bounds = base_wave(module,model,dict(row,text=donor_text))
        i = row["word_position"]
        d0,d1 = donor_bounds[i:i+2]
        source = pcm(row["files"]["planted"])
        low,high = row["bounds"]
        grid = phone_edges(row["expected"],timing)
        recipient_edges = np.rint(low+grid*(high-low)).astype(int)
        donor_edges = np.rint(d0+grid*(d1-d0)).astype(int)
        route = scored[uid]
        donor_file = folder/f"{uid}-donor.wav"
        write(donor_file,RATE,donor)
        files = {"cross-donor":str(donor_file)}
        slots = (("cross-routed",route["slot"] if route["flag"] else None),("cross-oracle",row["expected_slot"]))
        cache = {}
        for label,slot in slots:
            if slot is None:
                path,bounds = row["files"]["planted"],None
            else:
                if slot not in cache:
                    a,b = recipient_edges[slot:slot+2].tolist()
                    d,e = donor_edges[slot:slot+2].tolist()
                    fit = time_scale(donor[d:e].astype(np.float64),b-a)
                    edited = replace(source,a,b,fit)
                    if not np.array_equal(edited[:a],source[:a]) or not np.array_equal(edited[b:],source[b:]):
                        raise ValueError(f"Cross-context repair changed audio outside the target slot at {uid}")
                    path = folder/f"{uid}-slot-{slot}.wav"
                    write(path,RATE,edited)
                    cache[slot] = str(path),[a,b]
                path,bounds = cache[slot]
            files[label] = path
            receipts.append(dict(uid=uid,arm=label,slot=slot,bounds=bounds,sha256=digest(path)))
        rows.append(dict(row,files=files,donor_text=donor_text,donor_bounds=[d0,d1]))
    save(out/"cross.json",rows)
    save(out/"cross-receipts.json",receipts)


def grade(out,judge,stage="audio"):
    from media_library.unified_say_diagnostic_asr import recognize_ctc
    from media_library.unified_speech_fresh_benchmark import whisper_grades

    suffix = "" if stage=="audio" else f"-{stage}"
    rows = load(out/f"{stage}.json")
    if judge=="whisper":
        path = out/f"whisper{suffix}.json"
        try:
            whisper_grades(rows,path,"base.en.pt","mps")
        except RuntimeError:
            whisper_grades(rows,path,"base.en.pt","cpu")
    else:
        save(out/f"grapheme{suffix}.json",recognize_ctc(rows,batch_exact_lengths=True))


def summarize(out):
    from media_library.unified_say_diagnostic_asr import edits

    rows = load(out/"audio.json")
    proposals = {r["uid"]:r for r in load(out/"repair.json")}
    cross = {r["uid"]:r for r in load(out/"cross.json")} if (out/"cross.json").is_file() else {}
    arms = (*BASE,*REPAIRS,*(CROSS if cross else ()))
    cases = {r["uid"]:r for r in rows}
    judged = {}
    expected = {(r["uid"],arm) for r in rows for arm in arms}
    for name in ("whisper","grapheme"):
        records = load(out/f"{name}.json")+load(out/f"{name}-repair.json")
        if cross:
            records += load(out/f"{name}-cross.json")
        scores = {(r["uid"],r["arm"]):r for r in records}
        if len(records)!=len(expected) or scores.keys()!=expected:
            raise ValueError(f"Incomplete scores for {name}")
        judged[name] = scores
    local = {(r["uid"],r["arm"]):r for r in load(out/"localization.json")}
    word_calls = {}
    for uid,row in cases.items():
        pos = row["word_position"]
        for arm in arms:
            reference = tokenise(cross[uid]["donor_text"] if arm=="cross-donor" else row["text"])
            called = []
            for scores in judged.values():
                hypothesis = tokenise(scores[uid,arm]["transcript"])
                changes = edits(reference,hypothesis)
                if pos in {i for i,_ in changes["deletions"]}:
                    called.append(None)
                else:
                    substitutions = {i:value for i,_,value in changes["substitutions"]}
                    called.append(substitutions.get(pos,reference[pos]))
            word_calls[uid,arm] = called

    def joint(row,arm,word_key="word"):
        return all(w==row[word_key] for w in word_calls[row["uid"],arm])

    eligible = [r for r in rows if joint(r,"clean") and joint(r,"planted","alternate")]
    strict = [r for r in eligible if all(
        tokenise(scores[r["uid"],"clean"]["transcript"])==tokenise(r["text"]) and
        tokenise(scores[r["uid"],"planted"]["transcript"])==tokenise(r["alternate_text"])
        for scores in judged.values())]
    retained = [r for r in rows if joint(r,"planted")]
    results = {}
    for arm in arms:
        results[arm] = dict(joint_intended=sum(joint(r,arm) for r in rows),
            joint_alternate=sum(joint(r,arm,"alternate") for r in rows),
            recoveries=sum(joint(r,arm) for r in eligible),
            strict_recoveries=sum(joint(r,arm) for r in strict),
            losses=sum(not joint(r,arm) for r in retained),
            exact_sentences=sum(all(tokenise(scores[r["uid"],arm]["transcript"])==tokenise(
                                    cross[r["uid"]]["donor_text"] if arm=="cross-donor" else r["text"])
                                    for scores in judged.values()) for r in rows))
    flag = [r for r in eligible if local[r["uid"],"planted"]["flag"]]
    truth = [r for r in flag if local[r["uid"],"planted"]["slot"]==r["expected_slot"]]
    by_pair = {}
    for i,pair in enumerate(PAIRS):
        subset = [r for r in eligible if r["pair"]==i]
        by_pair["/".join(pair)] = dict(verified=len(subset),recoveries={
            arm:sum(joint(r,arm) for r in subset) for arm in arms if arm not in BASE})
    report = dict(cases=len(rows),eligible=len(eligible),strict_eligible=len(strict),planted_retained=len(retained),
        all_flags=sum(local[r["uid"],"planted"]["flag"] for r in rows),
        eligible_flags=len(flag),eligible_correct_slot=len(truth),
        independently_correct_clean_flags=sum(joint(r,"clean") and local[r["uid"],"clean"]["flag"] for r in rows),
        eligible_cases=[r["uid"] for r in eligible],arms=results,by_pair=by_pair)
    save(out/"scores.json",report)
    print(report,flush=True)
    gains = [r for r in eligible if joint(r,"cross-routed" if cross else "routed-phone")]
    demo = (gains or eligible or rows)[0]
    files = demo["files"]|proposals[demo["uid"]]["files"]
    if cross:
        files |= cross[demo["uid"]]["files"]
    order = ("clean","planted","routed-phone",*( ("cross-routed",) if cross else ()),"oracle-phone","whole-word","sham")
    pad = np.zeros(round(.5*RATE),dtype=np.int16)
    write(out/"listen-medial-repair.wav",RATE,np.concatenate([
        v for arm in order for v in (pcm(files[arm]),pad)
    ]))
    save(out/"listening.json",dict(uid=demo["uid"],text=demo["text"],alternate_text=demo["alternate_text"],
                                   order=order,paths={a:files[a] for a in order},selected_for_gain=bool(gains)))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",choices=("plan","render","locate","repair","cross","whisper","grapheme","whisper-repair",
                                         "grapheme-repair","whisper-cross","grapheme-cross","summarize"))
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    if args.stage=="plan":
        plan(args.out)
    elif args.stage=="render":
        render(args.out)
    elif args.stage=="locate":
        locate(args.out)
    elif args.stage=="repair":
        repair(args.out)
    elif args.stage=="cross":
        cross_context(args.out)
    elif args.stage=="summarize":
        summarize(args.out)
    else:
        judge,_,which = args.stage.partition("-")
        grade(args.out,judge,which or "audio")
