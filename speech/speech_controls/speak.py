"""Speak supplied text, or ask local Qwen to compose a spoken reply."""
import argparse
import re
import os
import subprocess
import sys
from pathlib import Path

project = Path(__file__).resolve().parents[1]
artifacts = project / "artifacts/source_filter"
vocabulary = (artifacts/"dectalk-250-1/vocabulary.txt").read_text().split()

def check(text):
    unknown = sorted(set(re.findall("[a-z]+", text.lower())) - set(vocabulary))
    if unknown:
        raise ValueError("The voice has no pronunciation for: " + ", ".join(unknown))
    if not re.search("[a-zA-Z]", text) or re.search(r"[^a-zA-Z\s.,;:!?]", text):
        raise ValueError("Use spelled-out words and ordinary sentence punctuation.")
    return text.strip()

def answer(question):
    sys.path.insert(0, str(project))
    import mlx.core as mx
    from huggingface_hub import snapshot_download
    from mlx_lm import load, generate
    base=os.environ.get("NEURAL_COMPUTE_QWEN_PATH") or snapshot_download(
        "mlx-community/Qwen3-4B-Instruct-2507-4bit",revision="50d427756c6b1b2fe0c0a10f67fbda1fc8e82c1b")
    mx.set_memory_limit(6*1024**3)
    mx.set_cache_limit(256*1024**2)
    model,tokenizer=load(base)
    messages = [{"role":"system","content":"Answer the question directly in one short English sentence. "
                 "Every word in your reply must come from this vocabulary. You may use punctuation. "
                 "Use that or this before a noun. The words a, the, her, to and it are unavailable. Return only the reply. Vocabulary: " + " ".join(vocabulary)},
                {"role":"user","content":question}]

    def single_tokens(pieces):
        result=[]
        for piece in pieces:
            ids=tokenizer.encode(piece,add_special_tokens=False)
            if len(ids)==1: result.append(ids[0])
        return sorted(set(result))
    first=single_tokens(form for w in vocabulary for form in (w,w.capitalize()))
    later=single_tokens(form for w in vocabulary for form in (" "+w," "+w.capitalize()))
    end=single_tokens([".","!","?"])
    stop=sorted(tokenizer.eos_token_ids)
    prompt=tokenizer.apply_chat_template(messages,chat_template=(project/"chat_template.jinja").read_text(),tokenize=True,add_generation_prompt=True)
    calls=0
    def restrict(ids,logits):
        nonlocal calls
        if calls==0: allowed=first
        elif int(ids[-1].item()) in end: allowed=stop
        elif calls>=22: allowed=end
        else: allowed=later+end+stop
        calls+=1
        mask=mx.full(logits.shape,-float("inf"),dtype=logits.dtype)
        mask[:,allowed]=logits[:,allowed]
        return mask
    text=generate(model,tokenizer,prompt=prompt,max_tokens=25,logits_processors=[restrict])
    return check(text)


def speak(text, output):
    import numpy as np
    import torch
    sys.path.insert(0,str(artifacts/"dectalk-sentences-1"))
    from fit import SentenceVoice, inputs, rate, hop, F, waveform, save_audio
    model = SentenceVoice()
    model.load_state_dict(torch.load(artifacts/"dectalk-sentences-plus-1000/sentence-voice.pt",weights_only=True)["state"])
    model.eval()
    clauses = [s.strip() for s in re.split(r"[.!?]+", text) if s.strip()]
    audio = []
    with torch.inference_mode():
        for clause in clauses:
            spectrum, duration = model(*inputs(clause))
            spans = [F.interpolate(a[None], max(3,round(float(b)*rate/hop)), mode="linear",align_corners=True)[0]
                     for a,b in zip(spectrum,duration)]
            full = torch.cat(spans,1)
            if audio:
                audio.append(np.zeros(round(.16*rate)))
            audio.append(waveform(full,(full.shape[1]-1)*hop/rate))
    save_audio(output,np.concatenate(audio))

if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    mode=p.add_mutually_exclusive_group(required=True)
    mode.add_argument("--say"); mode.add_argument("--ask"); mode.add_argument("--compose",help=argparse.SUPPRESS)
    p.add_argument("--output",type=Path,default=Path("speech.wav"))
    args=p.parse_args()
    if args.compose is not None:
        print(answer(args.compose))
    else:
        if args.ask is not None:
            result=subprocess.run([os.environ.get("NEURAL_COMPUTE_MLX_PYTHON",sys.executable),"-B",__file__,"--compose",args.ask],
                                  text=True,stdout=subprocess.PIPE,check=True)
            text=check(result.stdout)
        else:
            try: text=check(args.say)
            except ValueError as exc: p.error(str(exc))
        speak(text,args.output)
        print(text)
