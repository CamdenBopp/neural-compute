"""Use compiler relocation records to distinguish linked addresses from numerical constants."""
from pathlib import Path
import json
import re
import shutil
import subprocess
from export import read,save
from executable.wasm_byte_audit import uleb32,digest

out=Path(__file__).resolve().parent
def representation(folder):
    object_file=folder/"recompiled/program.o"
    dis=subprocess.check_output([shutil.which("llvm-objdump"),"-dr","--disassemble-symbols=run",object_file],text=True)
    code=[]
    reloc={}
    for line in dis.splitlines():
        ins=re.fullmatch(r"\s*([0-9a-f]+): ((?:[0-9a-f]{2} )+)\s*(\S.*)",line)
        entry=re.fullmatch(r"\s*([0-9a-f]+):\s+(R_WASM_\w+)\s+(\S+)\s*",line)
        if ins:
            code.append(ins[3].partition("#")[0].split())
            start=int(ins[1],16)
            size=len(bytes.fromhex(ins[2]))
        elif entry:
            assert start<int(entry[1],16)<start+size and len(code)-1 not in reloc
            reloc[len(code)-1]=(entry[2],entry[3])
    linked=[s.partition("#")[0].split() for s in (folder/"noinline/instructions.txt").read_text().splitlines()]
    opcodes={"R_WASM_GLOBAL_INDEX_LEB":{"global.get","global.set"},
             "R_WASM_FUNCTION_INDEX_LEB":{"call"},"R_WASM_MEMORY_ADDR_SLEB":{"i32.const"}}
    globals_ir=(folder/"recompiled/program.ll").read_text()
    tables={}
    for i,(a,b) in enumerate(zip(code,linked,strict=True)):
        if i not in reloc:
            assert a==b
            continue
        kind,symbol=reloc[i]
        assert a[0]==b[0] and a[0] in opcodes[kind] and len(a)==len(b)==2
        if kind=="R_WASM_MEMORY_ADDR_SLEB":
            assert symbol.endswith("+0") and symbol.startswith(".Lswitch.table.run")
            name=symbol[2:-2]
            match=re.search(r"^@"+re.escape(name)+r" = private unnamed_addr constant (.+)$",globals_ir,re.M)
            assert match
            tables[symbol]=match[1]
        code[i]=[a[0],kind,symbol]
    body=(folder/"noinline/run.body").read_bytes()
    groups,p=uleb32(body,0)
    for _ in range(groups):
        _,p=uleb32(body,p)
        p+=1
    doc=dict(locals_hex=body[:p].hex(),instructions=code,referenced_tables=tables)
    save(folder/"noinline/symbolic-body.json",doc)
    return digest(json.dumps(doc,sort_keys=True).encode())
rows=[]
for r in read(out/"results.json"):
    signatures=[representation(out/str(r["seed"])/m) for m in ("audio","visual")]
    rows.append(dict(seed=r["seed"],audio=signatures[0],visual=signatures[1],equal=signatures[0]==signatures[1]))
save(out/"relocation-comparison.json",rows)
print("Matching pairs",sum(r["equal"] for r in rows),"of",len(rows),"; distinct audio forms",len({r["audio"] for r in rows}))
