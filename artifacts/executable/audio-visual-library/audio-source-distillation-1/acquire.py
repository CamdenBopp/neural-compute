import importlib.util
from pathlib import Path
out=Path(__file__).resolve().parent
original=out.parent/'base-audio-acquisition-1'
spec=importlib.util.spec_from_file_location('archived_audio_runner',original/'run.py')
runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
plan=runner.read(original/'plan.json')
source=out.parent/'pilot-1/related.c'
assert runner.sha(source)==runner.read(out.parent/'pilot-1/plan.json')['sources']['related']['source_sha256']
cue='\nPrevious verified audio program from a different task. You may reuse or ignore it. The current request and its output interface take precedence.\n```c\n'+source.read_text()+'\n```\n'
for j in plan['jobs']:j['chat'][1]['content']+=cue
plan.update(cue=cue,acquisition_reference_sha256=runner.sha(source))
runner.save(out/'plan.json',plan)
runner.out=out
runner.run()
