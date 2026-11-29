"""Aligned ARM64/IR views with a numerical-demonstration ambiguity control."""
import argparse
import ctypes
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import struct
import subprocess
import tarfile
import numpy as np

SUPPORT=[0,8,16,24]
QUERIES=list(range(1,32,2))

def oracle(a,b,c,x):return a*x+b+c*(x&1)

def source(a,b,c,variant):
    if variant=='expression':body=f'return {a}*x+({b})+({c})*(x&1);'
    elif variant=='branch':body=f'int32_t y={a}*x+({b}); if(x%2!=0) y+=({c}); return y;'
    else:raise ValueError('Unknown source variant')
    return '#include <stdint.h>\n__attribute__((noinline,used,visibility("default"))) int32_t compute(int32_t x) {'+body+'}\n'

def text_bytes(data):
    if len(data)<32:raise ValueError('Truncated Mach-O')
    header=struct.unpack_from('<IiiIIIII',data)
    if header[0]!=0xfeedfacf or header[1]!=0x100000c:raise ValueError('Require little-endian ARM64 Mach-O')
    offset=32;found=[]
    for _ in range(header[4]):
        cmd,size=struct.unpack_from('<II',data,offset)
        if size<8 or offset+size>len(data):raise ValueError('Invalid load-command bounds')
        if cmd==0x19:
            count=struct.unpack_from('<I',data,offset+64)[0]
            for index in range(count):
                start=offset+72+80*index
                if start+80>offset+size:raise ValueError('Invalid section bounds')
                name=data[start:start+16].split(b'\0')[0]
                if name==b'__text':
                    length=struct.unpack_from('<Q',data,start+40)[0]
                    position=struct.unpack_from('<I',data,start+48)[0]
                    relocations=struct.unpack_from('<I',data,start+60)[0]
                    if relocations or position+length>len(data):raise ValueError('Unsupported text relocations or bounds')
                    found.append(data[position:position+length])
        offset+=size
    if len(found)!=1 or not found[0] or len(found[0])%4:raise ValueError('Require one nonempty instruction section')
    return found[0]

def decoded(text,code):
    instructions=[]
    for line in text.splitlines():
        match=re.match(r'^\s*([0-9a-f]+):\s+([0-9a-f]{8})\s+(\S+)(?:\s+(.*))?$',line)
        if not match:continue
        offset=int(match[1],16);word=int(match[2],16)
        if offset!=4*len(instructions) or code[offset:offset+4]!=struct.pack('<I',word):
            raise ValueError('Disassembly/raw bytes disagree')
        operands=(match[4] or '').split(';')[0].strip()
        # Object-symbol annotations are irrelevant to an instruction view.
        operands=re.sub(r'\s*<[^>]+>','',operands)
        instructions.append({'offset':offset,'mnemonic':match[3],'operands':operands})
    if len(instructions)*4!=len(code):raise ValueError('Incomplete disassembly')
    return instructions

def normalize_operands(instructions):
    registers={};rows=[]
    def rename(match):
        width,index=match[1],int(match[2])
        if index==0:return width+'_arg0'
        if index in [29,30]:return width+('_fp' if index==29 else '_lr')
        if index not in registers:registers[index]=len(registers)
        return width+'_r'+str(registers[index])
    for row in instructions:
        operands=re.sub(r'\b([wx])(\d+)\b',rename,row['operands'])
        if row['mnemonic']=='b' or row['mnemonic'].startswith('b.') or row['mnemonic'] in ['cbz','cbnz','tbz','tbnz']:
            operands=re.sub(r'0x([0-9a-f]+)\s*$',lambda m:'@instruction_'+str(int(m[1],16)//4),operands)
        rows.append({'mnemonic':row['mnemonic'],'operands':operands})
    return {'instructions':rows,'scope':'Syntactic register/branch-target normalization with argument/frame/link roles and widths retained. This is not normalized instruction semantics or an emulator.'}

def ir_views(text):
    match=re.search(r'^define[^\n]*@compute\(([^\n]*)\)[^\n]*\{\n(.*?)^\}',text,re.M|re.S)
    if not match:raise ValueError('Missing compute definition')
    args=re.findall(r'%[\w$.-]+',match[1]);body=[];names={};nodes=[];definitions={};blocks={};current='entry'
    def name(raw):
        if raw not in names:names[raw]='%v'+str(len(names))
        return names[raw]
    for arg in args:
        definitions[arg]=len(nodes);nodes.append({'id':len(nodes),'kind':'argument','text':name(arg)})
    blocks[current]=len(nodes);nodes.append({'id':len(nodes),'kind':'block','text':'entry'})
    pending=[]
    for raw in match[2].splitlines():
        line=raw.split(';')[0].strip()
        if not line:continue
        label=re.match(r'^([\w$.-]+):$',line)
        if label:
            current='%'+label[1];blocks[current]=len(nodes)
            normalized=name(current)+':'
            nodes.append({'id':len(nodes),'kind':'block','text':normalized});body.append(normalized);continue
        assignment=re.match(r'^(%[\w$.-]+)\s*=\s*(.*)$',line)
        expression=assignment[2] if assignment else line;opcode=expression.split()[0]
        normalized=re.sub(r'%[\w$.-]+',lambda m:name(m[0]),line)
        node_id=len(nodes)
        if assignment:definitions[assignment[1]]=node_id
        nodes.append({'id':node_id,'kind':'instruction','opcode':opcode,'text':normalized})
        pending.append((node_id,current,re.findall(r'%[\w$.-]+',expression),opcode));body.append(normalized)
    edges=[];last_memory=None
    for node_id,block,uses,opcode in pending:
        edges.append({'from':blocks[block],'to':node_id,'kind':'block_membership'})
        for use in uses:
            if use in definitions:edges.append({'from':definitions[use],'to':node_id,'kind':'ssa_use'})
            elif use in blocks:edges.append({'from':node_id,'to':blocks[use],'kind':'block_reference'})
            else:raise ValueError('Unresolved IR reference: '+use)
        if opcode in ['alloca','load','store']:
            if last_memory is not None:edges.append({'from':last_memory,'to':node_id,'kind':'conservative_memory_order'})
            last_memory=node_id
    return {'instructions':body,'arguments':[name(a) for a in args]}, {'nodes':nodes,'edges':edges,
            'scope':'LLVM SSA def-use/block references with conservative textual memory-order edges. Not a complete alias/control-dependence analysis, canonical semantic graph or equivalence proof.'}

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def save(path,value):Path(path).write_text(json.dumps(value,indent=2)+'\n')

def prepare(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    pairs=[(a,b) for a in range(1,7) for b in [-2,1,3]]
    held={pairs[int(i)] for i in np.random.default_rng(67291).permutation(len(pairs))[-6:]}
    families=[{'id':f'family-{i:02d}','a':a,'b':b,'split':'test' if (a,b) in held else 'train'} for i,(a,b) in enumerate(pairs)]
    plan={'registered_utc':datetime.now(timezone.utc).isoformat(),'families':families,'parity_coefficients':[-7,0,5],
          'variants':['expression','branch'],'optimization_levels':['O0','O2','Oz'],'support_inputs':SUPPORT,'query_inputs':QUERIES,
          'source_sha256':{str(p):sha(p) for p in Path('representation_controls').glob('*.py')},
          'hypothesis':'Does executable representation supply query-relevant information absent from identical even-input demonstrations, and can that information survive source/optimization variation?',
          'scope':'Dataset and native-execution floor, not a neural result. Each family has three functions identical on all support examples but distinct on every odd query. Group the entire(a,b)family, all c values, source variants and optimization levels into one split. Identical function symbol and no source paths in model-facing views.',
          'limitations':'Bounded int32 parity-augmented affine grammar, nonnegative inputs0..31, fixed compiler/architecture. Finite native/oracle agreement is not equivalence proof outside this domain. Operand normalization is syntactic; graph is SSA plus conservative memory order, not full machine semantics. No emulator or new execution-state trace is supplied. Existing implementations are not incorporated; installed Apple Clang/LLVM tools are invoked.'}
    save(root/'plan.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for name in plan['source_sha256']:archive.add(name,arcname=name)
    print(json.dumps({'semantic_functions':54,'builds':324,'families':18}),flush=True)

def command(args,directory,index):
    result=subprocess.run(args,capture_output=True,text=True,timeout=30)
    save(directory/f'command-{index}.json',{'argv':args,'returncode':result.returncode,'stdout':result.stdout,'stderr':result.stderr})
    if result.returncode:raise RuntimeError('Compiler/tool command failed; original diagnostics preserved')
    return result.stdout

def run(root):
    root=Path(root);plan=json.loads((root/'plan.json').read_text())
    for name,digest in plan['source_sha256'].items():
        if sha(name)!=digest:raise ValueError('Registered builder changed')
    command(['xcrun','clang','--version'],root,'compiler');rows=[]
    for family in plan['families']:
        for c in plan['parity_coefficients']:
            for variant in plan['variants']:
                for level in plan['optimization_levels']:
                    identity=f"{family['id']}-c{c}-{variant}-{level}";directory=root/identity;directory.mkdir(exist_ok=False)
                    save(root/'status.json',{'state':'building','current':identity,'completed':len(rows)})
                    path=directory/'program.c';path.write_text(source(family['a'],family['b'],c,variant))
                    flags=['xcrun','clang','-std=c11','-arch','arm64','-'+level,'-fno-stack-protector','-fno-builtin']
                    command(flags+['-c',str(path),'-o',str(directory/'program.o')],directory,0)
                    command(flags+['-S','-emit-llvm',str(path),'-o',str(directory/'program.ll')],directory,1)
                    command(flags+['-dynamiclib',str(path),'-o',str(directory/'program.dylib')],directory,2)
                    disassembly=command(['xcrun','llvm-objdump','--disassemble',str(directory/'program.o')],directory,3)
                    (directory/'disassembly.txt').write_text(disassembly)
                    code=text_bytes((directory/'program.o').read_bytes());instructions=decoded(disassembly,code)
                    ir,graph=ir_views((directory/'program.ll').read_text())
                    library=ctypes.CDLL(str((directory/'program.dylib').resolve()));function=library.compute
                    function.argtypes=[ctypes.c_int32];function.restype=ctypes.c_int32
                    assert ctypes.string_at(ctypes.cast(function,ctypes.c_void_p).value,len(code))==code
                    outputs=[function(x) for x in range(32)]
                    assert outputs==[oracle(family['a'],family['b'],c,x) for x in range(32)]
                    views={'machine_code_hex':code.hex(),'decoded_instructions':instructions,
                           'normalized_operands':normalize_operands(instructions),'llvm_ir':ir,'data_flow':graph}
                    save(directory/'views.json',views)
                    rows.append({'id':identity,'semantic_id':family['id']+f'-c{c}','family':family,'c':c,'variant':variant,'optimization':level,
                                 'inputs':list(range(32)),'outputs':outputs,'views_sha256':sha(directory/'views.json'),
                                 'machine_code_sha256':hashlib.sha256(code).hexdigest(),'instruction_count':len(instructions)})
    save(root/'corpus.json',{'complete':True,'rows':rows,'native_input_checks':len(rows)*32,
                            'native_loaded_bytes_match_object_text':True,'scope':plan['scope'],'limitations':plan['limitations']})
    save(root/'status.json',{'state':'complete','builds':len(rows)})
    print(json.dumps({'builds':len(rows),'native_input_checks':len(rows)*32}),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','run']);parser.add_argument('--root',type=Path,required=True)
    args=parser.parse_args()
    try:{'prepare':prepare,'run':run}[args.action](args.root)
    except Exception as error:
        if args.action=='run' and args.root.exists():
            save(args.root/'status.json',{'state':'stopped_for_inspection','error':type(error).__name__+': '+str(error),
                                          'scope':'Preserve partial builds and diagnostics; no automatic retry.'})
        raise
