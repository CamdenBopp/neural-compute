"""Prepare DECtalk teacher audio for the unchanged source-filter baseline."""
from pathlib import Path
import shutil
import subprocess
import importlib.util
import json
import hashlib
import numpy as np

out=Path(__file__).resolve().parent
teacher=out.parent
original=teacher.parent/"onset-controls-1"
(out/"executable").mkdir(exist_ok=True)
hashes={}
for name in ("measure.py","executable/run.py","executable/render.c.in"):
    src=original/name
    shutil.copyfile(src,out/name)
    hashes[name]=hashlib.sha256(src.read_bytes()).hexdigest()
module=importlib.util.spec_from_file_location("onsets",out/"measure.py")
features=importlib.util.module_from_spec(module)
module.loader.exec_module(features)
for rate in (150,110,190):
    for word in features.words:
        ref=teacher/"vowel-reference/DECtalk/150" if rate==150 else teacher/str(rate)
        wav=ref/(word+".wav")
        case=out/str(rate)/word
        case.mkdir(exist_ok=True,parents=True)
        audio=case/"teacher.aiff"
        subprocess.run(["ffmpeg","-v","error","-y","-i",wav,"-c:a","pcm_s16be",audio],check=True)
        def samples(path):
            return subprocess.check_output(["ffmpeg","-v","error","-i",path,"-ar","16000","-ac","1","-f","f32le","-"])
        raw=samples(audio)
        assert raw==samples(wav)
        feat=features.features(np.frombuffer(raw,"<f4").astype(float))
        (case/"features.json").write_text(json.dumps(feat)+"\n")
        hashes[str(wav.relative_to(teacher))]=hashlib.sha256(wav.read_bytes()).hexdigest()
(out/"inputs.json").write_text(json.dumps(hashes,indent=2)+"\n")
