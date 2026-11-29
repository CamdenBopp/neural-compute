"""Retain completed controller-study successes and audit their supplied contract."""
import argparse
from datetime import datetime,timezone
import hashlib,json,tarfile
from pathlib import Path

from executable.experiment import retain,save
from executable.evaluation_contract import apply
from executable import stress


def publish(root):
    root=Path(root);comparison=json.loads((root/'comparison.json').read_text())
    if not comparison['complete']:raise ValueError('Complete both registered arms first')
    plan=json.loads((root/'plan.json').read_text());output=root/'publication';output.mkdir(exist_ok=False)
    selected=[]
    for arm in plan['arms']:
        for job in plan['jobs']:
            trial=root/arm/job['id'];metrics=json.loads((trial/'metrics.json').read_text())
            if metrics['success']:
                module=trial/f"attempt-{metrics['attempts'][-1]['attempt']}"/'program.wasm'
                selected.append({'arm':arm,'job':job['id'],'trial':str(trial),'module_sha256':hashlib.sha256(module.read_bytes()).hexdigest()})
    registered={'utc':datetime.now(timezone.utc).isoformat(),'selected':selected,'evaluation_contract':{'text_exact':'DONE'},
                'capacity_policy':'Use the common visual-derived 15-second message bound for both media, matching the registered controller study; additional audio sample capacity does not enlarge the helper contract.',
                'scope':'Post-cohort finite stress and library publication, not additional candidates or primary pass-rate replacement. Alphabet singles/pairs and bounded longer messages are the existing stress.audit recipe. Some acceptance messages may repeat; novelty counts are reported separately.',
                'recipe_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    save(output/'plan.json',registered)
    with tarfile.open(output/'source.tar.gz','w:gz') as archive:
        for source in Path('executable').glob('*.py'):archive.add(source,arcname=str(source))
    original_verify=stress.verify
    original_capacity=stress.capacity
    stress.capacity=lambda spec,limits=None:original_capacity(dict(spec,modality='visual'),limits)
    stress.verify=lambda directory,spec,message,execution:apply(directory,original_verify(directory,spec,message,execution),registered['evaluation_contract'])
    rows=[]
    for item in selected:
        trial=Path(item['trial']);contract=trial/'evaluation-contract.json'
        if contract.exists() and json.loads(contract.read_text())!=registered['evaluation_contract']:raise ValueError('Conflicting acceptance metadata')
        if not contract.exists():save(contract,registered['evaluation_contract'])
        entry=retain(trial,'artifacts/executable/library')
        audit=stress.audit(trial,output/(item['arm']+'-'+item['job']),seed=109001)
        manifest=json.loads((trial/'evaluation_manifest.json').read_text());prior=set(manifest['development']+manifest['sealed'])
        valid=[t for t in audit['tests'] if t['within_resource_domain']]
        rows.append(item|{'library_entry':entry,'in_domain_passed':audit['in_domain_passed'],'in_domain_total':audit['in_domain_total'],
                          'novel_messages':sum(t['message'] not in prior for t in valid),'repeated_acceptance_messages':sum(t['message'] in prior for t in valid)})
        save(output/'summary.json',{'complete':len(rows)==len(selected),'entries':rows,'scope':registered['scope'],'evaluation_contract':registered['evaluation_contract']})
    print(json.dumps(rows,indent=2))


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,required=True);publish(parser.parse_args().root)
