"""Extract verified run-body targets and quantify backend contamination across paired builds."""
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
from executable.controller_transfer import sha
from executable.runtime import execute
from executable.topology_transfer import compile_candidate
from executable.topology_verifier import verify
from executable.wasm_byte_audit import uleb32,views

out=Path(__file__).resolve().parent
study=out.parent
def read(p):
    return json.loads(p.read_text())
def save(p,v):
    with p.open("x") as f:
        json.dump(v,f,indent=2)
        f.write("\n")
def sections(data):
    pos=8
    while pos<len(data):
        section=data[pos]
        n,start=uleb32(data,pos+1)
        yield section,start,start+n
        pos=start+n

def export(directory,target):
    target.mkdir(parents=True)
    path=directory/"program.wasm"
    data=path.read_bytes()
    fingerprints=views(data)
    dis=subprocess.check_output([shutil.which("llvm-objdump"),"-d","--disassemble-symbols=run",path],text=True)
    offset=int(re.search(r"^([0-9a-f]+) <run>:$",dis,re.M)[1],16)
    _,start,end=next(section for section in sections(data) if section[0]==10)
    count,p=uleb32(data,start,end)
    body=None
    for _ in range(count):
        n,begin=uleb32(data,p,end)
        if offset==p:
            body=data[begin:begin+n]
            body_offset=begin
        p=begin+n
    assert p==end and body is not None and body[-1]==11
    ngroups,cursor=uleb32(body,0)
    for _ in range(ngroups):
        _,cursor=uleb32(body,cursor)
        cursor+=1  # Numeric local type in these C modules.
    tokens=[]
    for line in dis.splitlines():
        fields=re.fullmatch(r"\s*([a-f0-9]+): ((?:[0-9a-f]{2} )+)\s*(\S.*)",line)
        if fields:
            addr=int(fields[1],16)
            raw=bytes.fromhex(fields[2])
            assert addr==body_offset+cursor and body[cursor:cursor+len(raw)]==raw
            cursor+=len(raw)
            tokens.append(fields[3].strip())
    assert cursor==len(body)
    (target/"run.body").write_bytes(body)
    assert data[:body_offset]+(target/"run.body").read_bytes()+data[body_offset+len(body):]==data
    (target/"instructions.txt").write_text("\n".join(tokens)+"\n")
    asm=(directory/"program.s").read_bytes()
    ir=(directory/"program.ll").read_text()
    (target/"run.s").write_bytes(re.search(rb"^run:.*?^\s*end_function[^\n]*",asm,re.M|re.S)[0]+b"\n")
    (target/"run.ll").write_text(re.search(r"^define [^\n]*@run\([^\n]*\{\n.*?^\}",ir,re.M|re.S)[0]+"\n")
    return dict(module=str(path),module_sha256=fingerprints["raw_sha256"],core_bytes=fingerprints["core_sections_bytes"],
                module_bytes=len(data),body_offset=body_offset,body_bytes=len(body),body_sha256=sha(target/"run.body"),
                instructions=len(tokens),source=str(directory/"candidate.c"),source_sha256=sha(directory/"candidate.c"),
                backend_sha256=sha(directory/"linked-function.c"))

def media(folder):
    files=sorted(p for p in folder.iterdir() if p.suffix==".png" or p.name in ("frames.json","audio.f32","text.txt"))
    return {p.name:sha(p) for p in files}

def main():
    plan=read(study/"plan.json")
    audited=read(study/"audit.json")["details"]
    rows=[]
    for j,r in zip(plan["jobs"],audited,strict=True):
        spec=j["spec"]
        seed=spec["seed"]
        assert seed==r["seed"]
        per_case={}
        for modality in ("audio","visual"):
            audio=study/j["split"]/str(seed)/"attempt-0"
            directory=audio if modality=="audio" else study/"portable-source"/str(seed)
            case=out/str(seed)/modality
            per_case[modality]={"original":export(directory,case/"original")}
            controller=(directory/"candidate.c").read_text()
            assert sha(directory/"candidate.c")==sha(audio/"candidate.c")
            backend=(directory/"linked-function.c").read_text()
            modified,n=re.subn(r"^int (nc_bit_pulse|nc_finish_sequence)\(",r"__attribute__((noinline)) int \1(",backend,flags=re.M)
            assert n==2
            new=case/"recompiled"
            actual=dict(spec,modality=modality)
            assert compile_candidate(controller,"c",new,actual,modified)["ok"]
            per_case[modality]["noinline"]=export(new,case/"noinline")
            probe=new/"development-0"
            result=execute(new/"program.wasm",j["dev"][0],probe,seed=seed)
            verdict=verify(probe,actual,j["dev"][0],result)
            save(probe/"verification.json",verdict)
            old=directory/"development-0"
            assert result["ok"] and verdict==read(old/"verification.json") and media(probe)==media(old)
            per_case[modality]["probe"]=dict(message=j["dev"][0],passed=verdict["passed"],
                                            media_matches=True,media_files=len(media(probe)))
        rows.append(dict(seed=seed,split=j["split"],qualified=r["qualified"],conditions=per_case))
    save(out/"results.json",rows)

if __name__=="__main__":
    main()
