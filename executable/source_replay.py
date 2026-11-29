"""Audit deterministic final-block selection on frozen saved model responses.

This is a counterfactual parser audit, not a rerun of the original repair policy.
No program tokens are added or edited; every candidate and failure is retained.
"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

from executable.compiler_sdk import compile_program_v2
from executable.prompts import extract_final
from executable.runtime import execute
from executable.verifiers import verify


def main():
    parser=argparse.ArgumentParser();parser.add_argument('trials',nargs='+',type=Path);args=parser.parse_args()
    root=Path('artifacts/executable/parser-replays')/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');root.mkdir(parents=True)
    results=[]
    for trial in args.trials:
        spec=json.loads((trial/'spec.json').read_text());evaluation=json.loads((trial/'evaluation_manifest.json').read_text())
        for original in sorted(trial.glob('attempt-*/generation.json')):
            generation=json.loads(original.read_text());target=root/(trial.parent.name+'-'+trial.name)/original.parent.name
            target.mkdir(parents=True)
            record={'original_generation':str(original.resolve()),'original_trial':str(trial.resolve()),
                'spec':spec,'selection_policy':'final_complete_block','compiler_profile':'standard-c-sdk-v2',
                'source_modified':False,'success':False,'tests':[],'original_generated_tokens':generation['generated_tokens']}
            try:
                language,source=extract_final(generation['text'])
                record['source_sha256']=hashlib.sha256(source.encode()).hexdigest()
                compiled=compile_program_v2(source,language,target);record['compilation']=compiled
                if compiled['ok']:
                    for label,group in [('development',evaluation['development']),('sealed',evaluation['sealed'])]:
                        for index,message in enumerate(group):
                            output=target/f'{label}-{index}';execution=execute(target/'program.wasm',message,output,seed=spec['seed'])
                            verdict=verify(output,spec,message,execution);(output/'verification.json').write_text(json.dumps(verdict,indent=2))
                            record['tests'].append({'split':label,'message':message,'verification':verdict})
                    record['success']=all(x['verification']['passed'] for x in record['tests'])
            except Exception as error:record['error']=str(error)
            (target/'replay.json').write_text(json.dumps(record,indent=2)+'\n');results.append(record|{'directory':str(target)})
            print(json.dumps({'candidate':str(original),'success':record['success']}),flush=True)
    (root/'summary.json').write_text(json.dumps(results,indent=2)+'\n');print(root,flush=True)

if __name__=='__main__':main()
