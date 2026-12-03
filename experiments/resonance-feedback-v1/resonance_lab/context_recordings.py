"""Record matched phone-context donors and extract their native word spans."""
import argparse
from pathlib import Path

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_word_repair as repair
from media_library.unified_speech_strategy import load, save

VOICE_BANK = Path("artifacts/unified-model/word-clarity-1/voices.json")


def run(plan_file, out):
    plan = load(plan_file)
    held = set(plan["held"])
    examples = {}
    for pair in plan["pairs"]:
        for arm in ("target", "control"):
            word = pair[arm]
            text = f"We can say {word} again today."
            tokens = repair.tokenise(text)
            if tokens[3]!=word or held.intersection(tokens) or word in examples:
                raise ValueError(f"Ineligible carrier {text}")
            examples[word] = text,3
    speakers = load(VOICE_BANK)
    bank = connected.capture(out, examples=examples, speakers=speakers)
    connected.extract(bank)
    observed = connected.samples(bank)
    expected = {(voice,word) for voice in speakers for word in examples}
    if set(observed) != expected:
        raise ValueError("Mismatch between recorded and planned voice/word cells")
    save(out/"capture-summary.json", dict(voices=speakers,matched_pairs=len(plan["pairs"]),
         recorded_cells=len(observed),scaffold="We can say WORD again today.",
         word_boundaries="wav2vec2 grapheme forced alignment followed by energy snapping",
         qualification="Forced alignment locates the word in the carrier. It does not independently verify the phones.",
         minimum_samples=min(map(len,observed.values())),maximum_samples=max(map(len,observed.values()))))


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("plan",type=Path)
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    run(args.plan,args.out)
