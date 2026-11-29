"""Fresh reserved-codebook evaluation of every final request-diversity policy."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile

from executable.controller_transfer import MODEL, original_style_messages, prompt, sha
from executable.experiment import save


def prepare(root):
    from executable.tasks import evaluation_messages
    root = Path(root)
    pilot = Path('artifacts/executable/request-diversity/pilot-1')
    order = Path('artifacts/executable/request-diversity/order-control-1')
    reserved = json.loads((pilot/'plan.json').read_text())['prospective_specs']
    if reserved != json.loads((order/'plan.json').read_text())['prospective_specs']:
        raise ValueError('Registered reservations differ')
    teacher = Path('artifacts/executable/repair-distillation/pilot-1')
    prototype = json.loads((teacher/'corpus/train.jsonl').read_text().splitlines()[0])['messages'][:2]
    old = json.loads((teacher/'plan.json').read_text())['splits']['train'][0]
    actors = []; seen = set()
    for study, label in [(pilot, 'alternating'), (order, 'aligned')]:
        status = json.loads((study/'training-status.json').read_text())
        if status['state'] != 'complete':
            raise ValueError('Complete registered training first')
        for actor in status['completed']:
            name = (actor['variant'] if actor['variant']=='single' else label)+'-'+str(actor['seed'])
            if name in seen:
                continue
            seen.add(name)
            actors.append({'id':name, 'adapter':actor['adapter'],
                           'adapter_sha256':sha(Path(actor['adapter'])/'adapters.safetensors')})
    jobs = []
    for reserved_spec in reserved:
        dev, sealed = evaluation_messages(reserved_spec, reserved_spec['seed'], 'bounded-lengths')
        for condition, modality in [('original', 'visual'), ('new', 'visual'), ('new', 'audio')]:
            spec = dict(reserved_spec, modality=modality)
            messages = original_style_messages(prototype, old, spec) if condition=='original' else prompt(spec)
            jobs.append({'id':f"{condition}-{modality}-{spec['seed']}", 'spec':spec,
                         'messages':messages, 'development':dev, 'sealed':sealed})
    # Refuse previously executed reserved specifications. Registration files do not count as execution.
    keys = {tuple(s['codebook'][c] for c in 'ABCD') for s in reserved}
    for path in Path('artifacts/executable').rglob('spec.json'):
        spec = json.loads(path.read_text())
        if spec.get('kind')=='invented' and tuple(spec['codebook'][c] for c in 'ABCD') in keys:
            raise ValueError('Reserved codebook already executed: '+str(path))
    root.mkdir(parents=True, exist_ok=False)
    parent = Path('artifacts/executable/controller-transfer/pilot-1')
    template = json.loads((parent/'plan.json').read_text())
    for actor in actors:
        target = root/actor['id']; target.mkdir()
        for modality in template['backends']:
            for suffix in ['original', 'instrumented']:
                shutil.copyfile(parent/f'{modality}-{suffix}.c', target/f'{modality}-{suffix}.c')
        plan = dict(template, jobs=jobs, adapter=actor['adapter'], adapter_sha256=actor['adapter_sha256'],
                    registered_utc=datetime.now(timezone.utc).isoformat(),
                    scope='Reserved prospective fixed-three-bit controller cohort: eight whole codebooks reserved before all new updates, all final policies, three request conditions, one greedy candidate with no repair or checkpoint selection. Supplied visual and native audio rendering; no audio training targets. Eight task definitions, not 24 independent tasks.',
                    split_policy='Exact pre-training reservations shared by both training studies. No reserved codebook has an executed spec.json at registration. All six adapters and the frozen base are included regardless of diagnostic performance.')
        save(target/'plan.json', plan)
    save(root/'plan.json', {'registered_utc':datetime.now(timezone.utc).isoformat(), 'actors':actors,
                           'jobs':jobs, 'reservation_sha256':sha(pilot/'plan.json'),
                           'model_manifest_sha256':sha(MODEL),
                           'policy':'Generate frozen base once for all24 requests, then every final adapter. Reuse identical baseline paths explicitly. No selection, repairs, or training on these outcomes. Conditions are original visual, new visual and new audio; paired within each of eight codebooks.'})
    with tarfile.open(root/'source.tar.gz', 'w:gz') as archive:
        for path in Path('executable').glob('*.py'):
            archive.add(path, arcname=str(path))
    print(json.dumps({'root':str(root), 'actors':len(actors)+1, 'requests_per_actor':len(jobs)}), flush=True)


def run(root):
    root = Path(root); plan = json.loads((root/'plan.json').read_text()); completed = []
    first = root/plan['actors'][0]['id']
    for actor, arm in [(plan['actors'][0], 'base')]+[(a, 'adapted') for a in plan['actors']]:
        target = root/actor['id']; directory = target/arm
        complete = all((directory/job['id']/'metrics.json').is_file() for job in plan['jobs'])
        label = 'base' if arm=='base' else actor['id']
        if not complete:
            if directory.exists():
                raise RuntimeError('Partial evaluation preserved; inspect process/history before recovery: '+str(directory))
            if shutil.disk_usage(root).free < 192*1024**2:
                save(root/'status.json', {'state':'storage_wait', 'next':label, 'completed':completed})
                raise RuntimeError('Insufficient space; no new model evaluation started')
            if arm=='adapted' and target!=first:
                link=target/'base'
                if link.exists():
                    if not link.is_symlink() or link.resolve()!=(first/'base').resolve():
                        raise ValueError('Unexpected existing baseline path')
                else:
                    link.symlink_to((first/'base').resolve(), target_is_directory=True)
                save(target/'baseline-reuse.json', {'source':str(first/'base'), 'scope':'Same exact registered jobs; one frozen-base generation set, not independent samples or fresh timings.'})
            save(root/'status.json', {'state':'running', 'current':label, 'completed':completed})
            with (target/f'{arm}.log').open('xb') as log:
                result = subprocess.run([sys.executable, '-B', '-m', 'executable.controller_transfer', 'evaluate', '--root', str(target), '--arm', arm], stdout=log, stderr=subprocess.STDOUT)
            if result.returncode:
                raise RuntimeError('Prospective infrastructure failed: '+label)
        if arm=='adapted':
            with (target/'comparison.log').open('ab') as log:
                result = subprocess.run([sys.executable, '-B', '-m', 'executable.controller_transfer', 'summarize', '--root', str(target)], stdout=log, stderr=subprocess.STDOUT)
            if result.returncode:
                raise RuntimeError('Prospective comparison failed: '+label)
        completed.append(label)
    save(root/'status.json', {'state':'complete', 'completed':completed})


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['prepare', 'run'])
    parser.add_argument('--root', type=Path, required=True)
    args = parser.parse_args()
    (prepare if args.action=='prepare' else run)(args.root)
