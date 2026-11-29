"""Fresh parameter and state probes for a fixed provided audio backend."""
from datetime import datetime,timezone
import hashlib,json
from pathlib import Path
import numpy as np
from executable.audio_pulse_acquisition import DRIVER,validate_helper,verify,parse_probe

ROOT=Path('artifacts/executable/audio-register-repair')
BACKEND=ROOT/'20261124T194636292505Z/backend-function.c'


def expected_prefix(message):
    values=list(map(int,message.split()));count=values[0];cursor=0;samples=0;returns=[]
    for i in range(count):
        bit,start,signal,gap=values[1+4*i:5+4*i]
        if bit not in [0,1] or start!=cursor or min(signal,gap)<=0 or start+signal+gap>15000:return samples,returns
        cursor=start+signal+gap;samples+=8*(signal+gap);returns.append(cursor)
    finish=values[1+4*count]
    if finish!=cursor or not 0<=finish<=15000:return samples,returns
    returns.append(finish);return samples,returns


def prepare():
    rng=np.random.default_rng(26001);messages=[]
    for _ in range(8):
        count=int(rng.integers(1,6));values=[count];cursor=0
        for i in range(count):
            bit=int(rng.integers(0,2));signal=int(rng.choice([37,53,61,73,107,127]));gap=int(rng.choice([11,17,23,83,109]))
            values.extend([bit,cursor,signal,gap]);cursor+=signal+gap
        values.append(cursor);messages.append(' '.join(map(str,values)))
    messages+=['1 1 0 12000 3000 15000','0 0',
               '1 2 0 53 17 70','1 0 0 0 17 17','1 1 0 53 0 53','1 1 1 53 17 71',
               '1 0 0 53 17 71','1 0 0 53 17 70 1','1 1 0 61 23 84 2',
               '1 1 0 14950 100 15050','1 0 -1 53 17 69','1 0 0 53 -1 52']
    plan={'registered_utc':datetime.now(timezone.utc).isoformat(),'source':str(BACKEND),'source_sha256':hashlib.sha256(BACKEND.read_bytes()).hexdigest(),
          'carriers_hz':[[467,1201],[359,1133],[697,1531]],'messages':messages,'seed':26001,
          'scope':'Finite fresh duration/carrier/state probes for native-repaired backend; original acquisition results unchanged. Includes empty finish and 15-second resource boundary. Additional invalid-call checks require exact output/return prefix before rejection. No neural-model success or proof of whole-domain correctness.'}
    path=ROOT/'stress-plan.json'
    if path.exists():raise ValueError('Preserve existing registered stress plan')
    path.write_text(json.dumps(plan,indent=2)+'\n');print(path)


def run():
    from executable.compiler_sdk import compile_program_v2
    from executable.runtime import execute
    plan=json.loads((ROOT/'stress-plan.json').read_text());source=Path(plan['source']).read_text()
    assert hashlib.sha256(source.encode()).hexdigest()==plan['source_sha256'];validate_helper(source)
    root=ROOT/('stress-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));root.mkdir();rows=[]
    for index,pair in enumerate(plan['carriers_hz']):
        target=root/f'carriers-{index}';target.mkdir();prefix=f'#define NC_F0 ({pair[0]})\n#define NC_F1 ({pair[1]})\n'
        compiled=compile_program_v2(prefix+source+DRIVER,'c',target)
        if not compiled['ok']:raise ValueError('Fixed backend failed compilation')
        for number,message in enumerate(plan['messages']):
            output=target/f'case-{number}';execution=execute(target/'program.wasm',message,output,seed=plan['seed'])
            verdict=verify(output,{'contract':{'carriers_hz':pair}},message,execution)
            extra={'required':not parse_probe(message)['valid'],'passed':True}
            if extra['required']:
                samples,returns=expected_prefix(message)
                observed_returns=list(map(int,(output/'text.txt').read_text().split()))
                extra.update(expected_samples=samples,expected_returns=returns,
                             observed_samples=execution.get('counts',{}).get('audio_samples'),observed_returns=observed_returns)
                extra['passed']=extra['observed_samples']==samples and observed_returns==returns
            row={'carriers_hz':pair,'message':message,'execution':execution,'verification':verdict,'rejection_prefix':extra,
                 'passed':bool(verdict['passed'] and extra['passed'])}
            (output/'verification.json').write_text(json.dumps(row,indent=2)+'\n');rows.append(row)
            (root/'summary.json').write_text(json.dumps({'source_sha256':plan['source_sha256'],'passed':sum(r['passed'] for r in rows),'total':len(rows),'expected':len(plan['carriers_hz'])*len(plan['messages']),'scope':plan['scope'],'tests':rows},indent=2)+'\n')
        print(json.dumps({'carriers_hz':pair,'passed':sum(r['passed'] for r in rows if r['carriers_hz']==pair),'total':len(plan['messages'])}),flush=True)
    print(root,flush=True)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','run']);args=p.parse_args()
    prepare() if args.action=='prepare' else run()
