"""Wait for the exact registered training process, then audit every actor."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time
import traceback
from phase2.exposure_training import checked

root=Path('artifacts/phase2/exposure_training/controlled-1')
def read(path):return json.loads(path.read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def record(state,**fields):
    (root/'postprocess-status.json').write_text(json.dumps({'state':state,**fields},indent=2)+'\n')

try:
    process=read(root/'process.json');plan=checked(root)
    record('waiting_for_registered_training',pid=process['pid'])
    while True:
        ps=subprocess.run(['ps','-p',str(process['pid']),'-o','command='],capture_output=True,text=True)
        live=ps.returncode==0 and 'phase2.exposure_training run' in ps.stdout
        if not live:break
        time.sleep(20)
    if read(root/'status.json')['state']!='complete':raise RuntimeError('Registered training stopped before completion; inspect without retrying')
    for actor in plan['actors']:
        name=actor['id'];directory=root/name;complete=read(directory/'complete.json')
        record('auditing',actor=name)
        for script,folder in [('audit_training.py','training-audits'),('audit_evaluation.py','evaluation-audits')]:
            receipt=root/folder/(name+'.json')
            existing=read(receipt) if receipt.exists() else None
            valid=existing is not None and existing['passed'] and existing['complete_sha256']==sha(directory/'complete.json')
            if script=='audit_training.py' and valid:
                valid=existing['journal_sha256']==sha(directory/'training-trajectories.jsonl.gz')
            if not valid:
                subprocess.run([sys.executable,'-B',str(root/script),name],check=True)
    grouped={};initial={};audit=json.loads(Path('artifacts/phase2/controller_benchmark_audit/20261124T115321359925Z/metrics.json').read_text())
    shortcut={tuple(map(tuple,c['nodes'])):bool(c['syntactically_train_allowed_equivalents']['count'])
              for c in audit['split_audit']['free']['balanced']['cases']}
    rows=[]
    for actor in plan['actors']:
        directory=root/actor['id'];result=read(directory/'complete.json')
        identity=(actor['seed'],actor['recurrent']);checksum=sha(directory/'initial.safetensors')
        assert initial.setdefault(identity,checksum)==checksum
        assert checksum==read(directory/'initialization.json')['sha256']
        assert sha(directory/'final.safetensors')==result['checkpoint_sha256']
        independent=[c for c in result['evaluation']['cases'] if c['family']=='balanced' and
                     not shortcut[tuple(map(tuple,c['target_nodes']))]]
        modes={mode:{'cases':sum(c['mode']==mode for c in independent),
                     'successes':sum(c['mode']==mode and c['query_success'] for c in independent)}
               for mode in plan['evaluation_modes']}
        rows.append({'actor':actor,'summary':result['evaluation']['summary'],
                     'balanced_without_known_shortcut':modes,'training':result['training'],
                     'complete_sha256':sha(directory/'complete.json')})
    comparison={'complete':True,'rows':rows,'scope':plan['scope'],'matching':plan['matching'],
                'limitations':plan['limitations'],'initial_checkpoints_identical_within_seed_architecture':True,
                'training_episodes':sum(r['training']['episodes'] for r in rows),
                'evaluation_rollouts':sum(len(read(root/a['id']/'complete.json')['evaluation']['cases']) for a in plan['actors'])}
    (root/'comparison.json').write_text(json.dumps(comparison,indent=2)+'\n')
    manifest=Path('baseline_archives/20261124T104540711816Z.manifest.json');files=read(manifest)['files']
    assert all(sha(Path(n))==v['sha256'] for n,v in files.items())
    literature=sha(Path('docs/LITERATURE.md'))
    assert literature=='1605fa8fd202906fda28916c7dd958cf7f6a7edf68fddf67345cf1212e76d0f3'
    checked(root)
    record('complete',actors=len(rows),training_episodes=comparison['training_episodes'],
           evaluation_rollouts=comparison['evaluation_rollouts'],baseline_files_verified=len(files),
           literature_sha256=literature,comparison_sha256=sha(root/'comparison.json'),
           scope='Full training/evaluation replay audit complete; human-readable interpretation remains to be written. No model or training rerun.')
except Exception as error:
    record('stopped_for_inspection',error=type(error).__name__+': '+str(error))
    traceback.print_exc();raise
