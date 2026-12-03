"""Freeze lexical matches for statement and echo-question prosody."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from media_library import unified_speech_say_timing as timing
from media_library.unified_speech_strategy import audio,capture_reference,load,save
from media_library.unified_speech_word_repair import inventory,tokenise

TEXTS=(
    "You can see the pink cup near the gate",
    "She will keep the book near the chair",
    "He can hear that song from the yard",
    "We will put the key near the map",
    "They will walk with you near the tree",
    "You can read the name from the book",
    "She will pack the coat with the shirt",
    "We can see the road from the farm",
    "He will move the cup near me",
    "They can keep the blue coat",
    "She will say the name to you",
    "You will walk from the wall to the lake",
    "We can hear the voice from the shop",
    "He will put the red book near the gate",
    "They will move the pink chair",
    "She can see the tree near the road",
    "You can keep the map with the book",
    "They will stop near the farm",
    "He will get the pink cup from the chair",
    "We will put the red shirt near the wall",
    "You can hear the song near the gate",
    "She will walk with them to the tree",
    "They can choose the blue coat",
    "He can see the name from the yard",
)
VOICES=(5,48)


def run(out):
    out.mkdir(parents=True,exist_ok=False)
    root=out/"references"
    root.mkdir()
    lexicon=load(Path("artifacts/unified-model/context-factorial-data/phonemes.json"))
    _,voices=inventory()
    rows=[]
    for family,text in enumerate(TEXTS):
        if set(tokenise(text))-set(lexicon):
            raise ValueError(f"Unknown source words in {text}")
        for code in VOICES:
            for mode in ("statement","question"):
                rows.append(dict(uid=f"{family:02d}-{code:03d}-{mode}",family=family,voice_index=code,
                                 voice=voices[code]["name"],mode=mode,text=text+("?" if mode=="question" else "."),
                                 split="train" if family<16 else "test",group="prosody"))
    save(out/"prompts.json",rows)

    def capture(row):
        path=root/f"{row['uid']}.wav"
        capture_reference(row,path)
        return path

    with ThreadPoolExecutor(max_workers=4) as pool:
        files=list(pool.map(capture,rows))
    aligner=timing.Aligner()
    references=[]
    for i,(row,path) in enumerate(zip(rows,files,strict=True),1):
        wave=audio(path)
        boundary=aligner.boundaries(path,tokenise(row["text"]))
        spans=timing.timeline(wave,boundary)
        references.append(dict(row,intervals=spans,reference=str(path)))
        if i%24==0:
            print(i,"/ 96 native prompt recordings aligned",flush=True)
    save(out/"references.json",references)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    run(parser.parse_args().out)
