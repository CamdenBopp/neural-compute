"""Inspect and replay verified complete programs; selection is explicit in v0.1."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re

from executable.runtime import execute
from executable.verifiers import verify
from executable.audit_index import audits_for

ROOT=Path('artifacts/executable/library')


def load(digest):
    if not re.fullmatch('[0-9a-f]{64}',digest):raise ValueError('Use a full executable SHA-256')
    directory=ROOT/digest
    provenance=json.loads((directory/'provenance.json').read_text())
    if hashlib.sha256((directory/'program.wasm').read_bytes()).hexdigest()!=digest:
        raise ValueError('Library executable integrity check failed')
    if not provenance['metrics']['success']:raise ValueError('Library entry is not verified')
    provenance['stress_audits']=audits_for(directory/'program.wasm')
    return directory,provenance


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--components',action='store_true');parser.add_argument('--digest');parser.add_argument('--message');args=parser.parse_args()
    if args.components:
        if args.digest or args.message is not None:parser.error('--components lists function contracts; do not combine it with program replay arguments')
        for source in sorted(Path('artifacts/executable/components').glob('*/function.c')):
            digest=hashlib.sha256(source.read_bytes()).hexdigest()
            if digest!=source.parent.name:raise ValueError('Component integrity check failed')
            observations=[json.loads(path.read_text()) for path in sorted((source.parent/'observations').glob('*.json'))]
            if not observations or not all(record['passed']==record['total'] and not record['function_modified'] for record in observations):raise ValueError('Component lacks passing source-preserving probes')
            print(json.dumps({'sha256':digest,'entry':str(source.parent),'signature':observations[0]['signature'],'contract':observations[0]['contract'],
                              'probe_observations':len(observations),'whole_program_success':False,'selection':'explicit experiment selection; not learned retrieval'}))
        return
    if not args.digest:
        for path in sorted(ROOT.glob('*/provenance.json')):
            directory,entry=load(path.parent.name);spec=entry['spec']
            print(json.dumps({'sha256':directory.name,'kind':spec['kind'],'modality':spec['modality'],'seed':spec['seed'],
                              'source_trial':entry['trial'],'granularity':'complete_program',
                              'source_origin':entry['metrics'].get('source_origin','neural-model'),
                              'provided_components':entry['metrics'].get('components',[]),
                              'evaluation_contract':entry.get('evaluation_contract',{}),
                              'stress_audits':entry['stress_audits']}))
        return
    directory,entry=load(args.digest)
    if args.message is None:print(json.dumps(entry,indent=2));return
    output=Path('artifacts/executable/library-replays')/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    result=execute(directory/'program.wasm',args.message,output)
    if entry['spec']['kind'] in ['echo','oscillator']:
        from executable.bootstrap import verify as auxiliary_verify
        verdict=auxiliary_verify(output,entry['spec'],args.message,result)
    else:verdict=verify(output,entry['spec'],args.message,result)
    from executable.evaluation_contract import apply
    verdict=apply(output,verdict,entry.get('evaluation_contract',{}))
    (output/'verification.json').write_text(json.dumps(verdict,indent=2)+'\n')
    (output/'provenance.json').write_text(json.dumps({'library_sha256':args.digest,'original_trial':entry['trial'],
        'selection':'explicit_user_or_experiment_choice','weight_learning':False,
        'source_origin':entry['metrics'].get('source_origin','neural-model')},indent=2)+'\n')
    print(json.dumps({'output':str(output),'verification':verdict,'prior_stress_audits':entry['stress_audits']},indent=2))

if __name__=='__main__':main()
