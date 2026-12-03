"""Create a local reproduction workspace with either authorized input audio or local capture."""
import argparse
import os
from pathlib import Path
from shutil import copyfile

from scipy.io.wavfile import read

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_fresh_benchmark as bench
from media_library.unified_speech_strategy import capture_reference, load, save

PACKAGE = Path(__file__).resolve().parent
EVIDENCE = PACKAGE/"evidence"
ARCHIVE_EVIDENCE = EVIDENCE/"word-clarity-1"


def copy_pcm(src,dst):
    rate,wave = read(src)
    if rate!=11025 or wave.ndim!=1 or wave.dtype.str not in ("<i2","=i2"):
        raise ValueError(f"Expected 11025 Hz mono signed 16-bit PCM in {src}")
    copyfile(src,dst)


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("workspace",type=Path)
    source=cli.add_mutually_exclusive_group(required=True)
    source.add_argument("--audio-dir",type=Path,help="Root of user-supplied references/ and carriers/ directories")
    source.add_argument("--capture-say",action="store_true",help="Use locally installed voices only when permitted")
    args=cli.parse_args()
    audio_dir=args.audio_dir.resolve() if args.audio_dir else None
    workspace=args.workspace.resolve()
    workspace.mkdir(parents=True,exist_ok=False)
    os.chdir(workspace)

    head=Path("artifacts/unified-model/say-head-study-3f4j32do")
    head.mkdir(parents=True)
    for name in ("vocabulary.json","voices.json"):
        copyfile(EVIDENCE/"say-head-study-3f4j32do"/name,head/name)
    archive=bench.ARCHIVE
    fresh=bench.OUT
    carriers=archive/"connected-word-bank"/"carriers"
    carriers.mkdir(parents=True)
    (fresh/"references").mkdir(parents=True)
    (archive/"seam-search").mkdir()
    carrier=load(ARCHIVE_EVIDENCE/"connected-word-bank"/"manifest.json")
    save(archive/"voices.json",carrier["voices"])
    save(archive/"connected-word-bank"/"manifest.json",carrier)
    save(archive/"seam-verifier.json",
         {"scales":load(ARCHIVE_EVIDENCE/"seam-verifier.json")["scales"]})
    save(archive/"seam-search"/"summary.json",
         {"fixed":load(ARCHIVE_EVIDENCE/"seam-search"/"summary.json")["fixed"]})
    prompts=load(ARCHIVE_EVIDENCE/"fresh-50/prompts.json")
    for row in prompts:
        target=fresh/"references"/f"{row['uid']}.wav"
        row["reference"]=str(target)
        if audio_dir:
            copy_pcm(audio_dir/"references"/target.name,target)
        else:
            capture_reference(row,target)
    save(fresh/"prompts.json",prompts)
    copyfile(ARCHIVE_EVIDENCE/"fresh-50/protocol.json",fresh/"protocol.json")
    if audio_dir:
        for voice in carrier["voices"]:
            for word in carrier["word_carriers"]:
                name=f"{voice:03d}-{word}.wav"
                copy_pcm(audio_dir/"carriers"/name,carriers/name)
    else:
        connected.capture(archive)
    print(workspace)


if __name__=="__main__":
    main()
