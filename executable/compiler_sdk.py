"""Standard numerical C SDK, statically linked into capability-restricted Wasm.

No host math/media callbacks. The SDK consists of declarations and the Zig
WASI libc/libm implementation; forbidden WASI imports still fail execution.
"""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

from executable.compiler import compile_program as freestanding_compile
from executable.prompts import SYSTEM
from executable.source_policy import normalized_source
from executable.process import run_bounded

HEADERS={'math.h','stdlib.h','string.h','stdint.h','stddef.h','stdbool.h','limits.h','float.h','ctype.h','stdio.h'}
STANDARD_HEADERS=''.join('#include <'+name+'>\n' for name in sorted(HEADERS-{'stdio.h'}))
ABI='\n'.join(line for line in SYSTEM.splitlines() if line.startswith('__attribute__'))+'\n'


def validate(source):
    normalized=normalized_source(source)
    if re.search(r'\b(?:asm|__asm|__asm__|__has_include|__has_embed)\b|##|%:|\?\?=',normalized):
        raise ValueError('Inline assembler, token pasting and alternate directives are forbidden')
    for line in normalized.splitlines():
        if not line.lstrip().startswith('#'):continue
        if re.match(r'^\s*#\s*define\s',line):continue
        include=re.fullmatch(r'\s*#\s*include\s*<([a-z0-9_.]+)>\s*',line)
        if not include or include[1] not in HEADERS:
            raise ValueError('Only #define and literal allowlisted standard numerical C headers are permitted')


def compile_program(source,language,directory,standard_headers=False):
    if language!='c':return freestanding_compile(source,language,directory)
    directory=Path(directory).resolve();directory.mkdir(parents=True,exist_ok=True)
    path=directory/'program.c';path.write_text(source);(directory/'device_abi.h').write_text((STANDARD_HEADERS if standard_headers else '')+ABI)
    result={'ok':False,'language':language,'profile':'standard-c-sdk-v2' if standard_headers else 'standard-c-sdk-v1','commands':[],'processes':[],'diagnostics':''}
    started=time.perf_counter()
    try:
        if len(source.encode())>65536:raise ValueError('Source exceeds 64 KiB')
        validate(source)
        common=[sys.executable,'-m','ziglang','cc','-target','wasm32-wasi','-O2','-include',str(directory/'device_abi.h')]
        commands=[common+['-S',str(path),'-o',str(directory/'program.s')],
                  common+['-S','-emit-llvm',str(path),'-o',str(directory/'program.ll')],
                  common+['-c',str(path),'-o',str(directory/'program.o')],
                  common+['-mexec-model=reactor','-Wl,--no-entry','-Wl,--export=run','-Wl,--export-memory',
                          '-Wl,--initial-memory=2097152','-Wl,--max-memory=8388608','-Wl,-z,stack-size=1048576',
                          str(path),'-o',str(directory/'program.wasm')]]
        environment={'PATH':'/usr/bin:/bin','TMPDIR':str(directory),
            'ZIG_GLOBAL_CACHE_DIR':str(Path('artifacts/executable/compiler-cache').resolve()),
            'ZIG_LOCAL_CACHE_DIR':str(directory/'zig-local')}
        for index,command in enumerate(commands):
            process=run_bounded(command,directory,environment,index,timeout=30)
            result['commands'].append(command);result['diagnostics']+=process['stderr'][-4000:]
            result['processes'].append({k:v for k,v in process.items() if k!='stderr'})
            if process['timed_out']:raise ValueError('C SDK compilation exceeded its process-tree deadline')
            if process['returncode']:raise ValueError('C SDK compilation failed')
        result['ok']=True;result['wasm_bytes']=(directory/'program.wasm').stat().st_size
    except Exception as error:result['error']=str(error)
    result['compile_seconds']=time.perf_counter()-started
    (directory/'compilation.json').write_text(json.dumps(result,indent=2)+'\n')
    return result


def initial(spec,library=None):
    from executable.prompts import initial as original
    chat=original(spec,library)
    interface='''Write one complete fenced C program defining void run(void). Standard numerical C headers math.h, stdlib.h, string.h, stdint.h, stddef.h, stdbool.h, limits.h, float.h, ctype.h, stdio.h are available. Their code is compiled into the Wasm module, not a host tool. Use sin/cos or ordinary C arithmetic as useful. No host I/O: printf/files cannot be used. Use only the env output functions. Device declarations below are automatically included by the compiler; do not implement the device functions. All computational behavior must be in your program. No implementation or signal routine is supplied by the SDK.\n'''
    # Include full limits and interface in the user message as well: instruction placement
    # is an explicitly different prompt/SDK condition from the original freestanding run.
    tail=SYSTEM[SYSTEM.index('input_read returns'):]
    chat[0]['content']=interface+ABI+tail
    chat[1]['content']+='\nCOMPILATION INTERFACE:\n'+interface+ABI+tail
    return chat


def compile_program_v2(source,language,directory):
    return compile_program(source,language,directory,standard_headers=True)
