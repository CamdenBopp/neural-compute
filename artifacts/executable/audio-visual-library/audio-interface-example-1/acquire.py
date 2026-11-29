import importlib.util
from pathlib import Path
import json
out=Path(__file__).resolve().parent
original=out.parent/'base-audio-acquisition-1'
spec=importlib.util.spec_from_file_location('archived_audio_runner',original/'run.py')
runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
plan=runner.read(original/'plan.json')
cue='\nInterface example: cursor = nc_bit_pulse(selector, cursor, 40, 15); emits 40 ms of the selected signal followed by 15 ms of silence, and returns the next cursor. Use the durations from the current request. Return the complete C program.'
for j in plan['jobs']:
    j['chat'][1]['content']+=cue
plan['cue']=cue
runner.save(out/'plan.json',plan)
runner.out=out
runner.run()
