"""Read-only binary fingerprints; raw library IDs and executable files stay intact."""
import argparse
from collections import defaultdict
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path

from executable.experiment import save

HEADER=b'\x00asm\x01\x00\x00\x00'
SPEC='https://webassembly.github.io/spec/core/binary/modules.html#custom-section'


def digest(data):return hashlib.sha256(data).hexdigest()


def uleb32(data,position,limit=None):
    limit=len(data) if limit is None else limit;value=0
    for index in range(5):
        if position>=limit:raise ValueError('Truncated unsigned LEB32')
        byte=data[position];position+=1
        if index==4 and byte&0xf0:raise ValueError('Unsigned LEB32 overflow')
        value|=(byte&127)<<(7*index)
        if not byte&128:return value,position
    raise ValueError('Unsigned LEB32 overflow')


def views(data):
    """Frame sections, not a type validator. Audited modules already ran in Wasmtime."""
    if data[:8]!=HEADER:raise ValueError('Expected a core WebAssembly version1 binary')
    position=8;core=bytearray(HEADER);no_debug=bytearray(HEADER);sections=[]
    while position<len(data):
        start=position;identity=data[position]
        length,body=uleb32(data,position+1);end=body+length
        if end>len(data):raise ValueError('Truncated WebAssembly section payload')
        name=None
        if identity==0:
            size,name_start=uleb32(data,body,end)
            if name_start+size>end:raise ValueError('Custom section name exceeds payload')
            name=data[name_start:name_start+size].decode('utf-8')
        raw=data[start:end]
        if identity!=0:core.extend(raw)
        if name is None or not name.startswith('.debug_'):no_debug.extend(raw)
        sections.append({'id':identity,'name':name,'bytes':len(raw),'sha256':digest(raw)})
        position=end
    return {'raw_sha256':digest(data),'raw_bytes':len(data),
            'without_debug_sha256':digest(no_debug),'without_debug_bytes':len(no_debug),
            'core_sections_sha256':digest(core),'core_sections_bytes':len(core),
            'sections':sections}


def media_fingerprint(trial,metrics):
    attempt=metrics['attempts'][-1];directory=Path(trial)/f"attempt-{attempt['attempt']}";rows=[]
    for label,items in [('development',attempt['feedback']['development']),('sealed',attempt['sealed'])]:
        for index,item in enumerate(items):
            target=directory/f'{label}-{index}';files={}
            for name in ['audio.f32','audio.wav','text.txt','frames.json']:
                path=target/name
                if path.exists():files[name]=digest(path.read_bytes())
            for path in sorted(target.glob('frame-*.png')):files[path.name]=digest(path.read_bytes())
            rows.append({'phase':label,'index':index,'message':item['message'],
                         'sample_rate':item['execution'].get('sample_rate'),'files':files})
    return digest(json.dumps(rows,sort_keys=True).encode())


def audit(publications,output):
    output=Path(output);output.mkdir(parents=True,exist_ok=False);rows=[]
    for publication in publications:
        for observation in json.loads(Path(publication).read_text())['observations']:
            trial=Path(observation['trial']);metrics=json.loads((trial/'metrics.json').read_text())
            if not metrics['success']:raise ValueError('Publication contains an unsuccessful trial')
            directory=trial/f"attempt-{metrics['attempts'][-1]['attempt']}";module=directory/'program.wasm'
            data=module.read_bytes();record=views(data)
            if record['raw_sha256']!=Path(observation['library_entry']).name:raise ValueError('Raw library identity changed')
            record.update(trial=str(trial),module=str(module),
                          source_sha256=digest((directory/'program.c').read_bytes()),
                          device_abi_sha256=digest((directory/'device_abi.h').read_bytes()),
                          spec_sha256=digest((trial/'spec.json').read_bytes()),
                          evaluation_manifest_sha256=digest((trial/'evaluation_manifest.json').read_bytes()),
                          media_sha256=media_fingerprint(trial,metrics),
                          absolute_trial_path_present=str(directory.resolve()).encode() in data)
            rows.append(record)
    grouped=defaultdict(list)
    for row in rows:grouped[(row['source_sha256'],row['device_abi_sha256'])].append(row)
    source_groups=[]
    for (source,abi),members in grouped.items():
        if len(members)<2:continue
        source_groups.append({'source_sha256':source,'device_abi_sha256':abi,'observations':len(members),
                              'raw_modules':len({r['raw_sha256'] for r in members}),
                              'without_debug_modules':len({r['without_debug_sha256'] for r in members}),
                              'core_section_modules':len({r['core_sections_sha256'] for r in members}),
                              'media_fingerprints':len({r['media_sha256'] for r in members}),
                              'evaluation_manifests':len({r['evaluation_manifest_sha256'] for r in members}),
                              'trials':[r['trial'] for r in members]})
    observable_groups=defaultdict(list)
    for row in rows:
        observable_groups[(row['core_sections_sha256'],row['evaluation_manifest_sha256'],row['spec_sha256'])].append(row)
    consistent=[len({r['media_sha256'] for r in members})==1 for members in observable_groups.values() if len(members)>1]
    summary={'utc':datetime.now(timezone.utc).isoformat(),'observations':len(rows),
             'unique_raw_modules':len({r['raw_sha256'] for r in rows}),
             'unique_without_debug_modules':len({r['without_debug_sha256'] for r in rows}),
             'unique_core_section_modules':len({r['core_sections_sha256'] for r in rows}),
             'identical_source_abi_replicate_groups':len(source_groups),
             'identical_source_groups_with_distinct_raw_modules':sum(r['raw_modules']>1 for r in source_groups),
             'replicated_core_and_input_groups':len(consistent),'replicated_core_input_media_consistent':sum(consistent),
             'modules_containing_absolute_trial_path':sum(r['absolute_trial_path_present'] for r in rows),
             'total_raw_bytes':sum(r['raw_bytes'] for r in rows),
             'total_without_debug_bytes':sum(r['without_debug_bytes'] for r in rows),
             'total_core_section_bytes':sum(r['core_sections_bytes'] for r in rows),
             'reference':SPEC,
             'scope':'Post-hoc read-only audit of published controller successes. Fingerprints omit .debug_* custom sections or all custom sections in memory only. Raw executables, canonical library IDs, metrics, prompts, models, training data, compiler flags and scoring remain unchanged. Core-section identity is a byte identity criterion, not a count of distinct algorithms; different fingerprints can still implement the same behavior. Existing media equality is finite evidence on recorded inputs, not a new replay or proof over all inputs. The section reader frames lengths/names and is not a full WebAssembly validator.'}
    save(output/'modules.json',rows);save(output/'same-source-groups.json',source_groups);save(output/'summary.json',summary)
    print(json.dumps(summary),flush=True)
    return summary


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('publications',type=Path,nargs='+');parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();audit(args.publications,args.output)
