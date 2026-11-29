"""Resolve direct calls to actual import or defined-function names without dropping operands."""
import json
from pathlib import Path
import re
import shutil
import subprocess
import wasmtime
from executable.wasm_byte_audit import uleb32
from export import read,sections,save

out=Path(__file__).resolve().parent
engine=wasmtime.Engine()
def normalized(record,target):
    module=Path(record["module"])
    data=module.read_bytes()
    compiled=wasmtime.Module(engine,data)
    names=[f"{item.module}.{item.name}" for item in compiled.imports if isinstance(item.type,wasmtime.FuncType)]
    dis=subprocess.check_output([shutil.which("llvm-objdump"),"-d",module],text=True)
    symbols={int(addr,16):name for addr,name in re.findall(r"^([0-9a-f]+) <([^>]+)>:$",dis,re.M)}
    _,start,end=next(s for s in sections(data) if s[0]==10)
    count,p=uleb32(data,start,end)
    for _ in range(count):
        n,b=uleb32(data,p,end)
        names.append(symbols[p])
        p=b+n
    assert p==end and len(set(names))==len(names)
    result=[]
    for line in (target/"instructions.txt").read_text().splitlines():
        tokens=line.partition("#")[0].split()
        if tokens[0]=="call":
            tokens[1]=names[int(tokens[1])]
        result.append(" ".join(tokens))
    (target/"resolved-instructions.txt").write_text("\n".join(result)+"\n")
    return result
rows=[]
for r in read(out/"results.json"):
    stats={}
    for mode in ("original","noinline"):
        records=[r["conditions"][m][mode] for m in ("audio","visual")]
        seqs=[normalized(record,out/str(r["seed"])/m/mode) for m,record in zip(("audio","visual"),records)]
        stats[mode]=dict(bytes_equal=records[0]["body_sha256"]==records[1]["body_sha256"],
                         named_instructions_equal=seqs[0]==seqs[1],
                         audio_bytes=records[0]["body_bytes"],visual_bytes=records[1]["body_bytes"],
                         audio_instructions=len(seqs[0]),visual_instructions=len(seqs[1]))
    rows.append(dict(seed=r["seed"],qualified=r["qualified"],conditions=stats))
save(out/"normalized-comparison.json",rows)
for mode in ("original","noinline"):
    values=[r["conditions"][mode] for r in rows]
    print(mode,sum(x["bytes_equal"] for x in values),sum(x["named_instructions_equal"] for x in values),
          [(min(x[k] for x in values),max(x[k] for x in values)) for k in ("audio_bytes","visual_bytes")])
