"""Break down the archive scale results by vocabulary split and speaker exposure."""
import argparse
from pathlib import Path

from media_library.unified_say_diagnostic_asr import tokens
from media_library.unified_speech_strategy import load, save


def run(folder, archive):
    protocol = load(folder/"protocol.json")
    held, new = set(protocol["held_word_types"]), set(protocol["new_spellings"])
    trained = set(load(archive/"protocol.json")["voices"].values())
    speaker = {r["uid"]:r["voice_index"] for r in load(folder/"audio.json")}
    summary = {}
    for judge, file in (("whisper","whisper.json"),("ctc","ctc-utterances.json")):
        models = {}
        for row in load(folder/file):
            voice_group = "archive_voice" if speaker[row["uid"]] in trained else "other_voice"
            model = models.setdefault(row["arm"],dict(
                speakers={name:dict(words=0,edits=0) for name in ("archive_voice","other_voice")},
                vocabulary={name:dict(words=0,substitutions=0,deletions=0)
                            for name in ("training_word","withheld_word","registered_word")}))
            model["speakers"][voice_group]["words"] += row["words"]
            model["speakers"][voice_group]["edits"] += row["errors"]
            def group(word):
                if word in held:
                    return "withheld_word"
                return "registered_word" if word in new else "training_word"
            for word in tokens(row["text"]):
                model["vocabulary"][group(word)]["words"] += 1
            for kind in ("substitutions","deletions"):
                for edit in row[kind]:
                    model["vocabulary"][group(edit[1])][kind] += 1
        summary[judge] = models
    save(folder/"scale-audit.json",summary)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out",type=Path)
    parser.add_argument("--archive",type=Path,required=True)
    args = parser.parse_args()
    run(args.out,args.archive)
