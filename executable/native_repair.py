"""Bounded symbolic mutation baseline; never presented as a neural action."""
from datetime import datetime,timezone
import hashlib,itertools,json,re,tarfile,time
from pathlib import Path
from executable import experiment
from executable.compiler_sdk import compile_program_v2
from executable.component_registry import load_bundle
from executable.component_policy import validate_controller
from executable.pulse_contract import DECLARATIONS
from executable.source_policy import normalized_source

PARENT=Path('artifacts/executable/runs/20261124T171249159501Z/617-invented-visual')


def candidates(source,spec):
    loop=re.search(r'for\s*\(\s*int\s+(\w+)\s*=\s*0\s*;\s*\1\s*<\s*3\s*;',source)
    if not loop:raise ValueError('Selected mutation grammar requires a zero-based three-bit loop')
    counter=loop[1]
    sites=list(re.finditer(r'(?P<dst>\b\w+)\s*=\s*nc_bit_pulse\((?P<args>[^;\n]+)\)\s*;',source))
    if len(sites)!=2:raise ValueError('Selected local-repair grammar expects two pulse assignment sites')
    parsed=[match['args'].split(',') for match in sites]
    if any(len(args)!=4 for args in parsed):raise ValueError('Mutation grammar requires simple four-argument call sites')
    low,high=spec['bit_gap_ms'],spec['symbol_gap_ms']
    gap_options=[str(low),str(high)]+[f'({counter} == {index} ? {a} : {b})' for index in range(3) for a,b in [(low,high),(high,low)]]
    seen=set();result=[]
    for gap,delete_first,delete_second in itertools.product(gap_options,[False,True],[False,True]):
        replacements=[]
        for index,(site,args) in enumerate(zip(sites,parsed)):
            if [delete_first,delete_second][index]:text=''
            elif index==0:text=site['dst']+' = nc_bit_pulse('+','.join(args[:3])+', '+gap+');'
            else:text=site.group()
            replacements.append((site.start(),site.end(),text))
        candidate=source
        for start,end,text in reversed(replacements):candidate=candidate[:start]+text+candidate[end:]
        candidate=normalized_source(candidate)
        digest=hashlib.sha256(candidate.encode()).hexdigest()
        if digest in seen:continue
        seen.add(digest);result.append({'source':candidate,'gap_expression':gap,'delete_first':delete_first,'delete_second':delete_second,'sha256':digest})
    return result


class NativeProposer:
    adapter=None
    manifest={'model':'native-local-repair','revision':'bounded-gap-grammar-v1'}
    def __init__(self,variants):self.variants=variants;self.index=0
    def generate(self,messages,**kwargs):
        started=time.perf_counter();variant=self.variants[self.index];self.index+=1
        return {'text':'```c\n'+variant['source']+'\n```','source_origin':'native-search','on_policy_rl_eligible':False,
                'generated_tokens':0,'prompt_tokens':0,'seconds':time.perf_counter()-started,'peak_mlx_bytes':0,
                'mutation':{key:value for key,value in variant.items() if key!='source'}}


def main():
    plan_path=Path('artifacts/executable/native-repair/plan.json');plan=json.loads(plan_path.read_text())
    source=(PARENT/'attempt-2/candidate.c').read_text();assert hashlib.sha256(source.encode()).hexdigest()==plan['source_sha256']
    spec=json.loads((PARENT/'spec.json').read_text());variants=candidates(source,spec)
    assert len(variants)<=plan['maximum_candidates']
    root=plan_path.parent/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');root.mkdir()
    experiment.save(root/'configuration.json',plan|{'variants':[{k:v for k,v in item.items() if k!='source'} for item in variants]})
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for path in Path('executable').glob('*.py'):archive.add(path,arcname=str(path))
    config=json.loads((PARENT.parent/'configuration.json').read_text());bundle=load_bundle(config['component'])
    def compile_candidate(candidate,language,directory):
        if language!='c':raise ValueError('Native repair requires C')
        validate_controller(candidate,extra_forbidden=['nc_signal_segment','nc_gap_segment'])
        target=Path(directory);(target/'candidate.c').write_text(candidate);(target/'linked-function.c').write_text(bundle['source']);(target/'pulse-contract.h').write_text(DECLARATIONS)
        return compile_program_v2(DECLARATIONS+bundle['source']+'\n'+candidate,'c',directory)
    experiment.compile_program=compile_candidate
    from executable.prompts import extract_final
    experiment.extract=extract_final
    initial=json.loads((PARENT/'attempt-2/messages.json').read_text())[:2]
    result=experiment.trial(NativeProposer(variants),spec,root/'search',spec['seed'],attempts=len(variants),
        repair_context='restart',starting_messages=initial,parent_trial=PARENT,components=config['components'])
    result['source_origin']='native-search';result['on_policy_rl_eligible']=False
    experiment.save(root/'search/metrics.json',result)
    experiment.save(root/'summary.json',{'result':result,'native_candidates_available':len(variants),'scope':'Selected local-repair feasibility baseline with a manually defined mutation grammar, not neural synthesis or an unbiased performance comparison.'})
    experiment.save(root/'retained.json',experiment.retain(root/'search','artifacts/executable/library'))
    print(root,flush=True)


if __name__=='__main__':main()
