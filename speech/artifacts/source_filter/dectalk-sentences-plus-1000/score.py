import json,wave
import torch,whisper
from expand import root,parent
import sys
sys.path.insert(0,str(parent))
from evaluate import errors,tokens
from fit import spec,hop,rate

def main():
    rows=json.loads((parent/'manifest.json').read_text())
    baseline={r['index']:r for r in json.loads((parent/'recognition.json').read_text()) if r['arm']=='sentence-trained'}
    original={r['index']:r for r in json.loads((parent/'metrics.json').read_text()) if r['arm']=='sentence-trained'}
    torch.set_num_threads(2);torch.set_num_interop_threads(1)
    m=whisper.load_model(str(__import__('pathlib').Path.home()/'.cache/whisper/base.en.pt'),device='cpu')
    results=[]
    for i,r in enumerate(rows):
        if r['split']!='test':continue
        path=root/'generated'/f'{i:03}.wav'
        t=m.transcribe(str(path),language='en',fp16=False,temperature=0,condition_on_previous_text=False,verbose=None)['text'].strip()
        with wave.open(str(path)) as f:seconds=f.getnframes()/f.getframerate()
        truth=spec(parent/'teacher'/f'{i:03}.wav').shape[1]*hop/rate
        results.append(dict(index=i,reference=r['text'],transcript=t,words=len(tokens(r['text'])),
                   parent_errors=baseline[i]['errors'],new_errors=errors(tokens(r['text']),tokens(t)),
                   parent_duration_error=original[i]['duration_error_seconds'],new_duration_error=abs(seconds-truth)))
        (root/'scores.json').write_text(json.dumps(results,indent=2))
    assert len(results)==16
    lines=['# Continuing sentence training on 1,000 new recordings','',
           'The previous 96-sentence checkpoint was fine-tuned on 1,000 additional distinct DECtalk recordings. One speaker, one speaking rate, two complete passes through the aligned word instances. Half the new texts have two semicolon-separated parts. The previous evaluation sentences and their semicolon-separated parts were excluded from the added text. Familiar words, phrases and sentence templates recur across splits.',
           '', '| Evaluation | Reference words | Prior word errors | New word errors | Prior WER | New WER | Prior mean duration error | New mean duration error |',
           '|---|---:|---:|---:|---:|---:|---:|---:|']
    for label,group in [('All 16',results),('Eight long sentences',[r for r in results if r['words']>=24])]:
        w=sum(r['words'] for r in group)
        a,b=[sum(r[k+'_errors'] for r in group) for k in ('parent','new')]
        t,u=[sum(r[k+'_duration_error'] for r in group)/len(group) for k in ('parent','new')]
        lines.append(f'| {label} | {w} | {a} | {b} | {100*a/w:.1f}% | {100*b/w:.1f}% | {t:.3f} s | {u:.3f} s |')
    lines+=['','Whisper base.en evaluated intelligibility on CPU without a text prompt. This comparison combines more data and more optimizer updates at one seed. The 16 sentences are an existing benchmark, and the eight longer texts reuse held-out clauses.','',
            '[Expanded model example](generated/104.wav) · [Previous checkpoint example](../dectalk-sentences-1/sentence-trained/104.wav) · [DECtalk reference](../dectalk-sentences-1/teacher/104.wav) · [Per-sentence transcripts](scores.json)']
    (root/'RESULTS.md').write_text('\n'.join(lines)+'\n')
    print('\n'.join(lines[4:8]),flush=True)
if __name__=='__main__':main()
