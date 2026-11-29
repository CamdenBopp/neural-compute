"""Use DECtalk as a held-out acoustic reference for frozen Samantha-derived words."""
from pathlib import Path
import hashlib
import importlib.util
import json
import subprocess
import wave
import numpy as np

root = Path(__file__).resolve().parent
original = root.parent / "onset-controls-1"
dist = Path.home() / "dectalk-c/dist"
spec = importlib.util.spec_from_file_location("onset", original / "measure.py")
onset = importlib.util.module_from_spec(spec)
spec.loader.exec_module(onset)
def speak(text, path, rate):
    subprocess.run([dist / "say", "-e", "1", "-r", str(rate), "-fo", path, "-a", text],
                   cwd=dist, check=True, timeout=15)

def profile(path):
    raw = subprocess.check_output(["ffmpeg","-v","error","-i",path,"-af","aresample=11025,aresample=16000",
                                   "-ac","1","-f","f32le","-"])
    return np.array(onset.features(np.frombuffer(raw, "<f4").astype(float))["profile"])

reference = root / "reference.wav"
repeat = root / "repeat.wav"
speak("See. She. Fee. Tea.", repeat, 150)
with wave.open(str(reference)) as first, wave.open(str(repeat)) as second:
    pcm = first.readframes(first.getnframes())
    assert pcm == second.readframes(second.getnframes()) and np.max(np.abs(np.frombuffer(pcm, "<i2").astype(int))) > 0
records = {}
for rate in (110,190):
    for word in onset.words:
        case = root / str(rate)
        case.mkdir(exist_ok=True)
        file = case / (word + ".wav")
        speak(word, file, rate)
        records[rate, word] = profile(file)
rows = []
for arm in ("00","01","10","11","teacher"):
    for word in onset.words:
        path = original / "150" / word / "teacher.aiff" if arm == "teacher" else original / "executable" / word / arm / "audio.wav"
        sample = profile(path)
        for rate in (110,190):
            losses = {w: float(np.sqrt(np.mean((records[rate,w] - sample)**2))) for w in onset.words}
            rows.append(dict(arm=arm,word=word,rate=rate,nearest=min(losses, key=losses.get),errors_db=losses))
(root / "results.json").write_text(json.dumps(dict(pcm_sha256=hashlib.sha256(pcm).hexdigest(),rows=rows),indent=2)+"\n")
for arm in ("00","01","10","11","teacher"):
    group = [r for r in rows if r["arm"] == arm]
    print(arm, sum(r["word"]==r["nearest"] for r in group),round(np.mean([r["errors_db"][r["word"]] for r in group]),2))
internal = []
for rate in (110,190):
    other = 300 - rate
    for word in onset.words:
        losses = {w:float(np.mean((records[rate,word]-records[other,w])**2)) for w in onset.words}
        internal.append(dict(word=word,rate=rate,nearest=min(losses,key=losses.get)))
(root/"within-teacher.json").write_text(json.dumps(internal,indent=2)+"\n")
print("within DECtalk",sum(r["nearest"]==r["word"] for r in internal))
