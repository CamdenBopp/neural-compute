"""Match audit evidence across path-dependent Wasm debug metadata.

This is exact identity of non-custom sections, not semantic equivalence between
otherwise different programs. Original binaries and their SHA-256 remain intact.
"""
import hashlib
import json
from pathlib import Path


def execution_sha256(module):
    data=Path(module).read_bytes()
    if data[:8]!=b'\0asm\x01\0\0\0':raise ValueError('Expected a WebAssembly v1 module')
    chunks=[data[:8]];offset=8
    while offset<len(data):
        start=offset;kind=data[offset];offset+=1;size=0
        for shift in range(0,35,7):
            if offset>=len(data):raise ValueError('Truncated Wasm section length')
            byte=data[offset];offset+=1;size|=(byte&127)<<shift
            if byte<128:break
        else:raise ValueError('Invalid Wasm section length')
        end=offset+size
        if size>0xffffffff or end>len(data):raise ValueError('Invalid Wasm section extent')
        if kind!=0:chunks.append(data[start:end])
        offset=end
    return hashlib.sha256(b''.join(chunks)).hexdigest()


def audits_for(module,root=Path('artifacts/executable/library')):
    module=Path(module)
    if not module.exists():return []
    identity=execution_sha256(module);matches=[]
    for path in sorted(Path(root).glob('*/stress_audits/*.json')):
        audit=json.loads(path.read_text())
        candidate=audit.get('execution_sha256')
        if candidate is None:candidate=execution_sha256(path.parents[1]/'program.wasm')
        if candidate==identity:matches.append(audit)
    return matches
