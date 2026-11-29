"""Extract an unchanged model-authored function and test its explicit contract.

The wrapper and oracle are test software, not model-generated acquisitions.
No successful whole-program score is assigned to the failed parent.
"""
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import sys
import ziglang

import numpy as np
from PIL import Image

from executable.compiler_sdk import compile_program_v2,validate
from executable.process import run_bounded
from executable.runtime import execute

PARENT=Path('artifacts/executable/runs/20261124T152911245773Z/401-invented-visual')
FUNCTION='emit_frame_for_bit'


def main():
    source_dir=PARENT/'attempt-2';source_path=(source_dir/'program.c').resolve()
    source=source_path.read_bytes();validate(source.decode())
    root=Path('artifacts/executable/component-probes')/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');root.mkdir(parents=True)
    root=root.resolve()
    ziglib=Path(ziglang.__file__).parent/'lib'
    headers=[ziglib/'include',ziglib/'libc/include/wasm-wasi-musl',ziglib/'libc/include/generic-musl']
    command=['/usr/bin/clang','-target','wasm32-wasi','-nostdinc',
             *[argument for header in headers for argument in ['-isystem',str(header)]],
             '-include',str((source_dir/'device_abi.h').resolve()),
             '-Xclang','-ast-dump=json','-fsyntax-only',str(source_path)]
    environment={'PATH':'/usr/bin:/bin','TMPDIR':str(root),'ZIG_GLOBAL_CACHE_DIR':str(Path('artifacts/executable/compiler-cache').resolve()),'ZIG_LOCAL_CACHE_DIR':str(root/'zig-local')}
    process=run_bounded(command,root,environment,0,timeout=30)
    if process['returncode'] or process['timed_out']:raise RuntimeError('AST extraction failed; inspect '+str(root))
    tree=json.loads((root/'compile-0.stdout').read_text());matches=[]
    def walk(node):
        if isinstance(node,dict):
            if node.get('kind')=='FunctionDecl' and node.get('name')==FUNCTION and any(child.get('kind')=='CompoundStmt' for child in node.get('inner',[])):matches.append(node)
            for child in node.get('inner',[]):walk(child)
    walk(tree)
    if len(matches)!=1:raise ValueError('Expected exactly one function definition')
    span=matches[0]['range'];begin=span['begin']['offset'];end=span['end']['offset']+span['end']['tokLen']
    fragment=source[begin:end]
    if not fragment.startswith(b'void '+FUNCTION.encode()+b'('):raise ValueError('Unexpected source location; refusing extraction')
    (root/'function.c').write_bytes(fragment)
    wrapper='''\n/* Trusted test driver, not a model solution. */
void run(void){
  char arguments[64];int length=input_read(arguments,63);
  arguments[length]=0;
  emit_frame_for_bit(arguments[0]-'0',(int)strtol(arguments+2,0,10));
}
'''
    (root/'test-driver.c').write_text(wrapper)
    compilation=compile_program_v2(fragment.decode()+wrapper,'c',root/'compiled')
    if not compilation['ok']:raise RuntimeError('Component probe compilation failed')
    spec=json.loads((PARENT/'spec.json').read_text());colors=spec['colors_rgba']+[spec['silence_rgba']]
    tests=[]
    for kind in range(3):
        for timestamp in [0,1,73,15000]:
            target=root/f'case-{kind}-{timestamp}';execution=execute(root/'compiled/program.wasm',f'{kind}:{timestamp}',target)
            passed=False;observed=None
            if execution['ok']:
                frames=json.loads((target/'frames.json').read_text())
                if len(frames)==1:
                    frame=frames[0];pixels=np.asarray(Image.open(target/frame['file']).convert('RGBA'))
                    observed={'timestamp_ms':frame['timestamp_ms'],'shape':list(pixels.shape),'first_pixel_rgba':pixels[0,0].tolist()}
                    passed=frame['timestamp_ms']==timestamp and pixels.shape==(8,8,4) and bool(np.all(pixels==np.array(colors[kind],dtype=np.uint8)))
            verdict={'passed':passed,'kind':kind,'timestamp_ms':timestamp,'observed':observed,'expected_rgba':colors[kind]}
            (target/'verification.json').write_text(json.dumps(verdict,indent=2)+'\n');tests.append(verdict)
    digest=hashlib.sha256(fragment).hexdigest()
    record={'function':FUNCTION,'signature':'void emit_frame_for_bit(int kind,int timestamp_ms)',
            'original_model_trial':str(PARENT),'parent_whole_program_passed':False,'source_path':str(source_path),
            'source_sha256':hashlib.sha256(source).hexdigest(),'source_byte_span':[begin,end],'fragment_sha256':digest,
            'function_modified':False,'driver_is_model_generated':False,'ast_command':command,
            'contract':{'kind_0_rgba':colors[0],'kind_1_rgba':colors[1],'kind_2_rgba':colors[2],'frame_size':[8,8],'timestamp':'Forward integer argument unchanged'},
            'tests':tests,'passed':sum(test['passed'] for test in tests),'total':len(tests),
            'scope':'Finite function-level contract probes. Explicit experiment selection and trusted calling wrapper; no autonomous library discovery, whole-program success, or weight-level learning.'}
    (root/'summary.json').write_text(json.dumps(record,indent=2)+'\n')
    if all(test['passed'] for test in tests):
        entry=Path('artifacts/executable/components')/digest;entry.mkdir(parents=True,exist_ok=True)
        if not (entry/'function.c').exists():(entry/'function.c').write_bytes(fragment)
        observation=entry/'observations';observation.mkdir(exist_ok=True)
        (observation/(root.name+'.json')).write_text(json.dumps(record|{'probe':str(root)},indent=2)+'\n')
    print(json.dumps({'probe':str(root),'component_sha256':digest,'passed':record['passed'],'total':record['total']}))


if __name__=='__main__':main()
