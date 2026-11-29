"""Guest receives no WASI or host I/O; callbacks copy only bounded media buffers."""

import json
import resource
import sys
import time
import wave
from pathlib import Path

import numpy as np
import wasmtime as wt

from executable.frame_store import FrameStore


class DeviceError(Exception):
    pass


def main(path):
    path = Path(path)
    req = json.loads(path.read_text())
    directory = path.parent
    limits = req['limits']
    resource.setrlimit(resource.RLIMIT_CPU, (5, 6))
    config = wt.Config()
    config.consume_fuel = True
    config.wasm_threads = False
    config.wasm_gc = False
    config.wasm_exceptions = False
    config.wasm_stack_switching = False
    config.wasm_relaxed_simd = False
    config.wasm_multi_memory = False
    config.max_wasm_stack = 512 * 1024
    config.cranelift_nan_canonicalization = True
    engine = wt.Engine(config)
    store = wt.Store(engine)
    store.set_limits(memory_size=limits['memory_bytes'], memories=1, instances=1, tables=1, table_elements=1024)
    store.set_fuel(limits['fuel'])
    linker = wt.Linker(engine)
    audio, frames, texts = [], [], []
    frame_store = FrameStore(directory)
    counts = {'output_bytes': 0, 'audio_samples': 0, 'frames': 0, 'text_bytes': 0, 'input_reads': 0, 'random_calls': 0}
    sample_rate = None
    simulated_ms = 0
    random_state = int(req['seed']) & 0xffffffff
    message = req['message'].encode('utf-8')
    if len(message) > 4096:
        raise DeviceError('Input message exceeds 4096 bytes')

    def bounded_read(caller, pointer, size):
        memory = caller.get('memory')
        if not isinstance(memory, wt.Memory) or pointer < 0 or size < 0 or pointer + size > memory.data_len(caller):
            raise DeviceError('Invalid linear-memory buffer')
        if counts['output_bytes'] + size > limits['output_bytes']:
            raise DeviceError('Output byte limit exceeded')
        counts['output_bytes'] += size
        return bytes(memory.read(caller, pointer, pointer + size))

    def input_read(caller, pointer, capacity):
        memory = caller.get('memory')
        if not isinstance(memory, wt.Memory) or pointer < 0 or capacity < 0 or pointer + capacity > memory.data_len(caller):
            raise DeviceError('Invalid input buffer')
        if capacity < len(message):
            raise DeviceError('Input buffer is too small')
        memory.write(caller, message, pointer)
        counts['input_reads'] += 1
        return len(message)

    def emit_pcm(caller, pointer, count, rate):
        nonlocal sample_rate
        if count < 0 or counts['audio_samples'] + count > limits['audio_samples'] or rate not in [8000, 16000]:
            raise DeviceError('Audio sample/rate limit exceeded')
        if sample_rate is not None and sample_rate != rate:
            raise DeviceError('Sample rate changed within one output stream')
        samples = np.frombuffer(bounded_read(caller, pointer, count * 4), dtype='<f4').copy()
        if not np.all(np.isfinite(samples)) or np.max(np.abs(samples), initial=0) > 1:
            raise DeviceError('PCM must be finite float32 inside [-1,1]')
        sample_rate = rate
        counts['audio_samples'] += count
        audio.append(samples)

    def emit_frame(caller, pointer, width, height, timestamp):
        if not 1 <= width <= limits['dimension'] or not 1 <= height <= limits['dimension']:
            raise DeviceError('Framebuffer dimension limit exceeded')
        if counts['frames'] >= limits['frames'] or not 0 <= timestamp <= limits['simulated_ms']:
            raise DeviceError('Frame/time limit exceeded')
        if frames and timestamp <= frames[-1]['timestamp_ms']:
            raise DeviceError('Frame timestamps must increase strictly')
        raw = bounded_read(caller, pointer, width * height * 4)
        name = f'frame-{len(frames):04d}.png'
        frame_store.save(name, raw, width, height)
        frames.append({'file': name, 'timestamp_ms': timestamp, 'width': width, 'height': height})
        counts['frames'] += 1

    def emit_text(caller, pointer, count):
        if count < 0 or counts['text_bytes'] + count > limits['text_bytes']:
            raise DeviceError('UTF-8 output limit exceeded')
        texts.append(bounded_read(caller, pointer, count).decode('utf-8', errors='strict'))
        counts['text_bytes'] += count

    def advance_time(ms):
        nonlocal simulated_ms
        if ms < 0 or simulated_ms + ms > limits['simulated_ms']:
            raise DeviceError('Simulated clock limit exceeded')
        simulated_ms += ms

    def random_u32():
        nonlocal random_state
        random_state = (1664525 * random_state + 1013904223) & 0xffffffff
        counts['random_calls'] += 1
        return random_state if random_state < 2**31 else random_state - 2**32

    i32 = wt.ValType.i32()
    signatures = {'input_read': ([i32, i32], [i32], input_read, True),
                  'emit_pcm': ([i32, i32, i32], [], emit_pcm, True),
                  'emit_frame': ([i32, i32, i32, i32], [], emit_frame, True),
                  'emit_text': ([i32, i32], [], emit_text, True),
                  'clock_ms': ([], [i32], lambda: simulated_ms, False),
                  'advance_time': ([i32], [], advance_time, False),
                  'random_u32': ([], [i32], random_u32, False)}
    for name, (args, results, callback, caller) in signatures.items():
        linker.define_func('env', name, wt.FuncType(args, results), callback, access_caller=caller)
    started = time.perf_counter()
    stage = 'validation'
    try:
        binary = Path(req['module']).read_bytes()
        module = wt.Module(engine, binary)
        for item in module.imports:
            if item.module != 'env' or item.name not in signatures or not isinstance(item.type, wt.FuncType):
                raise DeviceError(f'Import not permitted: {item.module}.{item.name}')
        stage = 'instantiation'
        instance = linker.instantiate(store, module)
        exports = instance.exports(store)
        if not isinstance(exports.get('memory'), wt.Memory) or not isinstance(exports.get('run'), wt.Func):
            raise DeviceError('Export memory and a zero-argument run function')
        ty = exports['run'].type(store)
        if len(ty.params) or len(ty.results):
            raise DeviceError('run must have type () -> ()')
        stage = 'execution'
        exports['run'](store)
        result = {'ok': True}
    except Exception as error:
        result = {'ok': False, 'stage': stage, 'error': str(error)[:2000], 'error_type': type(error).__name__}
    if audio:
        samples = np.concatenate(audio)
        (directory / 'audio.f32').write_bytes(samples.astype('<f4').tobytes())
        with wave.open(str(directory / 'audio.wav'), 'wb') as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(sample_rate)
            out.writeframes((samples * 32767).astype('<i2').tobytes())
    (directory / 'text.txt').write_text(''.join(texts))
    (directory / 'frames.json').write_text(json.dumps(frames, indent=2) + '\n')
    result.update({'fuel_used': limits['fuel'] - store.get_fuel(), 'fuel_limit': limits['fuel'],
                   'sample_rate': sample_rate, 'counts': counts, 'simulated_ms': simulated_ms,
                   'execution_seconds_including_validation': time.perf_counter() - started})
    (directory / 'execution.json').write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main(sys.argv[1])
