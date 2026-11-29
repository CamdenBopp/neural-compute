import json
from pathlib import Path
from executable import experiment
from executable.controller_transfer import MODEL,sha
from executable.model import CodeModel
from executable.prompts import extract_final
from executable.runtime import execute
from executable.tasks import task
from executable.topology_transfer import acceptance,compile_candidate,messages,variants
from executable.topology_verifier import verify

out=Path(__file__).resolve().parent
pilot=out.parent/'pilot-1'
previous=out.parent/'variable-selection-1'
def read(p):return json.loads(p.read_text())
def save(p,obj):
    with p.open('x') as f:json.dump(obj,f,indent=2)
plan=read(pilot/'plan.json')
assert sha(MODEL)==plan['model_sha256']
source=(pilot/'related.c').read_text()
assert sha(pilot/'related.c')==plan['sources']['related']['source_sha256']
audio=Path(plan['sources']['related']['trial'])
original=audio/'attempt-0'
spec=read(audio/'spec.json')
backend=(original/'linked-function.c').read_text()
visual=Path(plan['backend'])
assert sha(visual)==plan['backend_sha256']
jobs=read(previous/'plan.json')['jobs']
used=set()
for p in Path('artifacts/executable').rglob('spec.json'):
    s=read(p)
    if s.get('kind')=='invented':used.add(tuple(s['codebook'][x] for x in 'ABCD'))
for seed in range(72000,73000):
    base=task('invented',seed,'visual')
    s=variants(base)['neutral-variable']
    key=tuple(s['codebook'][x] for x in 'ABCD')
    if key in used or len({w.count('1')%2 for w in key})<2:continue
    dev,sealed,bound=acceptance(base,{'variable':s})
    jobs.append(dict(spec=s,dev=dev,sealed=sealed,bound=bound))
    used.add(key)
    if len(jobs)==4:break
assert len(jobs)==4
save(out/'plan.json',dict(jobs=jobs,source=plan['sources']['related'],arms=['original','timing','refactor']))
model=CodeModel(str(MODEL))
chat=[read(original/'messages.json')[0],dict(role='user',content='Refactor this verified audio program without changing its outputs. Put the four original codewords and three original durations in one clearly named settings section inside run. Implement the shared encoding logic once, iterating over the selected codeword. Preserve input handling, state, cursor and finish behavior. Return the complete C program.\n```c\n'+source+'\n```')]
d=out/'audio-refactor'
d.mkdir()
save(d/'messages.json',chat)
g=model.generate(chat,seed=98001,max_tokens=3600,temperature=0,stream_path=d/'response.txt')
save(d/'generation.json',g)
timing=source.replace('void run(void) {','void run(void) {\n    enum { SIGNAL_MS = 53, BIT_GAP_MS = 29, SYMBOL_GAP_MS = 83 };').replace('cursor, 53, 29)','cursor, SIGNAL_MS, BIT_GAP_MS)').replace('cursor, 53, 83)','cursor, SIGNAL_MS, SYMBOL_GAP_MS)')
sources={'original':source}
gate={}
for arm in ('timing','refactor'):
    dest=out/('audio-check-'+arm)
    try:
        candidate=timing if arm=='timing' else extract_final(g['text'])[1]
        compilation=compile_candidate(candidate,'c',dest,spec,backend)
        assert compilation['ok'], 'Compilation failed'
        checks=[]
        manifest=read(audio/'evaluation_manifest.json')
        for phase in ('development','sealed'):
            for i,msg in enumerate(manifest[phase]):
                label=f'{phase}-{i}'
                p=dest/label
                v=verify(p,spec,msg,execute(dest/'program.wasm',msg,p,seed=spec['seed']))
                save(p/'verification.json',v)
                checks.append(v['passed'] and sha(p/'audio.f32')==sha(original/label/'audio.f32'))
        gate[arm]=dict(passed=all(checks) and len(checks)==6,checks=checks)
        if gate[arm]['passed']: sources[arm]=candidate
    except Exception as error:
        gate[arm]=dict(passed=False,error=repr(error))
save(out/'source-gate.json',gate)
experiment.extract=extract_final
experiment.verify=verify
rows=[]
for arm,context in sources.items():
    for i,job in enumerate(jobs):
        s=job['spec']
        chat=messages(s,'neutral-variable')
        chat[1]['content']+='\nPrevious verified audio program from a different task. You may reuse or ignore it. The current request and its output interface take precedence.\n```c\n'+context+'\n```\n'
        if arm=='original' and i<2:
            trial=previous/'selected'/str(s['seed'])
            assert read(trial/'attempt-0/messages.json')==chat
            verdict=read(trial/'metrics.json')
        else:
            trial=out/arm/str(s['seed'])
            experiment.save(out/'status.json',dict(state='running',arm=arm,seed=s['seed'],completed=len(rows)))
            experiment.compile_program=lambda c,l,t:compile_candidate(c,l,t,s,visual.read_text())
            experiment.evaluation_messages=lambda *_:(job['dev'],job['sealed'])
            verdict=experiment.trial(model,s,trial,s['seed'],attempts=1,temperature=0,starting_messages=chat,generation_seed=98001,
                evaluation_profile='registered-variable-visual',evaluation_policy_id='refactor-'+arm,components=[{'context':arm,'backend':sha(visual)}])
        rows.append(dict(arm=arm,seed=s['seed'],fresh=i>=2,passed=verdict['success'],trial=str(trial)))
save(out/'comparison.json',rows)
experiment.save(out/'status.json',dict(state='complete',completed=len(rows)))
