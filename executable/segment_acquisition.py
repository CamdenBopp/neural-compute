"""Acquire model-authored segment subroutines with independent function probes."""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import re
import tarfile

import numpy as np
from PIL import Image

from executable.component_registry import load_bundle
from executable.prompts import extract_final
from executable.source_policy import TOKENS

BASE=Path('artifacts/executable/components/a0e470c543c21de957562e6596ed91f9beb83a1be7823f670ebbfda8dd881b75')
SIGNATURE='int nc_signal_segment(int encoded_bit,int start_ms,int duration_ms); int nc_gap_segment(int start_ms,int duration_ms);'
DRIVER='''\n/* Trusted argument/return telemetry driver; not a model-generated solution. */
int nc_signal_segment(int,int,int); int nc_gap_segment(int,int);
void run(void){
 char args[64];int n=input_read(args,63);args[n]=0;char *p=args+2;
 int bit=(int)strtol(p,&p,10);int start=(int)strtol(p,&p,10);int duration=(int)strtol(p,&p,10);
 int next=args[0]=='S'?nc_signal_segment(bit,start,duration):nc_gap_segment(start,duration);
 float telemetry=(float)next/16384.0f;emit_pcm(&telemetry,1,8000);
}
'''
CASES={'development':['S 0 0 73','G 0 17 83'],
       'sealed':['S 1 123 61','S 0 14947 53','G 0 0 0','G 0 1234 109']}


def initial(spec,library=None):
    return [{'role':'system','content':'Write only C11 function definitions in one fenced c block. Do not define run or main. Standard numerical headers and declarations are included. A verified renderer is already linked: void emit_frame_for_bit(int kind,int timestamp_ms). Kind 0 emits the zero-signal color, kind 1 the one-signal color, kind 2 black. It emits exactly one 8x8 frame at the supplied timestamp and does not advance any clock. Do not redefine it. Do not reference input_read, emit_frame, emit_pcm, emit_text, clock_ms or advance_time; the external test driver handles argument passing and return telemetry.'},
            {'role':'user','content':'Implement both functions: '+SIGNATURE+' The signal function receives encoded_bit 0 or 1 and emits that signal frame at start_ms. The gap function emits black at start_ms. Each function must emit exactly one frame and return start_ms + duration_ms. The caller manages the returned timestamp. Zero duration is valid. Arguments satisfy start_ms >= 0, duration_ms >= 0 and start_ms + duration_ms <= 15000. Use the supplied renderer; no pixel buffer or output-format implementation is needed. No function implementation is supplied.'}]


def evaluation_messages(spec,seed,profile='short'):
    if profile!='short':raise ValueError('Segment probes use their registered cases')
    return CASES['development'],CASES['sealed']


def verify(directory,spec,message,execution):
    try:
        if not execution.get('ok'):raise ValueError(execution.get('error','Execution failed'))
        kind,bit,start,duration=message.split();bit,start,duration=map(int,[bit,start,duration])
        if kind not in ['S','G'] or (kind=='S' and bit not in [0,1]) or min(start,duration)<0 or start+duration>15000:
            raise ValueError('Arguments outside the registered function contract')
        frames=json.loads((Path(directory)/'frames.json').read_text())
        if len(frames)!=1:raise ValueError(f'Expected exactly one emitted frame; got {len(frames)}')
        frame=frames[0]
        if frame['timestamp_ms']!=start:raise ValueError(f'Frame emitted at {frame["timestamp_ms"]}; expected segment start {start}')
        color=spec['contract'][f'kind_{bit if kind=="S" else 2}_rgba']
        pixels=np.asarray(Image.open(Path(directory)/frame['file']).convert('RGBA'))
        if pixels.shape!=(8,8,4) or not np.all(pixels==np.array(color,dtype=np.uint8)):raise ValueError('Frame color or dimensions differ from the function contract')
        telemetry=np.fromfile(Path(directory)/'audio.f32',dtype='<f4')
        if len(telemetry)!=1:raise ValueError('Expected one numeric return-telemetry value')
        returned=float(telemetry[0])*16384
        if returned!=start+duration:raise ValueError(f'Returned next timestamp {returned}; expected {start+duration}')
        return {'passed':True,'decoded':returned,'error':None}
    except (ValueError,OSError,KeyError) as error:return {'passed':False,'error':str(error)}


def acquire(plan_path,dependency,prompt,cases,driver,verifier,signature,contract=None,extra_forbidden=()):
    from executable import experiment
    from executable.compiler_sdk import compile_program_v2
    from executable.model import CodeModel
    plan_path=Path(plan_path);dependency=Path(dependency);plan=json.loads(plan_path.read_text())
    bundle=load_bundle(dependency);base=bundle['root'];root=plan_path.parent/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');root.mkdir()
    experiment.save(root/'configuration.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for path in Path('executable').glob('*.py'):archive.add(path,arcname=str(path))
    def compile_function(source,language,directory):
        if language!='c':raise ValueError('Segment function acquisition requires C')
        identifiers=TOKENS.sub(lambda match:' '*len(match.group()),source)
        for forbidden in ['input_read','emit_frame','emit_pcm','emit_text','clock_ms','advance_time','run','main',*extra_forbidden]:
            if re.search(r'\b'+forbidden+r'\b',identifiers):raise ValueError('Function source may not reference '+forbidden+'; use the supplied renderer and explicit arguments')
        target=Path(directory);(target/'candidate.c').write_text(source);(target/'test-driver.c').write_text(driver);(target/'linked-function.c').write_text(bundle['source'])
        return compile_program_v2(bundle['source']+'\n'+source+driver,'c',directory)
    def selected_cases(spec,seed,profile='short'):
        if profile!='short':raise ValueError('Registered component acquisition uses fixed function probes')
        return cases['development'],cases['sealed']
    experiment.compile_program=compile_function;experiment.initial=prompt;experiment.extract=extract_final
    experiment.evaluation_messages=selected_cases;experiment.verify=verifier
    model=CodeModel(plan['model_manifest'],top_p=.8,top_k=20);results=[];entries=[]
    contract=contract or base['contract']|{'operation':'segment-functions','signal':'Emit encoded bit 0/1 at the provided start timestamp and return start + duration.',
        'gap':'Emit black at the provided start timestamp and return start + duration. Zero duration is valid for a final marker.'}
    for seed in plan['seeds']:
        spec={'kind':contract['operation'],'modality':'visual','seed':seed,'contract':contract}
        directory=root/str(seed)
        result=experiment.trial(model,spec,directory,seed,attempts=plan['attempts'],repair_strategy='diagnose',temperature=.7,
            repair_context='last',feedback_paths='stable',components=[{'entry':str(dependency),'driver':'trusted argument and return telemetry, not model generated'}])
        results.append(result)
        if result['success']:
            selected=directory/f"attempt-{result['attempts'][-1]['attempt']}";source=(selected/'candidate.c').read_bytes();digest=hashlib.sha256(source).hexdigest()
            entry=Path('artifacts/executable/components')/digest;entry.mkdir(exist_ok=True)
            if not (entry/'function.c').exists():(entry/'function.c').write_bytes(source)
            observations=entry/'observations';observations.mkdir(exist_ok=True)
            note={'signature':signature,'contract':contract,'dependencies':[str(dependency.resolve())],'function_modified':False,
                'passed':len(cases['development'])+len(cases['sealed']),'total':len(cases['development'])+len(cases['sealed']),'original_model_trial':str(directory.resolve()),'probe':str(directory.resolve()),
                'scope':'Model-authored functions tested through a trusted argument/return driver. Explicit dependency selection; no whole-encoder success or weight-level learning.'}
            experiment.save(observations/(root.name+'-'+str(seed)+'.json'),note);entries.append({'seed':seed,'entry':str(entry)})
        experiment.save(root/'summary.json',{'results':results,'registered_components':entries,'scope':'Auxiliary function acquisition, not core media benchmark results.'})
    print(root,flush=True)
    return root


def main():
    acquire('artifacts/executable/segment-acquisition/plan.json',BASE,initial,CASES,DRIVER,verify,SIGNATURE)


if __name__=='__main__':main()
