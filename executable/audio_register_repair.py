"""Selected-case native register mutation; never a neural-policy action."""
from datetime import datetime,timezone
import hashlib,json,re,tarfile
from pathlib import Path
from executable.audio_pulse_acquisition import validate_helper,DRIVER,verify
from executable.source_policy import normalized_source

ROOT=Path('artifacts/executable/audio-register-repair')
PARENT=Path('artifacts/executable/audio-pulse-acquisition/named-4b/20261124T192921028480Z/5101')


def candidates(source):
    normalized=normalized_source(source)
    matches=list(re.finditer(r'(float\s+phase\s*=\s*angular_freq\s*\*\s*)(\w+)(\s*;)',normalized))
    if len(matches)!=1:raise ValueError('Registered grammar requires exactly one phase multiplication assignment')
    site=matches[0];names=set()
    for match in re.finditer(r'\b(?:int|float|double)\s+([A-Za-z_]\w*)\b',normalized[:site.start()]):
        if not normalized[match.end():].lstrip().startswith('('):names.add(match[1])
    names.discard('phase');names.add(site[2]);order=[site[2]]+sorted(names-{site[2]})
    result=[]
    for name in order:
        candidate=source[:site.start(2)]+name+source[site.end(2):]
        result.append({'source':candidate,'old_operand':site[2],'new_operand':name,'sha256':hashlib.sha256(candidate.encode()).hexdigest()})
    return result


def prepare():
    ROOT.mkdir(exist_ok=False);source=(PARENT/'attempt-0/candidate.c').read_text();variants=candidates(source)
    plan={'registered_utc':datetime.now(timezone.utc).isoformat(),'parent':str(PARENT),'source_sha256':hashlib.sha256(source.encode()).hexdigest(),
          'grammar':'Keep the multiplication operator and angular_freq operand unchanged. Replace its other operand with each preceding declared numeric variable, excluding function names and the uninitialized assignment target. Original operand first; then lexicographic order. No new literals, operators, guards or waveform implementation.',
          'candidate_count':len(variants),'maximum_candidates':32,
          'scope':'Hand-selected source/site feasibility baseline for register selection. Native enumeration, not neural synthesis or a general synthesis success rate. No weights updated.',
          'constraints':['Freeze candidate list before scoring. Same helper task, PCM driver and numerical acceptance.','First development success triggers all sealed probes once; no retry after a sealed failure.','All proposals are native-search and excluded from neural on-policy RL and default SFT.','Original neural failures and full source remain unchanged.']}
    assert len(variants)<=plan['maximum_candidates'];(ROOT/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');print(ROOT/'plan.json')


def run():
    from executable import experiment
    from executable.compiler_sdk import compile_program_v2
    from executable.native_repair import NativeProposer
    from executable.prompts import extract_final
    plan=json.loads((ROOT/'plan.json').read_text());source=(PARENT/'attempt-0/candidate.c').read_text()
    assert hashlib.sha256(source.encode()).hexdigest()==plan['source_sha256'];variants=candidates(source)
    assert len(variants)==plan['candidate_count']<=plan['maximum_candidates']
    spec=json.loads((PARENT/'spec.json').read_text());original=json.loads((PARENT.parent/'configuration.json').read_text())
    root=ROOT/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');root.mkdir()
    experiment.save(root/'configuration.json',plan|{'variants':[{k:v for k,v in item.items() if k!='source'} for item in variants]})
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for p in Path('executable').glob('*.py'):archive.add(p,arcname=str(p))
    f0,f1=spec['contract']['carriers_hz'];prefix=f'#define NC_F0 ({f0})\n#define NC_F1 ({f1})\n'
    def compile_function(candidate,language,directory):
        if language!='c':raise ValueError('Registered repair uses C')
        validate_helper(candidate);target=Path(directory);(target/'candidate.c').write_text(candidate);(target/'test-driver.c').write_text(DRIVER);(target/'carrier-configuration.h').write_text(prefix)
        return compile_program_v2(prefix+candidate+DRIVER,'c',target)
    class Proposer(NativeProposer):
        manifest={'model':'native-register-local-repair','revision':'phase-operand-registers-v1'}
    def cases(spec,seed,profile='short'):return original['cases']['development'],original['cases']['sealed']
    experiment.compile_program=compile_function;experiment.extract=extract_final;experiment.verify=verify;experiment.evaluation_messages=cases
    chat=json.loads((PARENT/'attempt-0/messages.json').read_text())
    result=experiment.trial(Proposer(variants),spec,root/'search',spec['seed'],attempts=len(variants),starting_messages=chat,parent_trial=PARENT,
                            repair_context='restart',target_granularity='function')
    result.update(source_origin='native-search',on_policy_rl_eligible=False)
    experiment.save(root/'search/metrics.json',result);experiment.save(root/'summary.json',{'result':result,'scope':plan['scope']})
    if result['success']:
        selected=root/'search'/f"attempt-{result['attempts'][-1]['attempt']}"/'candidate.c'
        (root/'backend-function.c').write_bytes(selected.read_bytes())
        experiment.save(root/'backend-provenance.json',{'source_origin':'native-search','function_modified_from_model':True,'parent':str(PARENT),
           'source_sha256':hashlib.sha256(selected.read_bytes()).hexdigest(),'contract':spec['contract'],'signature':original['signature'],
           'scope':'Native-repaired model source, not a neural-only function acquisition. Fresh carrier/duration/state stress is required before use as a provided backend. No standard model-authored component entry is created.'})
    print(root,flush=True)


if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','run']);args=parser.parse_args()
    prepare() if args.action=='prepare' else run()
