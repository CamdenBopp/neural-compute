"""Transparent macOS compression of completed result files, with verified bytes."""
from collections import defaultdict
from datetime import datetime,timezone
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import stat
import subprocess
import uuid

from executable.experiment import save
from executable.storage_maintenance import MODEL_COMMANDS
from phase2.common import verify_baselines

BASE=Path('artifacts/executable').resolve()
COMPRESSED=0x20
SUFFIXES={'.json','.jsonl','.txt','.log','.stderr','.stdout','.c','.s','.ll','.wav','.f32'}
EXCLUDED={'model-cache','model-overlays','adapters','adapter','storage','compiler-cache','zig-local'}


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def metadata(info):
    return {'bytes':info.st_size,'mode':stat.S_IMODE(info.st_mode),'uid':info.st_uid,'gid':info.st_gid,'mtime_ns':info.st_mtime_ns}


def attributes(path):
    # Python's macOS build does not expose os.listxattr. The installed xattr
    # utility lists user-visible metadata; compression's internal storage stays
    # under filesystem management. Keep values out of logs by hashing output.
    return hashlib.sha256(subprocess.check_output(['/usr/bin/xattr','-lx',str(path)])).hexdigest()


def eligible(path,base):
    path=Path(path)
    if path.is_symlink() or not path.is_file() or path.suffix not in SUFFIXES:return False
    if set(path.relative_to(base).parts)&EXCLUDED:return False
    info=path.stat()
    return 16384<=info.st_size<=32*1024**2 and info.st_nlink==1 and info.st_flags==0


def verified_copy(source,destination):
    source=Path(source);destination=Path(destination)
    if destination.exists():raise ValueError('Compression destination must be new')
    before=source.stat();original=digest(source);original_attributes=attributes(source)
    if before.st_flags!=0:raise ValueError('Only ordinary uncompressed result files are supported')
    result=subprocess.run(['/usr/bin/ditto','--noclone','--hfsCompression',str(source),str(destination)],
                          capture_output=True,text=True,timeout=30)
    if result.returncode:raise RuntimeError('ditto compression failed: '+result.stderr[:1000])
    after=destination.stat()
    if digest(destination)!=original or metadata(after)!=metadata(before) or attributes(destination)!=original_attributes:
        raise ValueError('Compressed copy changed logical content or user-visible metadata')
    if digest(source)!=original or metadata(source.stat())!=metadata(before):
        raise ValueError('Source changed during compression; no replacement permitted')
    return {'sha256':original,**metadata(before),'original_blocks':before.st_blocks,'compressed_blocks':after.st_blocks,
            'compressed_flag':bool(after.st_flags&COMPRESSED),'user_attributes_sha256':original_attributes}


def compress(root,output,limit=20):
    root=Path(root).resolve();output=Path(output)
    if not root.is_relative_to(BASE):raise ValueError('Only executable research artifacts are eligible')
    processes=subprocess.check_output(['ps','-axo','pid,command'],text=True)
    if any(any(needle in line for needle in MODEL_COMMANDS) for line in processes.splitlines()):
        raise RuntimeError('Wait until all model/compiler/worker processes are idle')
    baseline_before=verify_baselines();groups=defaultdict(list)
    for path in root.rglob('*'):
        if eligible(path,root):groups[(path.stat().st_size,digest(path))].append(path)
    # Avoid replacing a set of already shared COW copies with independent
    # compressed extents. The pilot processes only unique payloads in this scope.
    choices=[paths[0] for paths in groups.values() if len(paths)==1]
    choices.sort(key=lambda p:(-p.stat().st_size,str(p)))
    selected=choices[:limit] if limit is not None else choices
    output.mkdir(parents=True,exist_ok=False)
    inventory=[{'path':str(p),'sha256':digest(p),**metadata(p.stat()),'blocks':p.stat().st_blocks} for p in selected]
    with gzip.open(output/'inventory-before.json.gz','wt') as stream:json.dump(inventory,stream)
    save(output/'plan.json',{'utc':datetime.now(timezone.utc).isoformat(),'root':str(root),'limit':limit,
                             'eligible_unique_payloads':len(choices),'selected':len(selected),
                             'excluded_components':sorted(EXCLUDED),'suffixes':sorted(SUFFIXES),
                             'scope':'Idle completed-result storage only. Preserve every logical file/path, bytes, mode, uid/gid, user-visible attributes and mtime. Compression changes filesystem storage flags/ctime/allocated blocks. Model/checkpoint directories and all safetensors files are excluded. Scientific plans, runtime quotas and numerical results stay byte-identical.'})
    before_free=shutil.disk_usage(root).free;rows=[]
    try:
        for index,row in enumerate(inventory):
            path=Path(row['path']);temporary=path.with_name('.'+path.name+'.compressed-'+uuid.uuid4().hex)
            try:
                record=verified_copy(path,temporary)
                if record['sha256']!=row['sha256']:raise ValueError('Source differs from committed inventory')
                smaller=record['compressed_flag'] and record['compressed_blocks']*2<=record['original_blocks']
                if smaller:
                    os.replace(temporary,path)
                    if digest(path)!=row['sha256'] or metadata(path.stat())!={k:row[k] for k in metadata(path.stat())}:
                        raise ValueError('Post-replacement verification failed')
                    if attributes(path)!=record['user_attributes_sha256']:
                        raise ValueError('Post-replacement user-visible attributes changed')
                rows.append({'path':str(path),'replaced':bool(smaller),**record})
                with (output/'operations.jsonl').open('a') as stream:
                    stream.write(json.dumps(rows[-1])+'\n');stream.flush();os.fsync(stream.fileno())
            finally:
                if temporary.exists():temporary.unlink()
            if (index+1)%10==0:print(json.dumps({'files':index+1,'replaced':sum(r['replaced'] for r in rows)}),flush=True)
        for row in inventory:
            path=Path(row['path'])
            if digest(path)!=row['sha256'] or metadata(path.stat())!={k:row[k] for k in metadata(path.stat())}:
                raise ValueError('Final collection verification failed')
        baseline_after=verify_baselines()
        if baseline_after!=baseline_before:raise ValueError('Historical baseline inventory changed')
        report={'verified':True,'selected':len(selected),'replaced':sum(r['replaced'] for r in rows),
                'logical_bytes':sum(r['bytes'] for r in rows),'reported_block_reduction_bytes':sum((r['original_blocks']-r['compressed_blocks'])*512 for r in rows if r['replaced']),
                'free_bytes_before':before_free,'free_bytes_after':shutil.disk_usage(root).free,'baseline_after':baseline_after,
                'scope':'Physical filesystem compression only; all committed contents and recorded metadata reverified. Free-space observations include external activity, snapshots, shared blocks and delayed reclamation; reported per-file block reduction is not an exact physical savings guarantee.'}
        save(output/'summary.json',report);print(json.dumps(report),flush=True);return report
    except Exception as error:
        save(output/'failed.json',{'completed_operations':len(rows),'error':str(error),
                                 'scope':'Inventory and per-file receipts preserved; replacements were content/metadata-verified before commit. Original paths remain available.'})
        raise


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('root',type=Path);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--limit',type=int,default=20)
    args=parser.parse_args();compress(args.root,args.output,args.limit)
