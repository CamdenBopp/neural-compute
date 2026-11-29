from pathlib import Path
import importlib.util
import json
import subprocess
import tempfile
import shutil
import numpy as np

out = Path(__file__).resolve().parent
old = out.parent.parent / "onset-controls-1"
module = importlib.util.spec_from_file_location("onset", old / "measure.py")
onset = importlib.util.module_from_spec(module)
module.loader.exec_module(onset)
dist = Path.home() / "dectalk-c/dist"
word_sets = {"original":["see","she","fee","tea"], "fresh":["sigh","shy","fie","tie"]}
engines = ("Samantha","DECtalk")
def profile(engine, rate, word):
    if word in word_sets["original"] and engine == "Samantha":
        path = old / str(rate) / word / "teacher.aiff"
    elif word in word_sets["original"] and engine == "DECtalk" and rate != 150:
        path = out.parent / str(rate) / (word+".wav")
    else:
        folder = out / engine / str(rate)
        folder.mkdir(parents=True,exist_ok=True)
        if engine == "Samantha":
            path = folder/(word+".aiff")
            cmd = ["/usr/bin/say","-v",engine,"-r",str(rate),"-o",path,word]
        else:
            path = folder/(word+".wav")
            with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
                wav = Path(tmp)/"w.wav"
                subprocess.run([dist/"say","-e","1","-r",str(rate),"-fo",wav,"-a",word],cwd=dist,check=True,timeout=15)
                shutil.copyfile(wav,path)
            cmd = None
        if cmd is not None:
            subprocess.run(cmd,check=True,cwd=dist,timeout=15,capture_output=True)
    raw = subprocess.check_output(["ffmpeg","-v","error","-i",path,"-af","aresample=11025,aresample=16000","-ac","1","-f","f32le","-"])
    return np.asarray(onset.features(np.frombuffer(raw,"<f4").astype(float))["profile"])
rows = []
for name, words in word_sets.items():
    profiles = {(engine,rate,w):profile(engine,rate,w) for engine in engines for rate in (110,150,190) for w in words}
    for method in ("raw","relative"):
        def transform(mat):
            return mat if method == "raw" else mat-mat[-4:].mean(axis=0)
        for query in engines:
            for ref in engines:
                for rate in (110,190):
                    for word in words:
                        x = transform(profiles[query,150,word])
                        losses = {w:float(np.mean((x-transform(profiles[ref,rate,w]))**2)) for w in words}
                        winners = [w for w in words if losses[w]==min(losses.values())]
                        rows.append(dict(group=name,method=method,query=query,reference=ref,rate=rate,word=word,winners=winners,
                                         correct=winners==[word],distances=losses))
(out/"results.json").write_text(json.dumps(rows,indent=2)+"\n")
for name in word_sets:
    for q in engines:
        for ref in engines:
            print(name,q,ref,*[sum(r["correct"] for r in rows if (r["group"],r["query"],r["reference"],r["method"])==(name,q,ref,m)) for m in ("raw","relative")])
