import json
from pathlib import Path
from executable.controller_transfer import sha
from executable.topology_verifier import verify as topology_verify
from executable.verifiers import verify as generic_verify
from executable.prompts import extract_final

out=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
plan=read(out/'plan.json')
receipt=[]
for arm,entry in plan['sources'].items():
    trial=Path(entry['trial'])
    assert sha(trial/'metrics.json')==entry['metrics_sha256']
    metrics=read(trial/'metrics.json')
    attempt=trial/f"attempt-{metrics['attempts'][-1]['attempt']}"
    src=(out/f'{arm}.c').read_text()
    assert extract_final(read(attempt/'generation.json')['text'])[1]==src
    verify=topology_verify if arm=='related' else generic_verify
    spec=read(trial/'spec.json')
    assert spec['modality']=='audio'
    messages=read(trial/'evaluation_manifest.json')
    n=0
    for phase in ('development','sealed'):
        for i,msg in enumerate(messages[phase]):
            p=attempt/f'{phase}-{i}'
            assert verify(p,spec,msg,read(p/'result.json'))['passed']
            n+=1
    receipt.append(dict(arm=arm,audio_outputs_rescored=n,source_sha256=sha(out/f'{arm}.c'),prior_attempt=metrics['attempts'][-1]['attempt']))
(out/'source-check.json').write_text(json.dumps(receipt,indent=2)+'\n')
