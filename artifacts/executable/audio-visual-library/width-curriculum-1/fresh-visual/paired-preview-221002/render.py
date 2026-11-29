"""Render the model's accepted controller through both devices and export a short preview."""
from pathlib import Path
import json
import subprocess
import tempfile
from PIL import Image
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
fresh=out.parent
seed=221002
def read(p):
    return json.loads(p.read_text())
plan=read(fresh.parent/"paired-audio/plan.json")
job=next(j for j in plan["jobs"] if j["spec"]["seed"]==seed)
model=fresh/"fixed-7101"/str(seed)/"attempt-0"
backend=Path(plan["backend"])
source=(model/"candidate.c").read_text()
assert sha(backend)==plan["backend_sha"]
assert sha(model/"candidate.c")==sha(fresh/"fixed-7102"/str(seed)/"attempt-0/candidate.c")
audio=out/"audio"
assert compile_candidate(source,"c",audio,job["spec"],backend.read_text())["ok"]
checks=[]
for i,msg in enumerate(job["dev"]+job["sealed"]):
    d=audio/str(i)
    verdict=verify(d,job["spec"],msg,execute(audio/"program.wasm",msg,d,seed=seed))
    reference=fresh.parent/"paired-device-check"/str(seed)/"audio"/str(i)
    assert verdict["passed"] and sha(d/"audio.f32")==sha(reference/"audio.f32")
    (d/"verification.json").write_text(json.dumps(verdict)+"\n")
    checks.append(dict(message=msg,pcm_sha=sha(d/"audio.f32")))
(out/"checks.json").write_text(json.dumps(checks,indent=2)+"\n")
case=model/"development-0"
frames=read(case/"frames.json")
assert read(case/"verification.json")["passed"]
# Render a 10 ms playback grid; all benchmark scoring uses the native millisecond events.
with tempfile.TemporaryDirectory() as tmp:
    raw=Path(tmp)/"frames.rgb"
    index=0
    with raw.open("wb") as fp:
        for t in range(0,frames[-1]["timestamp_ms"],10):
            while index+1<len(frames) and frames[index+1]["timestamp_ms"]<=t:
                index+=1
            with Image.open(case/frames[index]["file"]) as frame:
                fp.write(frame.convert("RGB").tobytes())
    subprocess.run(["ffmpeg","-nostdin","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24","-video_size","8x8",
                    "-framerate","100","-i",raw,"-i",audio/"0/audio.wav","-vf","scale=160:160:flags=neighbor",
                    "-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-ar","48000","-movflags","+faststart",out/"signal.mp4"],check=True)
print(checks[0]["message"],frames[-1]["timestamp_ms"])
