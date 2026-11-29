"""Model-authored audio implementation of the supplied pulse vocabulary.

The test driver only passes arguments and serializes returns. It never computes
PCM. Carrier macros are explicit external configuration, not learned bindings.
"""
from datetime import datetime,timezone
import hashlib,json,re,tarfile
from pathlib import Path
import numpy as np
from executable.source_policy import TOKENS,normalized_source

ROOT=Path('artifacts/executable/audio-pulse-acquisition')
SIGNATURE='int nc_bit_pulse(int encoded_bit,int start_ms,int signal_ms,int gap_ms); int nc_finish_sequence(int end_ms);'
CASES={'development':['1 0 0 73 23 96','2 0 0 53 17 1 70 61 83 214'],
       'sealed':['1 1 0 89 29 118','3 1 0 73 97 0 170 53 17 1 240 61 109 410',
                 '1 0 3 73 23 99','1 1 0 53 17 71',
                 '1 0 0 53 17 70 1','1 1 0 61 23 84 2']}
DRIVER='''
/* Trusted argument/return serializer. No waveform or task encoder here. */
int nc_bit_pulse(int,int,int,int);int nc_finish_sequence(int);
static void return_text(int value){char out[16],digits[12];int n=0,k=0;unsigned int u=(unsigned int)value;
 if(value<0){out[n++]='-';u=0u-u;}
 do{digits[k++]=(char)('0'+u%10);u/=10;}while(u);
 while(k)out[n++]=digits[--k];out[n++]=' ';emit_text(out,n);}
void run(void){char args[4097];int n=input_read(args,4096);args[n]=0;char *p=args;
 int count=(int)strtol(p,&p,10);if(count<0||count>64)__builtin_trap();
 for(int i=0;i<count;i++){int bit=(int)strtol(p,&p,10);int start=(int)strtol(p,&p,10);
 int signal=(int)strtol(p,&p,10);int gap=(int)strtol(p,&p,10);
 return_text(nc_bit_pulse(bit,start,signal,gap));}
 int finish=(int)strtol(p,&p,10);return_text(nc_finish_sequence(finish));
 int mode=(int)strtol(p,&p,10);
 if(mode==1)return_text(nc_finish_sequence(finish));
 if(mode==2)return_text(nc_bit_pulse(0,finish,53,17));}
'''


def parse_probe(message):
    values=list(map(int,message.split()))
    if not values:raise ValueError('Empty function probe')
    count=values[0]
    if count<0 or len(values) not in [2+4*count,3+4*count]:raise ValueError('Malformed registered probe')
    pulses=[tuple(values[1+4*i:5+4*i]) for i in range(count)]
    finish=values[1+4*count];mode=values[-1] if len(values)==3+4*count else 0
    if mode not in [0,1,2]:raise ValueError('Unknown probe mode')
    cursor=0;returns=[];valid=mode==0
    for bit,start,signal,gap in pulses:
        if bit not in [0,1] or start!=cursor or min(signal,gap)<=0 or start+signal+gap>15000:valid=False
        cursor=start+signal+gap;returns.append(cursor)
    valid=valid and finish==cursor and 0<=finish<=15000
    return {'pulses':pulses,'finish':finish,'valid':valid,'returns':returns+[finish]}


def initial(spec,library=None):
    return [{'role':'system','content':'Write only the requested C11 function definitions and any private static state/helpers in one fenced c block. Do not define run or main. Standard numerical headers and env emit_pcm(float*,int,int) are declared automatically. Only emit_pcm may produce media. Do not reference input_read, emit_frame, emit_text, clocks, random_u32, OS I/O or WASI. The trusted test driver passes arguments and observes return values. No function implementation is provided.'},
      {'role':'user','content':'Implement '+SIGNATURE+' This is an AUDIO implementation of a pulse interface, not a full message encoder. Public compile-time macros NC_F0 and NC_F1 provide distinct integer carrier frequencies in [350,1550] Hz; read them, never redefine or hardcode them. Sample rate is 8000 Hz. Each pulse appends signal_ms milliseconds of a bipolar sine at amplitude 0.25, selected by encoded_bit 0/1, followed by gap_ms milliseconds of exact zero PCM. Both bits are tones. Return start_ms+signal_ms+gap_ms. Do not insert leading silence based on start_ms. Maintain a private output cursor, initially zero, and require start_ms to equal that cursor. Update it only for a valid pulse. signal_ms and gap_ms must be positive, encoded_bit must be 0/1, and total end must not exceed 15000 ms. The finish function requires end_ms equal the current cursor and must return it unchanged, emit no samples, and permanently finish this invocation. Any pulse after finish, duplicate finish, wrong cursor, invalid bit/duration or excessive end must call __builtin_trap BEFORE emitting further PCM. Every invocation starts with fresh zeroed memory. No controller, Morse implementation or waveform source is supplied.'}]


def initial_named(spec,library=None):
    chat=initial(spec,library)
    chat[0]['content']=chat[0]['content'].replace('env emit_pcm(float*,int,int)','void emit_pcm(float *samples,int count,int sample_rate)')
    chat[0]['content']+=' emit_pcm appends exactly count float32 samples copied from the supplied buffer, at sample_rate samples per second. Every call must pass sample_rate=8000. The device only copies data: it does not create a waveform from an amplitude, frequency or duration. The function implementation must compute and supply every PCM sample.'
    if library:
        chat[1]['content']='Previously verified model-authored C program for a DIFFERENT task. This is a source reference only; nothing from it is linked automatically. Reuse useful computation, but implement the requested helper functions and contract below. Do not copy its run function or input handling.\n```c\n'+library+'\n```\n\nCURRENT FUNCTION TASK:\n'+chat[1]['content']
    return chat


def verify(directory,spec,message,execution):
    from executable.verifiers import frequency_label,projections,VerificationError
    try:
        probe=parse_probe(message);directory=Path(directory)
        if not probe['valid']:
            if execution.get('ok') or 'unreachable' not in execution.get('error','').lower():raise ValueError('Invalid cursor arguments must trap explicitly')
            return {'passed':True,'decoded':'rejected invalid contract arguments','error':None}
        if not execution.get('ok'):raise ValueError(execution.get('error','Execution failed'))
        file=directory/'audio.f32';samples=np.fromfile(file,dtype='<f4') if file.exists() else np.array([],dtype=np.float32)
        expected=8*sum(signal+gap for _,_,signal,gap in probe['pulses'])
        if len(samples)!=expected or not np.isfinite(samples).all():raise ValueError(f'Expected {expected} finite PCM samples; got {len(samples)}')
        if expected and execution.get('sample_rate')!=8000:raise ValueError('Expected 8000 Hz PCM')
        if len(json.loads((directory/'frames.json').read_text())):raise ValueError('Audio helper must not emit frames')
        returned=list(map(int,(directory/'text.txt').read_text().split()))
        if returned!=probe['returns']:raise ValueError(f'Returned timestamps {returned}; expected {probe["returns"]}')
        offset=0;evidence=[]
        for bit,start,signal,gap in probe['pulses']:
            tone=samples[offset:offset+8*signal];silence=samples[offset+8*signal:offset+8*(signal+gap)]
            frequency=spec['contract']['carriers_hz'][bit]
            frequency_label(tone,8000,[frequency]);amplitude=float(projections(tone,8000,[frequency])[0])
            if abs(amplitude-.25)>.01:raise ValueError(f'Amplitude {amplitude}; expected 0.25 +/- 0.01')
            if len(silence) and np.max(np.abs(silence))>1e-7:raise ValueError('Gap contains nonzero PCM')
            evidence.append({'bit':bit,'frequency_hz':frequency,'amplitude':amplitude,'samples':len(tone)})
            offset+=8*(signal+gap)
        return {'passed':True,'decoded':returned,'evidence':evidence,'error':None}
    except (ValueError,OSError,KeyError,VerificationError) as error:return {'passed':False,'error':str(error)}


def validate_helper(source):
    identifiers=TOKENS.sub(lambda match:' '*len(match.group()),source)
    for name in ['input_read','emit_frame','emit_text','clock_ms','advance_time','random_u32','run','main','printf','fprintf','puts']:
        if re.search(r'\b'+name+r'\b',identifiers):raise ValueError('Helper may not reference '+name)
    if re.search(r'^\s*#\s*define\s+NC_F[01]\b',normalized_source(source),re.M):raise ValueError('Carrier macros are external configuration')


def prepare():
    ROOT.mkdir(exist_ok=False)
    plan={'registered_utc':datetime.now(timezone.utc).isoformat(),'model_manifest':'artifacts/executable/model-qwen3-4b-upstream-template.json',
          'seeds':[5101,5102,5103],'attempts':3,'carriers_hz':[467,1201],'cases':CASES,'signature':SIGNATURE,
          'scope':'Auxiliary function acquisition, not a whole encoder or weight-learning result. Same pulse signature as the visual vocabulary, with externally supplied carrier bindings. Model authors every PCM operation. Private cursor checks prevent audio append semantics from masking invalid caller timestamps.',
          'constraints':['Development feedback only; first development success triggers sealed once, no repair from sealed results.','Trusted driver parses arguments and serializes returns; it supplies no PCM or encoder implementation.','No prior learned component body supplied. Preserve all failed sources and trajectories.','Source must later pass fresh carrier/duration probes before use in a cross-modal study.']}
    (ROOT/'plan.json').write_text(json.dumps(plan,indent=2)+'\n');print(ROOT/'plan.json')


def acquire(plan_path=None):
    from executable import experiment
    from executable.compiler_sdk import compile_program_v2
    from executable.model import CodeModel
    from executable.prompts import extract_final
    plan_path=Path(plan_path or ROOT/'plan.json');plan=json.loads(plan_path.read_text());root=plan_path.parent/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');root.mkdir()
    reference=None
    if plan.get('reference_source'):
        reference=Path(plan['reference_source']).read_text()
        if hashlib.sha256(reference.encode()).hexdigest()!=plan['reference_sha256']:raise ValueError('Reference source differs from registration')
    experiment.save(root/'configuration.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for p in Path('executable').glob('*.py'):archive.add(p,arcname=str(p))
    contract={'operation':'audio-pulse-functions','modality':'audio','sample_rate':8000,'amplitude':.25,'carriers_hz':plan['carriers_hz'],
              'configuration_macros':['NC_F0','NC_F1'],'pulse':'Append selected carrier for signal_ms, then zero gap_ms; return updated cursor.',
              'finish':'No PCM, return unchanged cursor; finish permanently.','cursor':'First start is zero; subsequent start must equal previous return. Invalid arguments trap.',
              'binding_scope':'Carrier constants supplied by experiment compilation as public data; not learned frequency bindings.'}
    f0,f1=plan['carriers_hz'];prefix=f'#define NC_F0 ({f0})\n#define NC_F1 ({f1})\n'
    def compile_function(source,language,directory):
        if language!='c':raise ValueError('Audio function acquisition requires C')
        validate_helper(source);target=Path(directory);(target/'candidate.c').write_text(source);(target/'test-driver.c').write_text(DRIVER);(target/'carrier-configuration.h').write_text(prefix)
        return compile_program_v2(prefix+source+DRIVER,'c',target)
    def cases(spec,seed,profile='short'):
        if profile!='short':raise ValueError('Function probes use registered cases')
        return plan['cases']['development'],plan['cases']['sealed']
    experiment.compile_program=compile_function;experiment.initial=initial_named if plan.get('interface_condition')=='named-device-parameters' else initial;experiment.extract=extract_final;experiment.verify=verify;experiment.evaluation_messages=cases
    model=CodeModel(plan['model_manifest'],top_p=.8,top_k=20);entries=[];results=[]
    for seed in plan['seeds']:
        spec={'kind':'audio-pulse-functions','modality':'audio','seed':seed,'contract':contract};directory=root/str(seed)
        result=experiment.trial(model,spec,directory,seed,attempts=plan['attempts'],temperature=.7,repair_strategy='diagnose',repair_context='last',feedback_paths='stable',target_granularity='function',library=reference)
        results.append(result)
        if result['success']:
            selected=directory/f"attempt-{result['attempts'][-1]['attempt']}";source=(selected/'candidate.c').read_bytes();sha=hashlib.sha256(source).hexdigest();entry=Path('artifacts/executable/components')/sha;entry.mkdir(exist_ok=True)
            if not (entry/'function.c').exists():(entry/'function.c').write_bytes(source)
            observations=entry/'observations';observations.mkdir(exist_ok=True)
            total=sum(map(len,plan['cases'].values()))
            note={'signature':SIGNATURE,'contract':contract,'dependencies':[],'function_modified':False,'passed':total,'total':total,'original_model_trial':str(directory.resolve()),'probe':str(directory.resolve()),
                  'scope':'Model-authored audio helper; trusted argument/return driver only. External carrier configuration. No whole-encoder success, new weight learning or cross-modal transfer established.'}
            experiment.save(observations/(root.name+'-'+str(seed)+'.json'),note);entries.append({'seed':seed,'entry':str(entry)})
        experiment.save(root/'summary.json',{'results':results,'registered_components':entries,'scope':plan['scope']})
    print(root,flush=True)


if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('action',choices=['prepare','acquire']);p.add_argument('--plan',type=Path);args=p.parse_args()
    prepare() if args.action=='prepare' else acquire(args.plan)
