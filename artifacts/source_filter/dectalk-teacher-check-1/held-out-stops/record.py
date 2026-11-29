from pathlib import Path
import json
import subprocess
import tempfile
import shutil

out=Path(__file__).resolve().parent
dist=Path.home()/"dectalk-c/dist"
for rate in (110,150,190):
    folder=out/"teacher"/str(rate)
    folder.mkdir(exist_ok=True,parents=True)
    for words in json.loads((out/"config.json").read_text())["sets"]:
        for word in words:
            with tempfile.TemporaryDirectory(dir="/tmp") as tmp:
                f=Path(tmp)/"w.wav"
                subprocess.run([dist/"say","-r",str(rate),"-e","1","-fo",f,"-a",word],cwd=dist,check=True,timeout=15)
                shutil.copyfile(f,folder/(word+".wav"))
