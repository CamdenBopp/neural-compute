"""Owned-cache recovery and private COW sharing at an idle cohort boundary."""
from datetime import datetime,timezone
import gzip
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

from executable.artifact_clones import compact
from executable.experiment import save
from phase2.common import verify_baselines

BASE=Path('artifacts/executable').resolve()
MODEL_COMMANDS=[' -m executable.controller_transfer evaluate ', ' -m executable.morse_controller run ',
                ' -m executable.retention adapted ', ' -m executable.train ',
                ' -m mlx_lm ', ' -m executable.assistant_mask ', ' -m executable.worker ', ' -m ziglang ']
PATTERNS=['frame-*.png','audio.f32','audio.wav','candidate.c','program.c','linked-function.c',
          'protocol-data.c','pulse-contract.h','backend-config.h','program.s','program.ll','program.o','program.wasm']


def maintain(cohort,output):
    cohort=Path(cohort).resolve();output=Path(output)
    if cohort==BASE or not cohort.is_relative_to(BASE):raise ValueError('Choose a specific executable cohort')
    status=json.loads((cohort/'status.json').read_text())
    if status['state'] not in ['storage_wait','complete']:
        raise ValueError('Only a paused or completed cohort can be maintained')
    processes=subprocess.check_output(['ps','-axo','pid,command'],text=True)
    active=[line for line in processes.splitlines() if any(needle in line for needle in MODEL_COMMANDS)]
    if active:raise RuntimeError('Model/compiler still active; no cache or artifact mutation performed')
    baseline_before=verify_baselines()
    output.mkdir(parents=True,exist_ok=False)
    directories=list(cohort.rglob('zig-local'))
    global_headers=BASE/'compiler-cache/h'
    if global_headers.exists():directories.append(global_headers)
    inventory=[]
    for directory in directories:
        if directory.is_symlink() or not directory.is_dir() or not directory.is_relative_to(BASE):
            raise ValueError('Unexpected cache path: '+str(directory))
        for path in directory.rglob('*'):
            if path.is_symlink():inventory.append({'path':str(path),'symlink_target':str(path.readlink())})
            elif path.is_file():
                info=path.stat()
                inventory.append({'path':str(path),'bytes':info.st_size,
                                  'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    with gzip.open(output/'cache-inventory.json.gz','wt') as stream:json.dump(inventory,stream)
    # Commit the exact allowlist before deletion; never remove compiler libraries,
    # model files, research outputs or another user's caches.
    save(output/'plan.json',{'utc':datetime.now(timezone.utc).isoformat(),'cohort':str(cohort),
                             'cohort_status':status,'cache_directories':[str(p) for p in directories],
                             'patterns':PATTERNS,'baseline_before':baseline_before})
    before=shutil.disk_usage(cohort).free
    for directory in directories:shutil.rmtree(directory)
    result=None
    if any(next(cohort.rglob(pattern),None) is not None for pattern in PATTERNS):
        result=compact(cohort,output/'private-artifact-clones',patterns=PATTERNS)
    baseline_after=verify_baselines()
    if baseline_before!=baseline_after:raise ValueError('Historical baseline inventory changed')
    report={'utc':datetime.now(timezone.utc).isoformat(),'removed_cache_directories':len(directories),
            'inventoried_cache_files':len(inventory),'baseline_after':baseline_after,
            'private_clones_verified':result['verified'] if result else True,
            'clones_created':result['clones_created'] if result else 0,
            'free_before':before,'free_after':shutil.disk_usage(cohort).free,
            'scope':'Idle paused/completed cohort only. Remove exact project-owned Zig local and header-cache allowlist; retain compiler libraries, root source/IR/assembly/objects/executables, all model/checkpoint and media paths. Private COW sharing verifies bytes/mode/mtime and preserves independent future writes. Free-space changes also reflect concurrent external activity; numerical outputs, logical resource quotas and scoring do not change.'}
    save(output/'summary.json',report)
    return report
