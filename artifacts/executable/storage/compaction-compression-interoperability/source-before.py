"""Share identical completed PNG data using APFS COW clones, never hard links.

Content and paths remain unchanged. A write to one clone cannot alter another.
The inventory is committed before any replacement; every clone is verified
before an atomic replacement and the complete collection is checked afterward.
"""
import argparse
import ctypes
from datetime import datetime,timezone
import gzip,hashlib,json,os,shutil,stat,uuid
from pathlib import Path


def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def clone(source,destination):
    library=ctypes.CDLL(None,use_errno=True);function=library.clonefile
    function.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_int];function.restype=ctypes.c_int
    if function(os.fsencode(source),os.fsencode(destination),0):
        error=ctypes.get_errno();raise OSError(error,os.strerror(error))


def compact(root,output,limit=None,patterns=None):
    root=Path(root).resolve();output=Path(output);base=Path('artifacts/executable').resolve()
    if not root.is_relative_to(base) or root==base:raise ValueError('Choose a specific executable artifact cohort')
    if output.exists():raise ValueError('Audit output must be a new directory')
    output.mkdir(parents=True);before=os.statvfs(root);rows=[];canonical={}
    patterns=patterns or ['frame-*.png']
    for path in sorted({path for pattern in patterns for path in root.rglob(pattern)}):
        if path.is_symlink() or not path.is_file():continue
        info=path.stat();sha=digest(path);key=(sha,info.st_size)
        first=canonical.setdefault(key,str(path))
        rows.append({'path':str(path),'sha256':sha,'bytes':info.st_size,'mode':stat.S_IMODE(info.st_mode),
                     'mtime_ns':info.st_mtime_ns,'canonical':first})
    if not rows:raise ValueError('No completed matching artifacts found')
    with gzip.open(output/'inventory-before.jsonl.gz','wt') as inventory:
        for row in rows:inventory.write(json.dumps(row)+'\n')
    plan={'utc':datetime.now(timezone.utc).isoformat(),'root':str(root),'patterns':patterns,'files':len(rows),'unique_payloads':len(canonical),
          'limit':limit,'inventory':'inventory-before.jsonl.gz','scope':'APFS copy-on-write data sharing for identical completed artifacts. No hard links, path removal, numerical transformation or parameter-value changes. Independent future writes remain private.'}
    (output/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    count=0
    try:
        for row in rows:
            path=Path(row['path']);source=Path(row['canonical'])
            if source==path or (limit is not None and count>=limit):continue
            if digest(path)!=row['sha256'] or digest(source)!=row['sha256']:raise ValueError('Artifact changed after inventory')
            temporary=path.with_name('.'+path.name+'.cow-'+uuid.uuid4().hex)
            try:
                clone(source,temporary)
                if temporary.stat().st_ino==source.stat().st_ino or digest(temporary)!=row['sha256']:
                    raise ValueError('Clone is not a verified independent inode')
                shutil.copystat(path,temporary)
                os.replace(temporary,path);count+=1
            finally:
                if temporary.exists():temporary.unlink()
        # Do not rely on a clone operation's return code as preservation proof.
        for row in rows:
            path=Path(row['path']);info=path.stat()
            if digest(path)!=row['sha256'] or info.st_size!=row['bytes'] or stat.S_IMODE(info.st_mode)!=row['mode'] or info.st_mtime_ns!=row['mtime_ns']:
                raise ValueError('Post-compaction content/metadata verification failed: '+str(path))
        after=os.statvfs(root)
        result=plan|{'verified':True,'clones_created':count,'free_bytes_before':before.f_bavail*before.f_frsize,
                     'free_bytes_after':after.f_bavail*after.f_frsize,'free_space_observation_caution':'Volume free space also reflects concurrent activity and delayed APFS reclamation; not an exact attributable savings measurement.'}
        (output/'summary.json').write_text(json.dumps(result,indent=2)+'\n');return result
    except Exception as error:
        (output/'failed.json').write_text(json.dumps({'clones_completed':count,'error':str(error),'scope':'All completed replacements were content-verified before atomic rename; inventory remains available.'},indent=2)+'\n')
        raise


def main():
    parser=argparse.ArgumentParser();parser.add_argument('root',type=Path);parser.add_argument('--output',type=Path,required=True);parser.add_argument('--limit',type=int);parser.add_argument('--patterns',nargs='+');args=parser.parse_args()
    result=compact(args.root,args.output,args.limit,args.patterns)
    print(json.dumps({key:result[key] for key in ['files','unique_payloads','clones_created','verified','free_bytes_before','free_bytes_after']}))


if __name__=='__main__':main()
