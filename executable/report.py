"""Aggregate all attempts, including failures, without pooling unlike conditions."""
import argparse
import hashlib
import json
from pathlib import Path
from executable.audit_index import audits_for


def summarize(root):
    root=Path(root);trials=[]
    for path in sorted(root.glob('*/metrics.json')):
        metrics=json.loads(path.read_text());tokens=prompt_tokens=0;generation_seconds=0.;peak=0;fuel=0;worker=0.;compilation_seconds=0.;sources=[];outcomes=[]
        for record in metrics['attempts']:
            attempt=path.parent/f"attempt-{record['attempt']}"
            generated=json.loads((attempt/'generation.json').read_text())
            feedback=record['feedback'];development=feedback.get('development',[])
            if record.get('sealed'):
                stage='verified' if all(test['verification']['passed'] for test in record['sealed']) else 'sealed_failure'
            elif development:
                stage='runtime_failure' if any(not test['execution'].get('ok') for test in development) else 'development_verification_failure'
            elif feedback.get('compilation',{}).get('ok') is False:
                stage='compilation_failure'
            elif metrics.get('proposal_format')=='edits':stage='edit_application_failure'
            else:stage='extraction_or_harness_failure'
            outcomes.append({'attempt':record['attempt'],'stage':stage,'hit_token_cap':generated.get('hit_token_cap'),
                             'finish_reason':generated.get('finish_reason'),'generated_tokens':generated['generated_tokens']})
            tokens+=generated['generated_tokens'];prompt_tokens+=generated['prompt_tokens'];generation_seconds+=generated['seconds'];peak=max(peak,generated['peak_mlx_bytes'])
            compilation_path=attempt/'compilation.json'
            if compilation_path.exists():compilation_seconds+=json.loads(compilation_path.read_text()).get('compile_seconds',0)
            for execution in attempt.glob('*/result.json'):
                result=json.loads(execution.read_text());fuel+=result.get('fuel_used',0);worker+=result.get('wall_seconds_including_worker',0)
            for source in list(attempt.glob('program.c'))+list(attempt.glob('program.wat')):
                sources.append({'bytes':source.stat().st_size,'sha256':hashlib.sha256(source.read_bytes()).hexdigest()})
        final_module=path.parent/f"attempt-{metrics['attempts'][-1]['attempt']}"/'program.wasm'
        audits=audits_for(final_module)
        trials.append({'task':path.parent.name,'seed':metrics['seed'],'kind':metrics['kind'],'modality':metrics['modality'],
            'evaluation_profile':metrics.get('evaluation_profile','short'),'post_trial_stress_audits':audits,
            'initialization':metrics.get('initialization','fresh'),'parent_trial':metrics.get('parent_trial'),
            'proposal_format':metrics.get('proposal_format','program'),'feedback_detail':metrics.get('feedback_detail','none'),
            'generation_seed':metrics.get('generation_seed',metrics['seed']),
            'components':metrics.get('components',[]),
            'success':metrics['success'],'pass_at_one':metrics['pass_at_one'],'attempts':len(metrics['attempts']),
            'attempt_outcomes':outcomes,'truncated_candidates':sum(item['hit_token_cap'] is True for item in outcomes),
            'prompt_tokens':prompt_tokens,'generated_tokens':tokens,'generation_seconds':generation_seconds,
            'peak_mlx_bytes':peak,'fuel_all_executions':fuel,'worker_seconds_all_executions':worker,
            'compile_seconds_where_recorded':compilation_seconds,'sources':sources,
            'wasm_bytes_final':metrics['attempts'][-1].get('wasm_bytes')})
    return {'run':str(root),'trials':trials,'completed_trials':len(trials),
        'pass_at_one':sum(x['pass_at_one'] for x in trials)/len(trials) if trials else None,
        'repair_or_first_success':sum(x['success'] for x in trials)/len(trials) if trials else None,
        'caution':'Exploratory per-condition counts. No transfer/internalization claim from this aggregate. Historical freestanding compiler timing was not recorded.'}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('run',type=Path);args=parser.parse_args()
    result=summarize(args.run);(args.run/'analysis.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(result,indent=2))

if __name__=='__main__':main()
