from pathlib import Path
import subprocess
import tempfile
import shutil
import wave

out = Path(__file__).resolve().parent
dist = Path.home() / "dectalk-c/dist"
words = (out / "vocabulary.txt").read_text().split()
assert len(words) == len(set(words)) == 250
with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
    short = Path(tmp) / "w.wav"
    for name, rate, vocab in [("train", 150, words), ("test-rate", 180, words[::10])]:
        folder = out / name
        folder.mkdir(exist_ok=True)
        for word in vocab:
            target = folder / (word + ".wav")
            if not target.exists():
                short.unlink(missing_ok=True)
                subprocess.run([dist/"say", "-r", str(rate), "-e", "1", "-fo", short, "-a", word],
                               cwd=dist, check=True, timeout=15, stdout=subprocess.DEVNULL)
                with wave.open(str(short)) as f:
                    assert f.getnchannels()==1 and f.getnframes()>1000 and any(f.readframes(f.getnframes()))
                shutil.copyfile(short,target)
        print(name,len(vocab),flush=True)
