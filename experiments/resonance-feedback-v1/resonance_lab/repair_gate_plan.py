"""Freeze calibration contrasts independent from the earlier phoneme test words."""
import argparse
from pathlib import Path

from media_library.unified_speech_strategy import load, save
from media_library.unified_speech_word_repair import inventory

from .phone_contrast_plan import PREFIXES

ITEMS=(
    (("cap",("k","'a","p")),("cat",("k","'a","t"))),
    (("pin",("p","'I","n")),("tin",("t","'I","n"))),
    (("kit",("k","'I","t")),("kick",("k","'I","k"))),
    (("pick",("p","'I","k")),("tick",("t","'I","k"))),
    (("pan",("p","'a","n")),("ban",("b","'a","n"))),
    (("mock",("m","'0","k")),("knock",("n","'0","k"))),
    (("seat",("s","'i:","t")),("seed",("s","'i:","d"))),
    (("team",("t","'i:","m")),("teen",("t","'i:","n"))),
    (("sip",("s","'I","p")),("ship",("S","'I","p"))),
    (("fan",("f","'a","n")),("van",("v","'a","n"))),
    (("met",("m","'E","t")),("net",("n","'E","t"))),
)
IPA={"'a":"æ","'I":"ɪ","'0":"ɑː","'i:":"iː","'E":"ɛ","S":"ʃ"}
VOICES=(2,5,38,59)


def run(out,held):
    out.mkdir(parents=True,exist_ok=False)
    held_words=set(load(held/"extra-pronunciations.json"))
    held_words|={r["word"] for r in load(held/"prompts.json")}
    words={word:list(phones) for pair in ITEMS for word,phones in pair}
    if set(words)&held_words:
        raise ValueError("Development and evaluation share a contrast word")
    _,inventory_rows=inventory()
    rows=[]
    for index,pair in enumerate(ITEMS):
        a,b=(entry[1] for entry in pair)
        changes=[i for i,(a,b) in enumerate(zip(a,b,strict=True)) if a!=b]
        if len(changes)!=1:
            raise ValueError("Development pair changes more than one phone")
        for voice in VOICES:
            for side,(word,phones) in enumerate(pair):
                alternate,other=pair[1-side]
                rows.append(dict(uid=f"dev-{index:02d}-{voice:03d}-{side}",pair_id=index,voice_index=voice,
                    voice=inventory_rows[voice]["name"],text=f"We can say {word}.",
                    alternate_text=f"We can say {alternate}.",word=word,alternate=alternate,
                    expected=[IPA.get(p,p) for p in phones],competitor=[IPA.get(p,p) for p in other],
                    prefix_options=PREFIXES,changed_phone=changes[0]))
    save(out/"prompts.json",rows)
    save(out/"extra-pronunciations.json",words)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--held",type=Path,required=True)
    args=parser.parse_args()
    run(args.out,args.held)
