"""Factorial prompt-role diagnostic; no controller source or algorithm supplied."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tarfile

from executable.controller_transfer import sha
from executable.experiment import save

PARENT = Path('artifacts/executable/request-diversity/morse-transfer-1')
CONDITIONS = ['original', 'carrier-name', 'explicit-binding', 'both']
BINDING = ('\nMORSE-SPECIFIC ARGUMENT BINDING: Both dots and dashes use first argument 0; '
           'their difference is signal_ms: 35 for a dot, 105 for a dash. '
           'The first argument is a carrier choice and does not encode the dot/dash character.\n')


def requests(original, condition):
    if condition not in CONDITIONS:
        raise ValueError('Unknown role condition')
    chat = json.loads(json.dumps(original))
    if [m['role'] for m in chat] != ['system', 'user']:
        raise ValueError('Initial public request only')
    if condition in ['carrier-name', 'both']:
        for message in chat:
            message['content'] = re.sub(r'\bencoded_bit\b', 'carrier_selector', message['content'])
    if condition in ['explicit-binding', 'both']:
        chat[1]['content'] += BINDING
    return chat


def prepare(root):
    root = Path(root)
    old = json.loads((PARENT / 'plan.json').read_text())
    done = json.loads((PARENT / 'comparison.json').read_text())
    if not done['complete'] or done['success'] != 0:
        raise ValueError('Requires the completed failed greedy seven-policy cohort')
    root.mkdir(parents=True, exist_ok=False)
    entries = []
    for actor in old['actors']:
        parent = PARENT / actor['id']
        baseline = json.loads((parent / 'plan.json').read_text())
        job = baseline['jobs'][0]
        trial = parent / 'trials' / job['id']
        original = json.loads((trial / 'attempt-0/messages.json').read_text())
        generation = json.loads((trial / 'attempt-0/generation.json').read_text())
        if original != job['messages'] or baseline['attempts'] != 1:
            raise ValueError('Original request or budget drift')
        for condition in CONDITIONS:
            name = actor['id'] + '-' + condition
            target = root / name
            if condition == 'original':
                target.symlink_to(parent.resolve(), target_is_directory=True)
                entries.append({'id':name, 'actor':actor['id'], 'condition':condition, 'reused':True,
                                'baseline_trial':str(trial), 'baseline_metrics_sha256':sha(trial/'metrics.json'),
                                'baseline_generation_sha256':sha(trial/'attempt-0/generation.json')})
                continue
            target.mkdir()
            current = json.loads(json.dumps(baseline))
            current['jobs'][0]['messages'] = requests(original, condition)
            for file in ['original-backend.c', 'instrumented-backend.c', 'protocol-data.c', 'stress-plan.json']:
                (target / file).write_bytes((parent / file).read_bytes())
            current.update(registered_utc=datetime.now(timezone.utc).isoformat(),
                           evaluation_policy_id='morse-media-v1-exact-DONE',
                           scope='Post-hoc known-task role-binding diagnostic with unchanged public lookup data and native backend. One fresh greedy candidate, no repair, new training, human controller fix or response selection. Prompt rename/explicit semantic restatement are assistance factors, not neural vocabulary discovery. Familiar Morse may be pretraining recall.')
            save(target / 'plan.json', current)
            entries.append({'id':name, 'actor':actor['id'], 'condition':condition, 'reused':False,
                            'baseline_trial':str(trial), 'baseline_generation_sha256':sha(trial/'attempt-0/generation.json'),
                            'expected_generation':{k:generation[k] for k in ['seed','temperature','top_p','top_k','max_tokens','model_revision','chat_template_sha256','adapter_weights_sha256']}})
    plan = {'registered_utc':datetime.now(timezone.utc).isoformat(), 'entries':entries,
            'parent_comparison_sha256':sha(PARENT/'comparison.json'),
            'source_sha256':{str(p):sha(p) for p in Path('executable').glob('*.py')},
            'policy':'Seven unchanged actors, four prompt conditions. Reuse each original failed greedy sample once; generate21 new candidates, one per new condition/actor, with the original sampler and output budget. No failed source or feedback in new prompts. Complete all generations before61-message stress; no sealed or stress repair.',
            'hypotheses':['Changing only the public first-argument name may reduce carrier-versus-mark confusion.',
                          'Restating the already entailed carrier/duration binding may improve API use without supplying a controller.',
                          'The interaction may differ across frozen and visually adapted policies; include all actors regardless of earlier results.'],
            'limitations':'One reused familiar Morse task and seven related actors, not independent algorithms or a new discovery rate. Input tokens/context differ; output proposal budgets match. Existing wording already entails both marks use carrier0. This tests prompt/interface assistance, not intrinsic representation geometry or new weight-level learning.',
            'metadata_version':'The harness now distinguishes fresh provided prompts from repair and records the declared policy ID. The previously sampled controls keep their historical raw metadata. AST equivalence and regression receipts document metadata-only changes; generation, decoder and stopping behavior remain unchanged.'}
    save(root / 'plan.json', plan)
    with tarfile.open(root / 'source.tar.gz', 'w:gz') as archive:
        for path in Path('executable').glob('*.py'):
            archive.add(path, arcname=str(path))
    print(json.dumps({'root':str(root),'conditions':len(entries),'new_candidates':21,'reused':7}), flush=True)


def check(root):
    plan = json.loads((root / 'plan.json').read_text())
    if sha(PARENT/'comparison.json') != plan['parent_comparison_sha256']:
        raise ValueError('Baseline comparison changed')
    for file, checksum in plan['source_sha256'].items():
        if sha(file) != checksum:
            raise ValueError('Registered implementation changed: ' + file)
    for entry in plan['entries']:
        baseline = Path(entry['baseline_trial'])
        if sha(baseline/'attempt-0/generation.json') != entry['baseline_generation_sha256']:
            raise ValueError('Reused baseline action changed')
        if entry['reused'] and sha(baseline/'metrics.json') != entry['baseline_metrics_sha256']:
            raise ValueError('Reused baseline metrics changed')
    return plan


def run(root):
    root = Path(root)
    plan = check(root)
    completed = []
    try:
        for entry in plan['entries']:
            target = root / entry['id']
            complete = (target/'trials/6201/metrics.json').exists() and (target/'summary.json').exists()
            if not complete:
                if (target/'generation.log').exists() or (target/'trials').exists():
                    raise RuntimeError('Inspect interrupted condition without resampling: ' + entry['id'])
                if shutil.disk_usage(root).free < 1024**3:
                    raise RuntimeError('Storage guard before unstarted condition')
                save(root/'status.json',{'state':'running','current':entry['id'],'completed':completed})
                with (target/'generation.log').open('xb') as log:
                    subprocess.run([sys.executable,'-B','-m','executable.morse_controller','run','--root',str(target)],
                                   stdout=log,stderr=subprocess.STDOUT,check=True)
            completed.append(entry['id'])
        save(root/'status.json',{'state':'generation_complete','completed':completed})
        for entry in plan['entries']:
            if entry['reused']:
                continue
            target = root / entry['id']
            if (target/'stress/summary.json').exists():
                continue
            if (target/'stress').exists():
                raise RuntimeError('Inspect partial stress history')
            save(root/'status.json',{'state':'stress','current':entry['id'],'completed':completed})
            with (target/'stress.log').open('xb') as log:
                subprocess.run([sys.executable,'-B','-m','executable.morse_stress','run','--root',str(target)],
                               stdout=log,stderr=subprocess.STDOUT,check=True)
        # Finite stress qualification is separate from the primary acceptance
        # endpoint. Never repair or replace a candidate based on these results.
        from executable.experiment import retain
        publication = []
        for entry in plan['entries']:
            if entry['reused']:
                continue
            target = root / entry['id']
            trial = target/'trials/6201'
            metrics = json.loads((trial/'metrics.json').read_text())
            stress = json.loads((target/'stress/summary.json').read_text())
            required = len(json.loads((target/'stress-plan.json').read_text())['messages'])
            qualified = (metrics['success'] and stress['audited'] == 1 and
                         required > 0 and bool(stress['controllers']) and
                         all(c['passed'] == c['total'] == required for c in stress['controllers']))
            stored = None
            if qualified:
                save(trial/'evaluation-contract.json', {'text_exact':'DONE'})
                stored = retain(trial, 'artifacts/executable/library')
            publication.append({'condition':entry['id'], 'acceptance_success':metrics['success'],
                                'registered_stress_qualified':bool(qualified), 'library_entry':stored})
        save(root/'library-publication.json', {'entries':publication,
            'scope':'Primary outcomes unchanged. Only accepted controllers passing the entire frozen stress plan are retained. Native backend/component assistance remains explicit; default standalone SFT exclusions unchanged.'})
        summarize(root)
        save(root/'status.json',{'state':'complete','completed':completed})
    except Exception as error:
        save(root/'status.json',{'state':'stopped_for_inspection','error':str(error),
                               'scope':'No automatic resampling or repair after infrastructure/partial-state errors.'})
        raise


def summarize(root):
    root = Path(root)
    plan = check(root)
    rows = []
    for entry in plan['entries']:
        target = root / entry['id']
        current = json.loads((target/'plan.json').read_text())
        job = current['jobs'][0]
        trial = target/'trials'/job['id']
        metrics = json.loads((trial/'metrics.json').read_text())
        generation = json.loads((trial/'attempt-0/generation.json').read_text())
        original = json.loads((Path(entry['baseline_trial'])/'attempt-0/messages.json').read_text())
        if json.loads((trial/'attempt-0/messages.json').read_text()) != requests(original,entry['condition']):
            raise ValueError('Factorial prompt drift')
        if len(metrics['attempts']) != 1:
            raise ValueError('Unexpected extra proposal')
        if not entry['reused'] and any(generation[k] != v for k,v in entry['expected_generation'].items()):
            raise ValueError('Actor/sampler mismatch')
        baseline_manifest = Path(entry['baseline_trial'])/'evaluation_manifest.json'
        if json.loads((trial/'evaluation_manifest.json').read_text()) != json.loads(baseline_manifest.read_text()):
            raise ValueError('Acceptance messages changed')
        original_root = Path(entry['baseline_trial']).parent.parent
        for file in ['instrumented-backend.c','protocol-data.c','stress-plan.json']:
            if (target/file).read_bytes() != (original_root/file).read_bytes():
                raise ValueError('Backend/data/stress drift')
        stress = json.loads((target/'stress/summary.json').read_text())
        rows.append({'actor':entry['actor'],'condition':entry['condition'],'reused':entry['reused'],
                     'success':metrics['success'],'compiled':bool(metrics['attempts'][0]['feedback'].get('compilation',{}).get('ok')),
                     'hit_token_cap':generation['hit_token_cap'],'generated_tokens':generation['generated_tokens'],
                     'stress_audited':stress['audited'],'stress_passed':sum(c['passed'] for c in stress['controllers']),
                     'stress_total':sum(c['total'] for c in stress['controllers']),'metrics_sha256':sha(trial/'metrics.json')})
    save(root/'comparison.json',{'complete':True,'rows':rows,'new_proposals':sum(not r['reused'] for r in rows),
                                 'scope':plan['limitations'],'plan_sha256':sha(root/'plan.json')})


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('action',choices=['prepare','run','summarize'])
    parser.add_argument('--root',type=Path,required=True)
    args = parser.parse_args()
    {'prepare':prepare,'run':run,'summarize':summarize}[args.action](args.root)
