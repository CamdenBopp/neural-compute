"""Matched word-length/topology diagnostic using unchanged learned actors."""
import argparse
from collections import defaultdict
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile
import numpy as np

from executable.controller_transfer import MODEL, prompt, sha
from executable.experiment import save
from executable.tasks import task
from executable.runtime import Limits

CONDITIONS = ['original-three', 'neutral-three', 'neutral-four', 'neutral-variable']


def variants(base):
    rng = np.random.default_rng(base['seed'] + 910000)
    words = base['codebook']
    four = {label: word + str(int(rng.integers(2))) for label, word in words.items()}
    lengths = rng.permutation([3, 3, 4, 5])
    variable = {label: word + ''.join(str(int(x)) for x in rng.integers(2, size=int(length) - 3))
                for (label, word), length in zip(words.items(), lengths)}
    return {'original-three': dict(base), 'neutral-three': dict(base),
            'neutral-four': dict(base, codebook=four),
            'neutral-variable': dict(base, codebook=variable)}


def messages(spec, condition):
    chat = prompt(spec)
    if condition != 'original-three':
        changes = [('Read each three-bit codeword string', 'Read each codeword string'),
                   ('after bit 3 of each symbol', 'after the final bit of each symbol')]
        for old, new in changes:
            if chat[1]['content'].count(old) != 1:
                raise ValueError('Public request template changed')
            chat[1]['content'] = chat[1]['content'].replace(old, new, 1)
    return chat


def label_capacity(spec):
    width = max(map(len, spec['codebook'].values()))
    duration = width * spec['bit_ms'] + (width - 1) * spec['bit_gap_ms'] + spec['symbol_gap_ms']
    limits = Limits()
    return min(limits.simulated_ms // duration, (limits.frames - 1) // (2 * width),
               limits.audio_samples // (duration * spec['sample_rate'] // 1000),
               limits.output_bytes // (duration * spec['sample_rate'] // 1000 * 4))


def acceptance(base, variants_by_condition):
    bound = min(label_capacity(s) for s in variants_by_condition.values())
    if bound < 17:
        raise ValueError('Common input domain too small')
    rng = np.random.default_rng(base['seed'] + 920000)
    seen = set()
    result = []
    for length in [4, bound, 1, 2, 9, 17]:
        for _ in range(100):
            value = ''.join(rng.choice(list('ABCD'), length))
            if value not in seen:
                break
        else:
            raise ValueError('Distinct acceptance messages unavailable')
        seen.add(value)
        result.append(value)
    return result[:2], result[2:], bound


def prepare(root):
    root = Path(root)
    if root.exists():
        raise ValueError('Registration must be new')
    previous = Path('artifacts/executable/request-diversity/prospective-1')
    if not json.loads((previous / 'aggregate.json').read_text())['complete']:
        raise ValueError('Requires complete preceding study')
    old = json.loads((previous / 'plan.json').read_text())
    chosen = ['single-7101', 'single-7102', 'aligned-7101', 'aligned-7102']
    actors = [{'id': 'base', 'adapter': None, 'adapter_sha256': None}]
    actors += [next(a for a in old['actors'] if a['id'] == name) for name in chosen]
    used = set()
    for path in Path('artifacts/executable').rglob('spec.json'):
        spec = json.loads(path.read_text())
        if spec.get('kind') == 'invented':
            used.add(tuple(spec['codebook'][label] for label in 'ABCD'))
    teacher = json.loads(Path('artifacts/executable/repair-distillation/pilot-1/plan.json').read_text())
    for split in teacher['splits'].values():
        for spec in split:
            used.add(tuple(spec['codebook'][label] for label in 'ABCD'))
    selected = []
    jobs = []
    for seed in range(31000, 41000):
        base = task('invented', seed, 'visual')
        key = tuple(base['codebook'][label] for label in 'ABCD')
        if key in used:
            continue
        versions = variants(base)
        if any(len({sum(map(int, word)) % 2 for word in s['codebook'].values()}) < 2
               for s in versions.values()):
            continue
        if base['bit_ms'] in [53, 61] and base['bit_gap_ms'] in [17, 23] and base['symbol_gap_ms'] in [83, 97]:
            continue
        development, sealed, bound = acceptance(base, versions)
        used.add(key)
        selected.append(seed)
        for condition in CONDITIONS:
            for modality in ['visual', 'audio']:
                spec = dict(versions[condition], modality=modality)
                jobs.append({'id': f'{condition}-{modality}-{seed}', 'condition': condition,
                             'spec': spec, 'messages': messages(spec, condition),
                             'development': development, 'sealed': sealed, 'common_max_labels': bound})
        if len(selected) == 4:
            break
    if len(selected) != 4:
        raise ValueError('Insufficient unexecuted codebooks')
    root.mkdir(parents=True)
    backend = previous / 'single-7101'
    backends = {}
    for modality in ['visual', 'audio']:
        source = backend / f'{modality}-instrumented.c'
        shutil.copyfile(source, root / source.name)
        backends[modality] = {'path': str(root / source.name), 'sha256': sha(source),
                             'origin': 'supplied model-authored visual DAG' if modality == 'visual'
                             else 'supplied native-repaired phase-register audio backend'}
    plan = {'registered_utc': datetime.now(timezone.utc).isoformat(), 'actors': actors,
            'model_manifest': str(MODEL), 'model_manifest_sha256': sha(MODEL),
            'jobs': jobs, 'selected_seeds': selected, 'backends': backends,
            'generation_seed': 99101, 'temperature': 0, 'attempts': 1,
            'source_sha256': {str(p): sha(p) for p in Path('executable').glob('*.py')},
            'hypotheses': [
                'Removing explicit three-bit wording may itself alter original-width performance.',
                'Four-bit and mixed-length words may expose fixed-position controller behavior despite unchanged differential encoding and pulse API.',
                'Order-controlled request diversity may improve or impair structural transfer relative to the same-seed single-formulation adapter.'],
            'controls': 'Five policies: frozen base and the two example-order-matched training pairs. Alternating-order models excluded by design, not by performance selection. Four fresh codebooks; 32 paired requests per policy. One greedy proposal, no repair, retrieval, new training, checkpoint selection or acceptance-informed changes. Same messages and common worst-case resource domain for every paired condition/modality.',
            'decoder': 'Separate temporal-boundary decoder; historical three-bit/Morse verifiers unchanged. Reuses existing carrier/pixel measurements and tolerances, with exact DONE finish contract.',
            'limitations': 'Appending bits changes numerical content and lengths, not just graph shape; mixed words share distinct three-bit prefixes. Training used fixed three-bit targets. Request neutrality is controlled explicitly. Four task configurations and shared training data do not establish a general algorithm-learning rate. Renderers and routing harness remain supplied.',
            'publication': 'Keep all raw results. Do not publish variable-width controllers to the historical library/SFT exporter, whose default decoder assumes three bits. No new weight updates from this study.'}
    save(root / 'plan.json', plan)
    with tarfile.open(root / 'source.tar.gz', 'w:gz') as archive:
        for p in Path('executable').glob('*.py'):
            archive.add(p, arcname=str(p))
    print(json.dumps({'root': str(root), 'seeds': selected, 'policies': len(actors), 'requests_per_policy': len(jobs)}), flush=True)


def check_plan(root):
    plan = json.loads((root / 'plan.json').read_text())
    if sha(plan['model_manifest']) != plan['model_manifest_sha256']:
        raise ValueError('Model manifest changed')
    for path, checksum in plan['source_sha256'].items():
        if sha(path) != checksum:
            raise ValueError('Registered implementation changed: ' + path)
    for backend in plan['backends'].values():
        if sha(backend['path']) != backend['sha256']:
            raise ValueError('Backend changed')
    for actor in plan['actors']:
        if actor['adapter'] and sha(Path(actor['adapter']) / 'adapters.safetensors') != actor['adapter_sha256']:
            raise ValueError('Adapter changed')
    return plan


def compile_candidate(candidate, language, target, spec, backend):
    from executable.component_policy import validate_controller
    from executable.compiler_sdk import compile_program_v2
    from executable.pulse_contract import DECLARATIONS
    if language != 'c':
        raise ValueError('Controller experiment requires C')
    validate_controller(candidate, extra_forbidden=['nc_signal_segment', 'nc_gap_segment',
                        'output_cursor', 'finished', 'NC_F0', 'NC_F1'])
    if re.search(r'\b(?:nc_bit_pulse|nc_finish_sequence)\s*\([^;{}]*\)\s*\{', candidate):
        raise ValueError('Do not redefine supplied functions')
    target = Path(target)
    target.mkdir(parents=True, exist_ok=True)
    config = '' if spec['modality'] == 'visual' else f"#define NC_F0 {spec['frequencies_hz'][0]}\n#define NC_F1 {spec['frequencies_hz'][1]}\n"
    (target / 'candidate.c').write_text(candidate)
    (target / 'linked-function.c').write_text(backend)
    (target / 'backend-config.h').write_text(config)
    (target / 'pulse-contract.h').write_text(DECLARATIONS)
    return compile_program_v2(config + DECLARATIONS + backend + '\n' + candidate, 'c', target)


def evaluate(root, actor_id):
    from executable import experiment
    from executable.model import CodeModel
    from executable.prompts import extract_final
    from executable.topology_verifier import verify
    root = Path(root)
    plan = check_plan(root)
    actor = next(a for a in plan['actors'] if a['id'] == actor_id)
    directory = root / actor_id
    directory.mkdir(exist_ok=True)
    # Only completed prefixes can resume; never discard a partial neural action.
    completed = []
    for job in plan['jobs']:
        target = directory / job['id']
        if (target / 'metrics.json').exists():
            value = json.loads((target / 'metrics.json').read_text())
            if len(value['attempts']) != 1 or value['generation_seed'] != plan['generation_seed']:
                raise ValueError('Completed request differs from registration')
            completed.append(job['id'])
        elif target.exists():
            raise ValueError('Partial action requires explicit inspection: ' + str(target))
    if completed != [job['id'] for job in plan['jobs'][:len(completed)]]:
        raise ValueError('Completed requests are not a prefix')
    model = CodeModel(plan['model_manifest'], actor['adapter'])
    experiment.extract = extract_final
    experiment.verify = verify
    for job in plan['jobs'][len(completed):]:
        if shutil.disk_usage(root).free < 1024**3:
            raise RuntimeError('Storage guard before unstarted request')
        save(root / 'status.json', {'state': 'running', 'actor': actor_id, 'job': job['id'],
                                   'completed_for_actor': len(completed)})
        spec = job['spec']
        backend = Path(plan['backends'][spec['modality']]['path']).read_text()
        experiment.compile_program = lambda candidate, language, target: compile_candidate(candidate, language, target, spec, backend)
        experiment.evaluation_messages = lambda *_: (job['development'], job['sealed'])
        experiment.trial(model, spec, directory / job['id'], spec['seed'], attempts=1,
                         starting_messages=job['messages'], generation_seed=plan['generation_seed'],
                         temperature=0, components=[plan['backends'][spec['modality']] | {'scope': plan['controls']}])
        completed.append(job['id'])
        save(directory / 'progress.json', {'completed': completed, 'total': len(plan['jobs'])})
    save(directory / 'complete.json', {'requests': len(completed)})


def summarize(root):
    root = Path(root)
    plan = check_plan(root)
    rows = []
    paired_checks = []
    model_manifest = json.loads(Path(plan['model_manifest']).read_text())
    for actor in plan['actors']:
        counts = defaultdict(lambda: {'success': 0, 'total': 0, 'generated_tokens': 0})
        for job in plan['jobs']:
            target = root / actor['id'] / job['id']
            metrics = json.loads((target / 'metrics.json').read_text())
            generation = json.loads((target / 'attempt-0/generation.json').read_text())
            manifest = json.loads((target / 'evaluation_manifest.json').read_text())
            if manifest['development'] != job['development'] or manifest['sealed'] != job['sealed']:
                raise ValueError('Evaluation manifest drift')
            if json.loads((target / 'attempt-0/messages.json').read_text()) != job['messages']:
                raise ValueError('Request drift')
            if generation['seed'] != plan['generation_seed'] or generation['temperature'] != 0:
                raise ValueError('Sampler drift')
            if generation['adapter_weights_sha256'] != actor['adapter_sha256']:
                raise ValueError('Actor drift')
            if (generation['model_revision'] != model_manifest['revision'] or
                generation['chat_template_sha256'] != model_manifest['tokenizer_override']['template_sha256'] or
                generation['max_tokens'] != 3600 or len(metrics['attempts']) != 1):
                raise ValueError('Base actor, serialization or proposal budget drift')
            if actor['id'] != 'base':
                baseline = json.loads((root / 'base' / job['id'] / 'attempt-0/generation.json').read_text())
                if generation['prompt_token_ids'] != baseline['prompt_token_ids']:
                    raise ValueError('Paired tokenized requests differ')
                paired_checks.append({'actor': actor['id'], 'job': job['id'],
                                      'prompt_token_ids_identical': True,
                                      'acceptance_manifest_identical': True,
                                      'registered_actor_and_sampler': True})
            key = job['condition'] + '/' + job['spec']['modality']
            counts[key]['total'] += 1
            counts[key]['success'] += metrics['success']
            counts[key]['generated_tokens'] += metrics['total_generated_tokens']
        rows.append({'actor': actor['id'], 'conditions': dict(counts)})
    save(root / 'comparison.json', {'complete': True, 'rows': rows, 'paired_checks': paired_checks,
                                    'scope': plan['controls'],
                                    'limitations': plan['limitations'], 'plan_sha256': sha(root / 'plan.json')})
    save(root / 'status.json', {'state': 'complete'})


def run(root):
    root = Path(root)
    plan = check_plan(root)
    try:
        for actor in plan['actors']:
            with (root / (actor['id'] + '-driver.log')).open('ab') as log:
                subprocess.run([sys.executable, '-B', '-m', 'executable.topology_transfer', 'evaluate',
                                '--root', str(root), '--actor', actor['id']], check=True,
                               stdout=log, stderr=subprocess.STDOUT)
        summarize(root)
    except Exception as error:
        save(root / 'status.json', {'state': 'stopped_for_inspection', 'error': str(error),
                                    'scope': 'No automatic retry of partial model actions or infrastructure failures.'})
        raise


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action', choices=['prepare', 'run', 'evaluate', 'summarize'])
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--actor')
    args = parser.parse_args()
    if args.action == 'evaluate':
        evaluate(args.root, args.actor)
    else:
        {'prepare': prepare, 'run': run, 'summarize': summarize}[args.action](args.root)
