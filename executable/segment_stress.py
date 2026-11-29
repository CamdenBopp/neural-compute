"""Fresh parameter and multi-call checks of an unchanged segment component."""
from datetime import datetime,timezone
import json
from pathlib import Path

import numpy as np
from PIL import Image
from executable.compiler_sdk import compile_program_v2
from executable.component_registry import load_bundle
from executable.runtime import execute
from executable.segment_acquisition import verify

PRIMARY=Path('artifacts/executable/segment-acquisition/20261124T163742205503Z/3101')
ENTRY=Path('artifacts/executable/components/0011492775f20c3589e7d7e2ed86e949c753130480c46dbcc9a0f49b27d806f2')


def main():
    root=Path('artifacts/executable/segment-acquisition')/('stress-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));root.mkdir()
    spec=json.loads((PRIMARY/'spec.json').read_text());bundle=load_bundle(ENTRY)
    rng=np.random.default_rng(4141);tests=[]
    for kind,bit in [('S',0),('S',1),('G',0)]:
        for index in range(8):
            start=int(rng.integers(0,15001));duration=int(rng.integers(0,15001-start))
            message=f'{kind} {bit} {start} {duration}';target=root/f'parameter-{len(tests)}'
            result=execute(PRIMARY/'attempt-0/program.wasm',message,target)
            verdict=verify(target,spec,message,result);(target/'verification.json').write_text(json.dumps(verdict,indent=2)+'\n')
            tests.append({'message':message,'verification':verdict})
    # Trusted generic call-sequence driver; no model acquisition score is assigned to it.
    actions=[('S',1,0,53),('G',0,53,17),('S',0,70,73),('G',0,143,83),('G',0,226,0)]
    calls=[]
    for index,(kind,bit,start,duration) in enumerate(actions):
        expression=f'nc_signal_segment({bit},{start},{duration})' if kind=='S' else f'nc_gap_segment({start},{duration})'
        calls.append(f'telemetry[{index}]=(float)({expression})/16384.0f;')
    driver='\n/* Trusted multi-call contract driver. */\nvoid run(void){float telemetry[5];'+''.join(calls)+'emit_pcm(telemetry,5,8000);}'
    (root/'sequence-driver.c').write_text(driver)
    compilation=compile_program_v2(bundle['source']+driver,'c',root/'sequence-compiled')
    sequence_ok=False;detail=None
    if compilation['ok']:
        target=root/'sequence';execution=execute(root/'sequence-compiled/program.wasm','',target)
        if execution['ok']:
            frames=json.loads((target/'frames.json').read_text());values=np.fromfile(target/'audio.f32',dtype='<f4')
            sequence_ok=len(frames)==len(actions) and len(values)==len(actions)
            if sequence_ok:
                for index,((kind,bit,start,duration),frame) in enumerate(zip(actions,frames)):
                    pixels=np.asarray(Image.open(target/frame['file']).convert('RGBA'))
                    color=spec['contract'][f'kind_{bit if kind=="S" else 2}_rgba']
                    sequence_ok &= frame['timestamp_ms']==start and pixels.shape==(8,8,4) and bool(np.all(pixels==np.array(color,dtype=np.uint8))) and float(values[index])*16384==start+duration
            detail=execution
    record={'component':str(ENTRY),'source_unchanged':True,'parameter_tests':tests,'parameter_passed':sum(test['verification']['passed'] for test in tests),'parameter_total':len(tests),
            'sequence_actions':actions,'sequence_passed':bool(sequence_ok),'sequence_execution':detail,
            'scope':'Fresh function-parameter and multi-call probes. The sequence driver is trusted test software, not a model-generated whole encoder.'}
    (root/'summary.json').write_text(json.dumps(record,indent=2)+'\n')
    print(json.dumps({'stress':str(root),'parameter_passed':record['parameter_passed'],'parameter_total':len(tests),'sequence_passed':bool(sequence_ok)}))
    if record['parameter_passed']!=len(tests) or not sequence_ok:raise RuntimeError('Primary component failed stress; do not proceed to the registered follow-up')


if __name__=='__main__':main()
