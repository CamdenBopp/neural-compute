"""Acquire a reusable pulse and finish abstraction from verified subroutines."""
from pathlib import Path
import json
import numpy as np
from PIL import Image
from executable.component_registry import load_bundle
from executable.segment_acquisition import acquire

BASE=Path('artifacts/executable/components/0011492775f20c3589e7d7e2ed86e949c753130480c46dbcc9a0f49b27d806f2')
SIGNATURE='int nc_bit_pulse(int encoded_bit,int start_ms,int signal_ms,int gap_ms); int nc_finish_sequence(int end_ms);'
CASES={'development':['P 0 0 73 29','F 0 123 0 0'],
       'sealed':['P 1 17 53 83','P 0 14900 53 47','F 0 0 0 0','F 0 15000 0 0']}
DRIVER='''\n/* Trusted test driver: argument passing and numeric return telemetry only. */
int nc_bit_pulse(int,int,int,int);int nc_finish_sequence(int);
void run(void){char a[64];int n=input_read(a,63);a[n]=0;char *p=a+2;
 int bit=(int)strtol(p,&p,10);int start=(int)strtol(p,&p,10);int signal=(int)strtol(p,&p,10);int gap=(int)strtol(p,&p,10);
 int result=a[0]=='P'?nc_bit_pulse(bit,start,signal,gap):nc_finish_sequence(start);
 float telemetry=(float)result/16384.0f;emit_pcm(&telemetry,1,8000);}
'''


def initial(spec,library=None):
    return [{'role':'system','content':'Write C11 function definitions in one fenced c block, without run or main. Two verified functions are already linked: int nc_signal_segment(int encoded_bit,int start_ms,int duration_ms); int nc_gap_segment(int start_ms,int duration_ms). The first emits one signal frame at start_ms (encoded bit 0/1 selects its color), the second one black frame at start_ms. Each returns start_ms + duration_ms; zero duration is allowed. Neither changes caller variables. Do not redefine them. All output must go through those functions; do not reference input_read, raw device output functions, emit_frame_for_bit, or clocks. Standard headers/declarations are provided.'},
            {'role':'user','content':'Implement '+SIGNATURE+' The pulse emits a signal at start_ms and a black gap at start_ms + signal_ms, then returns start_ms + signal_ms + gap_ms. encoded_bit is 0 or 1, signal_ms and gap_ms are positive, start_ms is nonnegative, and the total is at most 15000. The finish function emits exactly one black marker at end_ms and returns end_ms unchanged; end_ms is in [0,15000]. Use the provided verified segment functions. No target implementation or full encoder is supplied.'}]


def verify(directory,spec,message,execution):
    try:
        if not execution.get('ok'):raise ValueError(execution.get('error','Execution failed'))
        kind,bit,start,signal,gap=message.split();bit,start,signal,gap=map(int,[bit,start,signal,gap])
        if kind=='P':
            if bit not in [0,1] or min(signal,gap)<=0 or start<0 or start+signal+gap>15000:raise ValueError('Invalid pulse arguments')
            expected=[(start,spec['contract'][f'kind_{bit}_rgba']),(start+signal,spec['contract']['kind_2_rgba'])];end=start+signal+gap
        elif kind=='F':
            if not 0<=start<=15000:raise ValueError('Invalid finish argument')
            expected=[(start,spec['contract']['kind_2_rgba'])];end=start
        else:raise ValueError('Unknown function probe')
        frames=json.loads((Path(directory)/'frames.json').read_text())
        if len(frames)!=len(expected):raise ValueError(f'Expected {len(expected)} frames; got {len(frames)}')
        for frame,(timestamp,color) in zip(frames,expected):
            if frame['timestamp_ms']!=timestamp:raise ValueError(f'Frame timestamp {frame["timestamp_ms"]}; expected {timestamp}')
            pixels=np.asarray(Image.open(Path(directory)/frame['file']).convert('RGBA'))
            if pixels.shape!=(8,8,4) or not np.all(pixels==np.array(color,dtype=np.uint8)):raise ValueError('Frame color or size mismatch')
        data=np.fromfile(Path(directory)/'audio.f32',dtype='<f4')
        if len(data)!=1 or float(data[0])*16384!=end:raise ValueError(f'Wrong returned timestamp; expected {end}')
        return {'passed':True,'decoded':end,'error':None}
    except (ValueError,OSError,KeyError) as error:return {'passed':False,'error':str(error)}


def main():
    base=load_bundle(BASE)['root']['contract']
    contract={key:base[key] for key in ['kind_0_rgba','kind_1_rgba','kind_2_rgba','frame_size']}
    contract.update(operation='pulse-functions',pulse='Emit the encoded signal at start, then black at start+signal_ms; RETURN start+signal_ms+gap_ms.',
                    finish='Emit a black end marker at end_ms and RETURN end_ms unchanged.')
    acquire('artifacts/executable/pulse-acquisition/plan.json',BASE,initial,CASES,DRIVER,verify,SIGNATURE,contract,extra_forbidden=['emit_frame_for_bit'])


if __name__=='__main__':main()
