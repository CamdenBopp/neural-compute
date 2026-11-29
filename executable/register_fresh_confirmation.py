"""Freeze a new unseen cohort before corrected-adapter behavioral evaluation."""
from datetime import datetime,timezone
import json,tarfile
from pathlib import Path
from executable.tasks import task


def main():
    parent=Path('artifacts/executable/repair-distillation/template-control-1')
    root=Path('artifacts/executable/repair-distillation/fresh-confirmation-1');root.mkdir(exist_ok=False)
    plan=json.loads((parent/'plan.json').read_text());used=set();prior_seeds=set()
    for path in Path('artifacts/executable').rglob('spec.json'):
        spec=json.loads(path.read_text());prior_seeds.add(spec.get('seed'))
        if spec.get('kind')=='invented':used.add(tuple(spec['codebook'].values()))
    for rows in plan['splits'].values():
        for spec in rows:used.add(tuple(spec['codebook'].values()))
    specs=[]
    for seed in range(13000,23000):
        spec=task('invented',seed,'visual');signature=tuple(spec['codebook'].values())
        inside=spec['bit_ms'] in [53,61] and spec['bit_gap_ms'] in [17,23] and spec['symbol_gap_ms'] in [83,97]
        if seed in prior_seeds or signature in used or inside or len({sum(map(int,word))%2 for word in signature})<2:continue
        specs.append(spec);used.add(signature)
        if len(specs)==8:break
    if len(specs)!=8:raise ValueError('Insufficient untouched specifications')
    plan['splits']['test']=specs
    for key in ['reused_base_prefix_checks','weight_identity']:plan.pop(key,None)
    plan.update(registered_utc=datetime.now(timezone.utc).isoformat(),parent_plan=str(parent/'plan.json'),
                changed_factor='Fresh unseen codebooks and timing specifications; both base and corrected adapter evaluated anew.',
                scope='Prospective fresh-specification confirmation with one existing adaptation seed and explicit fixed vocabulary. No unrelated-program training control, no no-library test and no cross-modal transfer claim.',
                adapter_reused_from=str(parent/'adapter'),registration_timing='Registered while corrected adapter training is in progress, before its behavioral evaluation. No further updates after diagnostic or fresh results.')
    (root/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    (root/'corpus').symlink_to((parent/'corpus').resolve(),target_is_directory=True)
    (root/'adapter').symlink_to((parent/'adapter').absolute(),target_is_directory=True)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for path in Path('executable').glob('*.py'):archive.add(path,arcname=str(path))
    print(json.dumps({'root':str(root),'seeds':[spec['seed'] for spec in specs]}))


if __name__=='__main__':main()
