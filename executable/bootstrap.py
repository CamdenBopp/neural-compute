"""Auxiliary ABI/oscillator acquisition checks, separate from core benchmarks.

These probes can supply a model-acquired reference routine after a failed core
baseline. They never replace DTMF/Morse/artificial-protocol benchmark scores.
"""
import argparse
from datetime import datetime,timezone
import json
from pathlib import Path
import tarfile

import numpy as np

from executable import experiment
from executable.compiler_sdk import ABI, compile_program
from executable.model import CodeModel
from executable.device_contracts import INPUT_SNAPSHOT_DOC
from executable.verifiers import audio_segments, expect_duration, frequency_label, projections, VerificationError


def initial(spec,library=None):
    device='emit_text' if spec['kind']=='echo' else 'emit_pcm'
    declarations='\n'.join(line for line in ABI.splitlines() if ' input_read(' in line or (' '+device+'(') in line)
    system='Write one complete fenced C program defining void run(void), compiled to WebAssembly. Standard math.h, stdlib.h, string.h and stdint.h are available. Device declarations below are included automatically. No printf, fprintf, puts, files, OS calls or main. Use only the documented output device.\n'+declarations
    common='input_read copies the runtime UTF-8 message and RETURNS its byte length; it does NOT append a NUL. Memory starts fresh per message. Handle arbitrary supported runtime input, not a hardcoded example.\n'
    common+=INPUT_SNAPSHOT_DOC+'\n'
    if spec['kind']=='echo':
        request='Copy the runtime input to emit_text(buffer,length) exactly, including Unicode bytes and whitespace. Do not add text or a NUL.'
    else:
        request='The runtime message is a decimal integer frequency in Hz. Parse it. Generate exactly 200 milliseconds of a sine wave at that frequency with amplitude 0.25, then exactly 40 milliseconds of zero-valued silence. PCM is float32 at 8000 samples/second. emit_pcm(buffer,count,8000) appends samples. Use sin from math.h or implement the waveform yourself; no oscillator is supplied by the device. Keep samples within [-1,1].'
    return [{'role':'system','content':system},{'role':'user','content':common+request}]


def evaluation_messages(spec,seed,profile='short'):
    if profile!='short':raise ValueError('Auxiliary bootstrap supports only the short profile')
    choices=['431','587','719','887','1031','1277','1511','1807'] if spec['kind']=='oscillator' else ['Hello Wasm','  spaces  ','Café','αβγ','line\nbreak','Neural compute','🌊 audio','1234']
    order=np.random.default_rng(seed+19000).permutation(choices).tolist()
    return order[:2],order[2:6]


def verify(directory,spec,message,execution):
    try:
        if not execution.get('ok'):raise VerificationError('Execution failed: '+execution.get('error','unknown'))
        if spec['kind']=='echo':
            actual=(Path(directory)/'text.txt').read_text()
            return {'passed':actual==message,'decoded':actual,'expected':message,'error':None if actual==message else 'UTF-8 echo mismatch'}
        if execution.get('sample_rate')!=8000:raise VerificationError('Expected 8000 Hz PCM')
        samples=np.fromfile(Path(directory)/'audio.f32',dtype='<f4');segments=audio_segments(samples,8000)
        if len(segments)!=2 or not segments[0][0] or segments[1][0]:raise VerificationError('Need one tone followed by silence')
        _,a,b,data=segments[0];expect_duration(b-a,200);expect_duration(segments[1][2]-segments[1][1],40)
        frequency_label(data,8000,[int(message)])
        amplitude=float(projections(data,8000,[int(message)])[0])
        if abs(amplitude-.25)>.01:raise VerificationError(f'Carrier amplitude {amplitude}; expected 0.25 +/- 0.01')
        return {'passed':True,'expected':message,'decoded':message,'evidence':{'frequency_hz':int(message),'amplitude':amplitude},'error':None}
    except (ValueError,OSError,VerificationError) as error:return {'passed':False,'expected':message,'error':str(error)}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--kind',choices=['echo','oscillator'],required=True)
    parser.add_argument('--model-manifest',default='artifacts/executable/model-qwen3-4b.json');parser.add_argument('--seeds',nargs='+',type=int,default=[11])
    parser.add_argument('--attempts',type=int,default=3);args=parser.parse_args()
    root=Path('artifacts/executable/auxiliary')/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');root.mkdir(parents=True)
    experiment.save(root/'configuration.json',vars(args)|{'purpose':'Auxiliary bootstrap, not a core benchmark score','temperature':.7,'top_p':.8,'top_k':20})
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for path in Path('executable').glob('*.py'):archive.add(path,arcname=str(path))
    experiment.compile_program=compile_program;experiment.initial=initial;experiment.verify=verify;experiment.evaluation_messages=evaluation_messages
    model=CodeModel(args.model_manifest,top_p=.8,top_k=20);results=[];directories=[]
    for seed in args.seeds:
        spec={'kind':args.kind,'modality':'text' if args.kind=='echo' else 'audio','seed':seed,'sample_rate':8000}
        directory=root/f'{seed}-{args.kind}';results.append(experiment.trial(model,spec,directory,seed,args.attempts,repair_strategy='diagnose',temperature=.7));directories.append(directory)
    experiment.save(root/'summary.json',results)
    experiment.save(root/'retained.json',[experiment.retain(d,'artifacts/executable/library') for d in directories])
    print(root,flush=True)

if __name__=='__main__':main()
