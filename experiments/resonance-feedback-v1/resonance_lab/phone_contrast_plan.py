"""Freeze minimal pairs and collect native calibration phrases only."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from media_library.unified_speech_word_repair import inventory
from media_library.unified_speech_strategy import capture_reference, load, save

BANK = Path("artifacts/unified-model/word-clarity-1")
PAIRS = (
    (("map", ("m", "æ", "p")), ("mat", ("m", "æ", "t"))),
    (("coat", ("k", "oʊ", "t")), ("goat", ("ɡ", "oʊ", "t"))),
    (("gate", ("ɡ", "eɪ", "t")), ("date", ("d", "eɪ", "t"))),
    (("pack", ("p", "æ", "k")), ("back", ("b", "æ", "k"))),
    (("green", ("ɡ", "ɹ", "iː", "n")), ("greed", ("ɡ", "ɹ", "iː", "d"))),
    (("name", ("n", "eɪ", "m")), ("game", ("ɡ", "eɪ", "m"))),
    (("road", ("ɹ", "oʊ", "d")), ("load", ("l", "oʊ", "d"))),
)
NEW_WORDS = {"mat":["m","'a","t"], "goat":["g","'oU","t"], "date":["d","'eI","t"],
             "back":["b","'a","k"], "greed":["g","r","'i:","d"], "game":["g","'eI","m"],
             "load":["l","'oU","d"]}
PREFIXES = [("w","iː","k","æ","n","s","eɪ"),("w","iː","k","ə","n","s","eɪ")]


def freeze(out):
    out.mkdir(parents=True,exist_ok=False)
    voices = load(BANK/"voices.json")
    _, descriptions = inventory()
    rows = []
    for pair_id, pair in enumerate(PAIRS):
        differences = [i for i,(a,b) in enumerate(zip(pair[0][1],pair[1][1],strict=True)) if a!=b]
        if len(differences)!=1:
            raise ValueError("A contrast must change exactly one phone")
        for voice in voices:
            for side, (word,phones) in enumerate(pair):
                alternate, alternate_phones = pair[1-side]
                rows.append(dict(uid=f"{pair_id:02d}-{voice:03d}-{side}",pair_id=pair_id,voice_index=voice,
                    voice=descriptions[voice]["name"],text=f"We can say {word}.",
                    alternate_text=f"We can say {alternate}.",word=word,alternate=alternate,
                    expected=phones,competitor=alternate_phones,prefix_options=PREFIXES,changed_phone=differences[0]))
    save(out/"prompts.json",rows)
    save(out/"extra-pronunciations.json",NEW_WORDS)


def references(out):
    root=out/"native"
    root.mkdir(exist_ok=True)
    rows=load(out/"prompts.json")
    def capture(row):
        path=root/f"{row['uid']}.wav"
        if not path.is_file():
            capture_reference(row,path)
        return dict(row,files={"native":str(path)})
    with ThreadPoolExecutor(max_workers=5) as pool:
        result=list(pool.map(capture,rows))
    save(out/"native-audio.json",result)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("action",choices=("freeze","references"))
    args=parser.parse_args()
    (freeze if args.action=="freeze" else references)(args.out)
