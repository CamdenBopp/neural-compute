"""Validate the actual supervised corpus and current post-trial audit evidence."""
import hashlib
import json
from pathlib import Path

from executable.audit_index import audits_for


def inspect_corpus(directory,manifest):
    directory=Path(directory);payloads={};files={}
    for split in ['train','valid']:
        name=split+'.jsonl';payload=(directory/name).read_bytes()
        digest=hashlib.sha256(payload).hexdigest()
        expected=manifest.get('file_sha256',{}).get(name)
        if expected is not None and expected!=digest:
            raise ValueError(f'{name} differs from the exported corpus hash')
        rows=[json.loads(line) for line in payload.decode().splitlines() if line]
        if len(rows)!=manifest[split]:raise ValueError(f'{split} row count differs from the manifest')
        payloads[name]=payload;files[name]={'sha256':digest,'rows':len(rows),'export_hash_present':expected is not None}
    checked=[]
    for item in manifest['inventory']:
        source=Path(item['source'])
        if item.get('replay_validation'):source=Path(item['replay_validation']).parent
        module=source/'program.wasm'
        if not module.exists():raise ValueError('Training source module is missing: '+str(module))
        audits=audits_for(module)
        if any(audit['in_domain_passed']<audit['in_domain_total'] for audit in audits):
            raise ValueError('Training source has a known in-domain stress failure; re-export the corpus: '+str(source))
        checked.append({'source':str(source),'module_sha256':hashlib.sha256(module.read_bytes()).hexdigest(),'audit_count':len(audits)})
    return {'files':files,'source_audits':checked,
            'scope':'Current file identity and known-audit preflight; passing finite tests is not a proof of source correctness. Legacy manifests without export hashes are identified explicitly.'},payloads
