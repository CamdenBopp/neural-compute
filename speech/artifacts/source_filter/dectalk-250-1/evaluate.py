from pathlib import Path
import json
import hashlib
import torch
import whisper
from train import recording, root, words

torch.set_num_threads(1)
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
refs = [root/"train"/(w+".wav") for w in words]
test = [root/"test-rate"/(w+".wav") for w in words[::10]]
assert len({sha(p) for p in refs+test})==275
q = torch.stack([recording(p)[0].flatten() for p in test])
metrics = {}
for name in ("train","generated"):
    bank = torch.stack([recording(root/name/(w+".wav"))[0].flatten() for w in words])
    distance=torch.cdist(q,bank)
    metrics[name]=[dict(word=w, nearest=words[int(d.argmin())]) for w,d in zip(words[::10],distance)]
model=whisper.load_model(str(Path.home()/".cache/whisper/base.en.pt"),device="cpu")
metrics["sentence_asr"]=model.transcribe(str(root/"kay-can-see-me.wav"),language="en",fp16=False,temperature=0,
                                         condition_on_previous_text=False,verbose=None)["text"].strip()
(root/"evaluation.json").write_text(json.dumps(metrics,indent=2)+"\n")
print([(k,sum(row["word"]==row["nearest"] for row in metrics[k])) for k in ("train","generated")],metrics["sentence_asr"])
