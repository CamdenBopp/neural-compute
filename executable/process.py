"""Bound compiler subprocess trees and retain complete stdout/stderr."""
import os
from pathlib import Path
import signal
import subprocess
import time


def run_bounded(command,directory,environment,index,timeout=30):
    directory=Path(directory);started=time.perf_counter()
    process=subprocess.Popen(command,cwd=directory,env=environment,stdout=subprocess.PIPE,stderr=subprocess.PIPE,start_new_session=True)
    timed_out=False
    try:
        stdout,stderr=process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        timed_out=True
        try:os.killpg(process.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        stdout,stderr=process.communicate()
    out=directory/f'compile-{index}.stdout';err=directory/f'compile-{index}.stderr'
    out.write_bytes(stdout);err.write_bytes(stderr)
    return {'returncode':process.returncode,'timed_out':timed_out,'seconds':time.perf_counter()-started,
            'stdout_file':str(out),'stderr_file':str(err),'stderr':stderr.decode(errors='replace')}
