"""Compile bounded C functions, verify ARM64 execution, and collect traces."""

import argparse
import ctypes
import gzip
import hashlib
import json
import platform
import subprocess
from pathlib import Path

import capstone
import numpy as np
import unicorn
from unicorn import arm64_const as registers


def trace(code, values):
    base, end, stack = 0x100000, 0x101000, 0x200000
    emulator = unicorn.Uc(unicorn.UC_ARCH_ARM64, unicorn.UC_MODE_ARM)
    emulator.mem_map(base, 0x1000)
    emulator.mem_map(stack, 0x4000)
    emulator.mem_write(base, code)
    cpu_registers = [getattr(registers, f'UC_ARM64_REG_X{i}') for i in range(29)]
    cpu_registers += [registers.UC_ARM64_REG_FP, registers.UC_ARM64_REG_LR]
    current = []

    def hook(uc, address, size, data):
        current.append({
            'pc_offset': address - base,
            'x0_to_x15': [uc.reg_read(r) for r in cpu_registers[:16]],
            'sp': uc.reg_read(registers.UC_ARM64_REG_SP),
            'nzcv': uc.reg_read(registers.UC_ARM64_REG_NZCV),
        })

    emulator.hook_add(unicorn.UC_HOOK_CODE, hook)
    traces = []
    for value in values:
        for r in cpu_registers:
            emulator.reg_write(r, 0)
        emulator.reg_write(registers.UC_ARM64_REG_X0, value)
        emulator.reg_write(registers.UC_ARM64_REG_LR, end)
        emulator.reg_write(registers.UC_ARM64_REG_SP, stack + 0x3000)
        emulator.reg_write(registers.UC_ARM64_REG_NZCV, 0)
        current.clear()
        emulator.emu_start(base, end, count=128)
        if emulator.reg_read(registers.UC_ARM64_REG_PC) != end:
            raise RuntimeError('Program did not return within instruction budget')
        result = ctypes.c_int32(emulator.reg_read(registers.UC_ARM64_REG_X0)).value
        traces.append({'input': value, 'output': result, 'states_before_instructions': list(current),
                       'final_x0_to_x15': [emulator.reg_read(r) for r in cpu_registers[:16]]})
    return traces


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, default=Path(__file__).parent / 'artifacts/machine-code')
    args = parser.parse_args()
    if platform.system() != 'Darwin' or platform.machine() != 'arm64':
        parser.error('Native corpus generation requires an Apple Silicon Mac')
    args.output.mkdir(parents=True, exist_ok=True)
    records = []
    for power in [1, 2]:
        for a in range(1, 7):
            for b in range(-4, 5):
                expression = f'{a} * x' + (' * x' if power == 2 else '') + f' + ({b})'
                name = f'program{len(records):03d}'
                source = f'__attribute__((noinline, used)) int32_t {name}(int32_t x) {{ return {expression}; }}'
                records.append({'name': name, 'power': power, 'a': a, 'b': b, 'source': source})
    source_path = args.output / 'programs.c'
    source_path.write_text('#include <stdint.h>\n' + '\n'.join(r['source'] for r in records) + '\n')
    library_path = args.output / 'programs.dylib'
    flags = ['-std=c11', '-O2', '-dynamiclib', '-arch', 'arm64', '-fno-stack-protector']
    command = ['xcrun', 'clang', *flags, str(source_path), '-o', str(library_path)]
    subprocess.run(command, check=True, capture_output=True, text=True)
    library = ctypes.CDLL(str(library_path.resolve()))
    disassembler = capstone.Cs(capstone.CS_ARCH_ARM64, capstone.CS_MODE_LITTLE_ENDIAN)
    groups = [(a, b) for a in range(1, 7) for b in range(-4, 5)]
    held_out = {groups[i] for i in np.random.default_rng(1729).permutation(len(groups))[-12:]}
    instructions_verified = 0
    with gzip.open(args.output / 'execution-traces.jsonl.gz', 'wt') as output:
        for record in records:
            function = getattr(library, record['name'])
            function.argtypes, function.restype = [ctypes.c_int32], ctypes.c_int32
            pointer = ctypes.cast(function, ctypes.c_void_p).value
            instructions = []
            size = 0
            for instruction in disassembler.disasm(ctypes.string_at(pointer, 128), 0):
                instructions.append({'offset': instruction.address, 'mnemonic': instruction.mnemonic, 'operands': instruction.op_str})
                size += instruction.size
                if instruction.mnemonic == 'ret':
                    break
            if not instructions or instructions[-1]['mnemonic'] != 'ret' or size > 64:
                raise RuntimeError(f'Unsupported function shape: {record["name"]}')
            code = ctypes.string_at(pointer, size)
            if any(i['mnemonic'].startswith(('b.', 'bl', 'adr')) for i in instructions):
                raise RuntimeError('Corpus functions must contain no address-dependent instructions')
            trajectories = trace(code, list(range(32)))
            native = [function(x) for x in range(32)]
            analytical = [record['a'] * x ** record['power'] + record['b'] for x in range(32)]
            if native != analytical or native != [t['output'] for t in trajectories]:
                raise RuntimeError(f'Native/emulated/analytic mismatch: {record["name"]}')
            for trajectory in trajectories:
                instructions_verified += len(trajectory['states_before_instructions'])
                output.write(json.dumps({'program': record['name'], **trajectory}) + '\n')
            record.update({'machine_code_hex': code.hex(), 'instructions': instructions,
                           'inputs': list(range(32)), 'outputs': native,
                           'split': 'test' if (record['a'], record['b']) in held_out else 'train'})
    report = {
        'experiment': 'arm64_integer_function_corpus',
        'compiler': subprocess.run(['xcrun', 'clang', '--version'], check=True, capture_output=True, text=True).stdout,
        'compiler_flags': flags, 'capstone_version': capstone.__version__, 'unicorn_version': unicorn.__version__,
        'source_sha256': hashlib.sha256(source_path.read_bytes()).hexdigest(),
        'library_sha256': hashlib.sha256(library_path.read_bytes()).hexdigest(),
        'programs': records, 'verified_program_input_pairs': len(records) * 32,
        'traced_instructions': instructions_verified, 'all_native_emulator_oracle_agree': True,
        'split_rule': 'Hold out 12 of 54 coefficient pairs, grouped across both powers; RNG seed 1729. 84 training programs, 24 test programs.',
        'limits': 'Straight-line bounded int32 affine and quadratic functions only. Traces contain pre-instruction integer state x0..x15, SP and NZCV, plus final integer state. No arbitrary binary emulation or floating-point trace coverage.',
    }
    (args.output / 'corpus.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({key: report[key] for key in ['verified_program_input_pairs', 'traced_instructions', 'all_native_emulator_oracle_agree']}, indent=2))


if __name__ == '__main__':
    main()
