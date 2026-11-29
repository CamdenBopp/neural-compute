"""Bounded WebAssembly execution through a capability-free worker process."""

import json
import hashlib
import os
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from pathlib import Path


@dataclass(frozen=True)
class Limits:
    memory_bytes: int = 8 * 1024 * 1024
    fuel: int = 30_000_000
    output_bytes: int = 4 * 1024 * 1024
    audio_samples: int = 160_000
    frames: int = 512
    dimension: int = 256
    text_bytes: int = 16_384
    simulated_ms: int = 15_000
    worker_timeout_seconds: float = 8
    module_bytes: int = 2 * 1024 * 1024


def execute(module_path, message, directory, seed=0, limits=None):
    directory = Path(directory).resolve()
    directory.mkdir(parents=True, exist_ok=True)
    limits = limits or Limits()
    module_path = Path(module_path).resolve()
    request = {'module': str(module_path), 'message': message, 'seed': seed, 'limits': asdict(limits)}
    (directory / 'request.json').write_text(json.dumps(request, indent=2) + '\n')
    root = Path(__file__).resolve().parents[1]
    started = time.perf_counter()
    environment = {'PATH': os.environ.get('PATH', ''), 'PYTHONPATH': str(root),
                   'PYTHONDONTWRITEBYTECODE': '1', 'TMPDIR': str(directory)}
    try:
        if not module_path.is_file():raise ValueError('Wasm module file is missing')
        if module_path.stat().st_size>limits.module_bytes:raise ValueError('Module exceeds byte limit')
        if not isinstance(message,str) or len(message.encode('utf-8'))>4096:raise ValueError('Input must be UTF-8 text within 4096 bytes')
        request['module_sha256']=hashlib.sha256(module_path.read_bytes()).hexdigest()
        request['worker_source_sha256']=hashlib.sha256((root/'executable/worker.py').read_bytes()).hexdigest()
        request['frame_store_source_sha256']=hashlib.sha256((root/'executable/frame_store.py').read_bytes()).hexdigest()
        request['clone_source_sha256']=hashlib.sha256((root/'executable/artifact_clones.py').read_bytes()).hexdigest()
        (directory/'request.json').write_text(json.dumps(request,indent=2)+'\n')
        process = subprocess.run([sys.executable, '-m', 'executable.worker', str(directory / 'request.json')],
            cwd=root, env=environment, capture_output=True, timeout=limits.worker_timeout_seconds)
        (directory/'worker.stdout').write_bytes(process.stdout)
        (directory/'worker.stderr').write_bytes(process.stderr)
        result_path = directory / 'execution.json'
        result = json.loads(result_path.read_text()) if result_path.exists() else {
            'ok': False, 'error': process.stderr.decode(errors='replace')[-2048:] or 'Worker terminated without a result',
            'returncode': process.returncode, 'stage': 'worker'}
    except subprocess.TimeoutExpired as error:
        (directory/'worker.stdout').write_bytes(error.stdout or b'')
        (directory/'worker.stderr').write_bytes(error.stderr or b'')
        result = {'ok': False, 'error': 'Worker wall-clock deadline exceeded', 'stage': 'timeout'}
    except (ValueError,OSError) as error:
        result={'ok':False,'error':str(error),'stage':'validation'}
    result['wall_seconds_including_worker'] = time.perf_counter() - started
    (directory / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    return result
