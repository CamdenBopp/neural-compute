"""Export verified SFT targets and complete RL/repair trajectories without leakage."""
import argparse
import hashlib
import json
from pathlib import Path
from executable.prompts import extract
from executable.audit_index import audits_for


def library_audits(directory):
    return audits_for(Path(directory)/'program.wasm')


def export(runs,destination,validation_seeds,kind=None,modality=None,include_repairs=False,verified_replays=None,distill_library=False):
    destination=Path(destination);destination.mkdir(parents=True,exist_ok=False)
    train=[];valid=[];trajectories=[];seen=set();inventory=[];excluded=[]
    for root in runs:
        for path in sorted(Path(root).rglob('metrics.json')):
            metrics=json.loads(path.read_text())
            if 'attempts' not in metrics:continue
            spec=json.loads((path.parent/'spec.json').read_text())
            # Frozen no-library successes only. Keep library/adapted data separate.
            eligible=metrics['success'] and metrics.get('target_granularity','program')=='program' and metrics.get('proposal_format','program')=='program' and not metrics.get('components') and (not metrics['library_access'] or distill_library) and not metrics['adapter'] and (kind is None or spec['kind']==kind) and (modality is None or spec['modality']==modality)
            for attempt in metrics['attempts']:
                directory=path.parent/f"attempt-{attempt['attempt']}"
                prompt=json.loads((directory/'messages.json').read_text())
                generation=json.loads((directory/'generation.json').read_text());response=generation['text']
                source_origin=generation.get('source_origin',metrics.get('source_origin','neural-model'))
                # A successful native search is a useful outcome, never a sampled
                # action from the neural policy. Unknown non-neural origins also
                # fail closed, regardless of a caller's eligibility assertion.
                neural_action=source_origin=='neural-model'
                on_policy=neural_action and generation.get('on_policy_rl_eligible',metrics.get('on_policy_rl_eligible',True))
                actual_passed=metrics['success'] and attempt is metrics['attempts'][-1]
                audits=library_audits(directory) if actual_passed else []
                stress_failure=any(audit['in_domain_passed']<audit['in_domain_total'] for audit in audits)
                passed=eligible and actual_passed and not stress_failure and neural_action
                if actual_passed and stress_failure:
                    excluded.append({'source':str(directory.resolve()),'reason':'known_in_domain_stress_failure','audits':audits})
                trajectories.append({'messages':prompt+[{'role':'assistant','content':response}],
                    'reward':int(actual_passed),'actor':{key:generation.get(key) for key in ['model_revision','adapter','adapter_weights_sha256','chat_template_sha256','temperature','top_p','top_k','seed']},
                    'prompt_token_ids':generation.get('prompt_token_ids'),'generated_token_ids':generation.get('generated_token_ids'),'outcome':attempt,'spec':spec,'provenance':str(directory.resolve()),
                    'eligible_for_sft':passed,'post_trial_stress_audits':audits,
                    'source_origin':source_origin,'on_policy_rl_eligible':bool(on_policy),
                    'target_granularity':metrics.get('target_granularity','program'),
                    'off_policy_reason':None if on_policy else 'Non-neural source or explicitly excluded action; outcome reward is not a neural-policy action.',
                    'proposal_format':metrics.get('proposal_format','program'),'components':metrics.get('components',[])})
                if not passed:continue
                key=(metrics['model_revision'],spec['kind'],spec['modality'],spec['seed'],response)
                if key in seen:continue
                seen.add(key)
                # Final correct program target; never supervise earlier failed assistant outputs.
                if (directory/'program.c').exists():language,source='c',(directory/'program.c').read_text()
                elif (directory/'program.wat').exists():language,source='wat',(directory/'program.wat').read_text()
                else:language,source=extract(response)
                if source not in response:raise ValueError('Selected source no longer matches the original model response')
                canonical='```'+language+'\n'+source+'\n```'
                synthesis_prompt=prompt[:2]
                if metrics['library_access']:
                    from executable.contracts import initial as contract_initial
                    synthesis_prompt=contract_initial(spec)
                    synthesis_prompt[0]['content']+='\nStandard numerical C headers are automatically included by SDK-v2.'
                row={'messages':synthesis_prompt+[{'role':'assistant','content':canonical}]}
                split=valid if spec['seed'] in validation_seeds else train
                split.append(row)
                inventory.append({'split':'valid' if split is valid else 'train','task_seed':spec['seed'],
                                  'kind':spec['kind'],'modality':spec['modality'],'source':str(directory.resolve()),'target_type':'library_distillation_without_reference' if metrics['library_access'] else 'direct_synthesis'})
                if include_repairs and len(prompt)>2 and not metrics['library_access']:
                    split.append({'messages':prompt+[{'role':'assistant','content':canonical}]})
                    inventory.append({'split':'valid' if split is valid else 'train','task_seed':spec['seed'],
                                      'kind':spec['kind'],'modality':spec['modality'],'source':str(directory.resolve()),'target_type':'repair_last_turn_only'})
    replay_inventory=[]
    if verified_replays is not None:
        for replay_path in sorted(Path(verified_replays).rglob('replay.json')):
            replay=json.loads(replay_path.read_text());original=Path(replay['original'])
            if replay.get('source_modified') or not replay.get('verdicts') or not all(x['passed'] for x in replay['verdicts']):continue
            if (replay_path.parent/'program.c').read_bytes()!=(original/'program.c').read_bytes():
                raise ValueError('Replay source differs from original model output')
            audits=library_audits(replay_path.parent)
            if any(audit['in_domain_passed']<audit['in_domain_total'] for audit in audits):
                excluded.append({'source':str(replay_path.parent.resolve()),'reason':'known_in_domain_stress_failure','audits':audits})
                continue
            spec=json.loads((original.parent/'spec.json').read_text())
            if (kind is not None and spec['kind']!=kind) or (modality is not None and spec['modality']!=modality):continue
            generated=json.loads((original/'generation.json').read_text())
            language,source=extract(generated['text'])
            prompt=json.loads((original/'messages.json').read_text())[:2]
            prompt[0]['content']+='\nStandard numerical C headers are automatically included by SDK-v2.'
            row={'messages':prompt+[{'role':'assistant','content':'```'+language+'\n'+source+'\n```'}]}
            split=valid if spec['seed'] in validation_seeds else train
            split.append(row)
            item={'split':'valid' if split is valid else 'train','task_seed':spec['seed'],'kind':spec['kind'],
                  'modality':spec['modality'],'source':str(original.resolve()),'target_type':'unchanged_source_replayed_under_sdk_v2',
                  'replay_validation':str(replay_path.resolve()),'prompt_relabel':'SDK-v2 automatic declaration prelude',
                  'on_policy_rl_eligible':False}
            inventory.append(item);replay_inventory.append(item)
    for name,rows in [('train',train),('valid',valid),('trajectories',trajectories)]:
        (destination/f'{name}.jsonl').write_text(''.join(json.dumps(row)+'\n' for row in rows))
    manifest={'distill_library':distill_library,'source_replays':replay_inventory,'excluded_known_stress_failures':excluded,'train':len(train),'valid':len(valid),'trajectories':len(trajectories),
              'file_sha256':{name+'.jsonl':hashlib.sha256((destination/(name+'.jsonl')).read_bytes()).hexdigest() for name in ['train','valid','trajectories']},
              'kind_filter':kind,'modality_filter':modality,'include_repairs':include_repairs,'validation_seeds':sorted(validation_seeds),'inventory':inventory,
              'policy':'Whole task-seed split; no sealed messages/decoder outputs in SFT. Failed programs are history, not positive SFT targets. Native-search outcomes are off-policy records, excluded from default SFT and on-policy RL.'}
    (destination/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    return manifest


def main():
    parser=argparse.ArgumentParser();parser.add_argument('runs',nargs='+',type=Path)
    parser.add_argument('--distill-library',action='store_true');parser.add_argument('--verified-replays',type=Path);parser.add_argument('--kind',choices=['dtmf','morse','invented','echo','oscillator']);parser.add_argument('--modality',choices=['audio','visual','text']);parser.add_argument('--include-repairs',action='store_true');parser.add_argument('--output',type=Path,required=True);parser.add_argument('--validation-seeds',type=int,nargs='+',required=True)
    args=parser.parse_args();print(json.dumps(export(args.runs,args.output,set(args.validation_seeds),args.kind,args.modality,args.include_repairs,args.verified_replays,args.distill_library),indent=2))

if __name__=='__main__':main()
