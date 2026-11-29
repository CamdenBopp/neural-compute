"""Explicit small QLoRA adaptation of verified programs; base weights never overwritten."""
import argparse
import json
import subprocess
import sys
from pathlib import Path
from executable.corpus import inspect_corpus


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--data',type=Path,required=True)
    parser.add_argument('--model-manifest',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--iters',type=int,default=40);parser.add_argument('--seed',type=int,default=101)
    parser.add_argument('--loss-policy',choices=['stock','assistant'],default='assistant')
    args=parser.parse_args();manifest=json.loads((args.data/'manifest.json').read_text())
    units={(x['kind'],x['modality'],x['task_seed']) for x in manifest['inventory'] if x['split']=='train'}
    if len(units)<2 or manifest['valid']<1:
        raise ValueError('Need at least two verified training targets and a success from a separate validation task seed')
    quality,payloads=inspect_corpus(args.data,manifest)
    model=json.loads(args.model_manifest.read_text())
    from mlx_lm.utils import load_tokenizer
    from mlx_lm.tuner.datasets import ChatDataset
    from executable.serialization import audit_chat_target
    model_config=json.loads((Path(model['path'])/'config.json').read_text())
    tokenizer=load_tokenizer(model['path'],eos_token_ids=model_config.get('eos_token_id'))
    lengths={};serialization={}
    for split in ['train','valid']:
        rows=[json.loads(line) for line in payloads[split+'.jsonl'].decode().splitlines()]
        serialization[split]=[audit_chat_target(tokenizer,row) for row in rows]
        dataset=ChatDataset(rows,tokenizer,mask_prompt=True)
        stats=[(len(tokens),offset) for tokens,offset in (dataset.process(row) for row in rows)]
        if any(n>4096 or offset>=n for n,offset in stats):
            raise ValueError('Training context would truncate a target or has no target tokens; dataset retained, no updates performed')
        lengths[split]={'examples':len(stats),'total_tokens':sum(n for n,offset in stats),'target_tokens':sum(n-offset for n,offset in stats),'max_context':max(n for n,offset in stats)}
        lengths[split]['expected_loss_positions_per_pass']=sum(n-offset+int(args.loss_policy=='stock' and n<4096) for n,offset in stats)
    loss_audit={'policy':'stock','scope':'Pinned upstream loss; legacy controls preserve its inclusive final bound.'}
    if args.loss_policy=='assistant':
        from executable.assistant_mask import validate
        loss_audit=validate()
    args.output.mkdir(parents=True,exist_ok=False)
    snapshot=args.output/'corpus';snapshot.mkdir()
    for name,payload in payloads.items():(snapshot/name).write_bytes(payload)
    (snapshot/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    entry=['mlx_lm','lora'] if args.loss_policy=='stock' else ['executable.assistant_mask']
    command=[sys.executable,'-B','-m',*entry,'--model',model['path'],'--train','--data',str(snapshot.resolve()),
        '--adapter-path',str(args.output.resolve()),'--fine-tune-type','lora','--num-layers','2','--batch-size','1',
        '--iters',str(args.iters),'--learning-rate','0.00001','--max-seq-length','4096','--grad-checkpoint',
        '--mask-prompt','--steps-per-report','5','--steps-per-eval','20','--val-batches','1','--save-every','20',
        '--seed',str(args.seed)]
    (args.output/'provenance.json').write_text(json.dumps({'command':command,'model':model,'dataset':manifest,'token_lengths':lengths,'serialization_preflight':serialization,'corpus_preflight':quality,'original_corpus':str(args.data.resolve()),'loss_policy':args.loss_policy,'loss_audit':loss_audit,
        'interpretation':'Pipeline adaptation test. Lower validation loss alone is not evidence of computational internalization.'},indent=2))
    with (args.output/'training.log').open('w') as log:
        result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
    (args.output/'status.json').write_text(json.dumps({'returncode':result.returncode}))
    if result.returncode:raise RuntimeError('Training failed; original log and adapter directory retained')

if __name__=='__main__':main()
