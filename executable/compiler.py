"""Compile freestanding generated C or WAT and retain aligned representations."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import wasmtime
from executable.source_policy import normalized_source
from executable.process import run_bounded


CLANG = '/usr/bin/clang'
LINKER = [sys.executable, '-m', 'ziglang', 'cc', '-target', 'wasm32-freestanding', '-nostdlib']


def compile_program(source, language, directory):
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / ('program.c' if language == 'c' else 'program.wat')
    path.write_text(source)
    result = {'ok': False, 'language': language, 'commands': [], 'processes': [], 'diagnostics': ''}
    try:
        if len(source.encode()) > 65536:
            raise ValueError('Generated source exceeds 64 KiB')
        if language == 'wat':
            binary = wasmtime.wat2wasm(source)
            (directory / 'program.wasm').write_bytes(binary)
        elif language == 'c':
            # Compilation must not use guest-controlled includes or assembler
            # directives to read arbitrary host files. No shell is involved.
            normalized = normalized_source(source)
            for line in normalized.splitlines():
                if line.lstrip().startswith('#') and not re.match(r'^\s*#\s*define\s', line):
                    raise ValueError('Freestanding source allows #define only; no includes or other directives')
            if re.search(r'\b(?:asm|__asm|__asm__|__has_include|__has_embed)\b|##|%:|\?\?=', normalized):
                raise ValueError('Inline assembler, token pasting and alternate directives are not supported')
            common = [CLANG, '--target=wasm32', '-O2', '-nostdinc', '-nostdlib', '-ffreestanding', '-fno-builtin']
            commands = [common + ['-S', str(path), '-o', str(directory / 'program.s')],
                        common + ['-S', '-emit-llvm', str(path), '-o', str(directory / 'program.ll')],
                        common + ['-c', str(path), '-o', str(directory / 'program.o')],
                        LINKER + ['-Wl,--no-entry', '-Wl,--export=run', '-Wl,--export-memory', '-Wl,--initial-memory=2097152',
                         '-Wl,--max-memory=8388608', '-Wl,-z,stack-size=262144',
                         str(directory / 'program.o'), '-o', str(directory / 'program.wasm')]]
            environment = {'PATH': '/usr/bin:/bin:/opt/local/bin', 'TMPDIR': str(directory), 'ZIG_GLOBAL_CACHE_DIR': str(directory / 'zig-cache'), 'ZIG_LOCAL_CACHE_DIR': str(directory / 'zig-local')}
            for index,command in enumerate(commands):
                process=run_bounded(command,directory,environment,index,timeout=10)
                result['commands'].append(command)
                result['diagnostics']+=process['stderr'][-4000:]
                result['processes'].append({k:v for k,v in process.items() if k!='stderr'})
                if process['timed_out']:raise ValueError('C compiler process-tree deadline exceeded')
                if process['returncode']:raise ValueError('C compilation failed')
        else:
            raise ValueError('Generate C or WebAssembly text')
        result['ok'] = True
        result['wasm_bytes'] = (directory / 'program.wasm').stat().st_size
    except Exception as error:
        result['error'] = str(error)
    (directory / 'compilation.json').write_text(json.dumps(result, indent=2) + '\n')
    return result
