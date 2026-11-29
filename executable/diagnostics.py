"""Bounded media observations for development feedback; never determine reward."""
import json
from pathlib import Path
import numpy as np
from PIL import Image
from executable.verifiers import audio_segments


def peaks(samples,rate):
    if len(samples)<8:return []
    window=np.hanning(len(samples));spectrum=np.abs(np.fft.rfft(samples*window,n=max(4096,2**int(np.ceil(np.log2(len(samples)))))))
    frequency=np.linspace(0,rate/2,len(spectrum));order=np.argsort(spectrum)[::-1];chosen=[]
    for index in order:
        hz=float(frequency[index])
        if hz<30 or any(abs(hz-old)<35 for old in chosen):continue
        if spectrum[index]<spectrum[order[0]]*.15:break
        chosen.append(hz)
        if len(chosen)==3:break
    return [round(hz,2) for hz in chosen]


def visual_contract(directory,spec,message,frames):
    """Report independent layout violations; never supply code or carrier bits."""
    issues=[]
    expected_count=6*len(message)+1
    if len(frames)!=expected_count:
        issues.append({'kind':'frame_count','observed':len(frames),'required':expected_count})
    if frames and frames[0]['timestamp_ms']!=0:
        issues.append({'kind':'initial_timestamp','observed':frames[0]['timestamp_ms'],'required':0})
    last=None
    for index,frame in enumerate(frames):
        pixels=np.asarray(Image.open(directory/frame['file']).convert('RGBA')).astype(int)
        last={'time_ms':frame['timestamp_ms'],'first_pixel_rgba':pixels[0,0].tolist(),
              'mean_rgba':np.round(pixels.mean(axis=(0,1)),2).tolist()}
        if index==len(frames)-1:
            if np.max(np.abs(pixels-np.array(spec['silence_rgba'])))>2:
                issues.append({'kind':'final_color','observed_first_pixel':last['first_pixel_rgba'],'required':spec['silence_rgba']})
            continue
        if index%2:
            allowed=[spec['silence_rgba']]
            duration=spec['symbol_gap_ms'] if (index//2)%3==2 else spec['bit_gap_ms']
        else:
            allowed=spec['colors_rgba'];duration=spec['bit_ms']
        if not any(np.max(np.abs(pixels-np.array(color)))<=2 for color in allowed):
            issues.append({'kind':'segment_color','frame_index':index,'observed_first_pixel':last['first_pixel_rgba'],'allowed':allowed})
        actual=frames[index+1]['timestamp_ms']-frame['timestamp_ms']
        if abs(actual-duration)>2.1:
            issues.append({'kind':'segment_duration','frame_index':index,'observed_ms':actual,'required_ms':duration})
    total=len(message)*(3*spec['bit_ms']+2*spec['bit_gap_ms']+spec['symbol_gap_ms'])
    if frames and frames[-1]['timestamp_ms']!=total:
        issues.append({'kind':'total_duration','observed_ms':frames[-1]['timestamp_ms'],'required_ms':total})
    return {'violation_count':len(issues),'first_12_violations':issues[:12],'last_frame':last,
            'scope':'Checks only frame layout, timing and permitted colors, not whether signal bits encode the requested labels.'}


def _observe_media(directory,spec,execution,message=None,contract=False):
    directory=Path(directory)
    try:
        if spec['modality']=='text':
            text=(directory/'text.txt').read_text()
            return {'text_length':len(text),'first_512_characters':text[:512]}
        if spec['modality']=='visual':
            frames=json.loads((directory/'frames.json').read_text());result=[]
            for item in frames[:16]:
                pixels=np.asarray(Image.open(directory/item['file']).convert('RGBA'))
                result.append({'time_ms':item['timestamp_ms'],'shape':list(pixels.shape),
                    'first_pixel_rgba':pixels[0,0].tolist(),'mean_rgba':np.round(pixels.mean(axis=(0,1)),2).tolist()})
            observation={'frame_count':len(frames),'first_frames':result,'last_frame_time_ms':frames[-1]['timestamp_ms'] if frames else None}
            if contract and spec['kind']=='invented' and message is not None:
                observation['layout_contract']=visual_contract(directory,spec,message,frames)
            return observation
        if not (directory/'audio.f32').exists():return {'observation':'No PCM buffer was emitted'}
        data=np.fromfile(directory/'audio.f32',dtype='<f4');rate=execution.get('sample_rate')
        if rate not in [8000,16000]:return {'sample_count':len(data),'rate':rate}
        segments=audio_segments(data,rate);result=[]
        for active,start,end,signal in segments[:16]:
            item={'active':active,'start_ms':start,'end_ms':end}
            if active:
                item['dominant_peaks_hz']=peaks(signal[:max(8,rate//10)],rate)
                if end-start>110:item['second_window_peaks_hz']=peaks(signal[rate//10:rate//5],rate)
            result.append(item)
        return {'samples':len(data),'duration_ms':round(1000*len(data)/rate,3),'first_segments':result}
    except Exception as error:return {'observation_error':str(error)[:250]}


def observe(directory,spec,execution,message=None,contract=False):
    result=_observe_media(directory,spec,execution,message,contract)
    if contract:
        path=Path(directory)/'text.txt'
        if path.exists():
            text=path.read_text()
            if 'NC_CONTRACT ' in text:result['guest_contract_rejection']=text[:512]
    return result
