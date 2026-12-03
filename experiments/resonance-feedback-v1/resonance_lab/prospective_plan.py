"""Freeze new sentence prompts and prepare reference timings for scoring controls."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from media_library import unified_speech_say_timing as timing
from media_library import unified_speech_word_repair as repair
from media_library.unified_speech_strategy import audio,capture_reference,load,save

BANK=Path("artifacts/unified-model/word-clarity-1")
PROMPTS = (
    "Did she put the green coat near the shop?",
    "Can he read the name from the red book?",
    "We will pack the map and walk to the road.",
    "Will you put the pink shirt near the tree?",
    "Can you see the dog near the wall?",
    "Put the rose near the blue cup.",
    "Did he see the smoke from the farm?",
    "They will move the stone near the lake.",
    "Can she see the fish near the gate?",
    "Put the red flag near the chair.",
    "Did you hear the train from the yard?",
    "Get the tape from the shop near the road.",
    "They will walk near the green tree and see the dog.",
    "Can you read the name near the flag?",
    "Get the map and put the stone near the coat.",
    "We will pack the tape, then walk near the train.",
)
EXTRA = {"and":["'a","n","d"],"dog":["d","'0","g"],"rose":["r","'oU","z"],
         "smoke":["s","m","'oU","k"],"stone":["s","t","'oU","n"],"fish":["f","'I","S"],
         "flag":["f","l","'a","g"],"train":["t","r","'eI","n"],"tape":["t","'eI","p"]}


def freeze(out):
    out.mkdir(parents=True,exist_ok=False)
    _,inventory=repair.inventory()
    voices=load(BANK/"voices.json")
    previous=load(BANK/"fresh-50/prompts.json")
    known={tuple(repair.tokenise(row["text"])) for row in previous}
    words=[tuple(repair.tokenise(text)) for text in PROMPTS]
    if len(set(words))!=len(words) or set(words)&known:
        raise ValueError("Prompts overlap the prior evaluation")
    rows=[]
    for i,text in enumerate(PROMPTS):
        voice=voices[i%len(voices)]
        rows.append(dict(uid=f"prospective-{i+1:02d}",text=text,voice=inventory[voice]["name"],
                         voice_index=voice,group="prospective"))
    save(out/"prompts.json",rows)
    save(out/"extra-pronunciations.json",EXTRA)


def references(out):
    folder=out/"references"
    folder.mkdir(exist_ok=True)
    rows=load(out/"prompts.json")

    def capture(row):
        file=folder/f"{row['uid']}.wav"
        if not file.is_file():
            capture_reference(row,file)
        return file

    with ThreadPoolExecutor(max_workers=4) as pool:
        files=list(pool.map(capture,rows))
    aligner=timing.Aligner()
    result=[]
    for row,file in zip(rows,files,strict=True):
        signal=audio(file)
        bounds=aligner.boundaries(file,repair.tokenise(row["text"]))
        spans=timing.timeline(signal,bounds)
        result.append(dict(row,intervals=spans,samples=len(signal),reference=str(file)))
    save(out/"timed-control.json",result)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("action",choices=("freeze","references"))
    args=parser.parse_args()
    (freeze if args.action=="freeze" else references)(args.out)
