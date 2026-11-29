"""Complete-cohort reports; never select checkpoints or pool reused baselines."""
import argparse
from collections import defaultdict
import json
from pathlib import Path

from executable.controller_transfer import sha
from executable.experiment import save
from executable.wasm_byte_audit import views


def completed_plan(root):
    root=Path(root);plan=json.loads((root/'plan.json').read_text())
    if json.loads((root/'status.json').read_text())['state']!='complete':
        raise ValueError('Finish the complete registered cohort before aggregate reporting')
    return root,plan


def prospective(root):
    root,plan=completed_plan(root);policies={};details=[];checks=[]
    for index,actor in enumerate(plan['actors']):
        target=root/actor['id'];comparison=json.loads((target/'comparison.json').read_text())
        if not comparison['complete'] or len(comparison['paired_input_checks'])!=len(plan['jobs']):
            raise ValueError('Incomplete paired comparison: '+actor['id'])
        if not all(all(value for key,value in check.items() if key!='job') for check in comparison['paired_input_checks']):
            raise ValueError('A matched-input invariant failed')
        for arm,name in [('base','base'),('adapted',actor['id'])]:
            if arm=='base' and index:continue
            outcomes={};counts=defaultdict(lambda:{'passed':0,'total':0});tokens=0
            for job in plan['jobs']:
                trial=target/arm/job['id'];metrics=json.loads((trial/'metrics.json').read_text())
                if len(metrics['attempts'])!=1:raise ValueError('One-candidate budget changed')
                generation=json.loads((trial/'attempt-0/generation.json').read_text())
                condition=job['id'].rsplit('-',1)[0];outcomes[job['id']]=metrics['success']
                counts[condition]['total']+=1;counts[condition]['passed']+=metrics['success'];tokens+=generation['generated_tokens']
                candidate=trial/'attempt-0/candidate.c';module=trial/'attempt-0/program.wasm';identity=views(module.read_bytes()) if module.exists() else None
                details.append({'policy':name,'job':job['id'],'success':metrics['success'],'generated_tokens':generation['generated_tokens'],
                                'candidate_utf8_bytes':candidate.stat().st_size if candidate.exists() else None,
                                'raw_wasm_bytes':identity['raw_bytes'] if identity else None,
                                'without_debug_wasm_bytes':identity['without_debug_bytes'] if identity else None,
                                'framed_code_section_bytes':sum(s['bytes'] for s in identity['sections'] if s['id']==10) if identity else None,
                                'metrics_sha256':sha(trial/'metrics.json')})
            policies[name]={'conditions':dict(counts),'total_passed':sum(outcomes.values()),'total_requests':len(outcomes),
                            'generated_tokens':tokens,'outcomes':outcomes}
        checks.append({'actor':actor['id'],'comparison_sha256':sha(target/'comparison.json'),'matched_pairs':len(comparison['paired_input_checks'])})
    contrasts=[]
    for seed in [7101,7102]:
        for variant in ['alternating','aligned']:
            control=policies[f'single-{seed}']['outcomes'];mixed=policies[f'{variant}-{seed}']['outcomes']
            by_condition=defaultdict(lambda:{'both_pass':0,'control_only':0,'mixed_only':0,'both_fail':0})
            for job in plan['jobs']:
                a=control[job['id']];b=mixed[job['id']]
                field='both_pass' if a and b else 'control_only' if a else 'mixed_only' if b else 'both_fail'
                by_condition[job['id'].rsplit('-',1)[0]][field]+=1
            contrasts.append({'control':f'single-{seed}','mixed':f'{variant}-{seed}','conditions':dict(by_condition)})
    report={'complete':True,'task_configurations':len({j['spec']['seed'] for j in plan['jobs']}),'policies':policies,
            'paired_training_interventions':contrasts,'input_checks':checks,'registered_plan_sha256':sha(root/'plan.json'),
            'scope':'Every final policy on the reserved cohort, no selection or repair. One frozen-base generation set is counted once. Three request conditions per codebook are paired, not independent task definitions. Adaptation seeds share a base model and teacher targets; these counts do not estimate a population algorithm-learning rate. Program-byte fields include the provided backend; candidate source excludes it. Physical wall times are not matched.'}
    save(root/'aggregate.json',report);save(root/'program-cost-details.json',details)
    print(json.dumps({'complete':True,'policies':len(policies),'configurations':report['task_configurations']}),flush=True)
    return report


def retention(root):
    root,plan=completed_plan(root);rows=[];baseline=None
    for actor in plan['actors']:
        target=root/actor['id'];comparison=json.loads((target/'comparison.json').read_text())
        if not comparison['complete'] or len(comparison['paired_input_checks'])!=len(plan['jobs']):raise ValueError('Incomplete retention pairing')
        current={r['family']:r['arms']['base'] for r in comparison['rows']}
        if baseline is None:baseline=current
        elif baseline!=current:raise ValueError('Reused baseline outcomes differ across policies')
        rows.append({'policy':actor['id'],'families':comparison['rows'],'comparison_sha256':sha(target/'comparison.json'),
                     'matched_request_checks':len(comparison['paired_input_checks'])})
    report={'complete':True,'policies':rows,'frozen_baseline_counted_once':baseline,'registered_plan_sha256':sha(root/'plan.json'),
            'scope':'Selected historical retention diagnostic, three stochastic proposals per fixed family. Shared baseline requests/outcomes are not independent replications across adapters. Base-only successes flag possible interference; base failures cannot be labeled forgotten. No long-term accumulation or population forgetting-rate claim.'}
    save(root/'aggregate.json',report);print(json.dumps({'complete':True,'policies':len(rows),'families':len(baseline)}),flush=True)
    return report


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('study',choices=['prospective','retention']);parser.add_argument('--root',type=Path,required=True)
    args=parser.parse_args();{'prospective':prospective,'retention':retention}[args.study](args.root)
