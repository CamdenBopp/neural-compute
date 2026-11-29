"""Native source/filter identifiability preflight, before neural control."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import tarfile
import wave
import numpy as np

RATE=16000

def coefficients(formants,bandwidths,rate=RATE):
    f=np.asarray(formants,dtype=float);b=np.asarray(bandwidths,dtype=float)
    if f.shape!=(3,) or b.shape!=(3,) or not np.all(np.isfinite(np.r_[f,b])):
        raise ValueError('Require three finite centers and widths')
    if np.any(f<=0) or np.any(f>=rate/2) or np.any(b<=0):raise ValueError('Invalid filter parameters')
    radius=np.exp(-np.pi*b/rate)
    return np.stack([1-radius,2*radius*np.cos(2*np.pi*f/rate),-(radius**2)],axis=1)

def filter_signal(source,formants,bandwidths,rate=RATE):
    result=np.asarray(source,dtype=float).copy()
    if result.ndim!=1 or not np.all(np.isfinite(result)):raise ValueError('Finite mono excitation required')
    for gain,a,b in coefficients(formants,bandwidths,rate):
        output=np.empty_like(result);previous=older=0.
        for index,value in enumerate(result):
            current=gain*value+a*previous+b*older
            output[index]=current;older,previous=previous,current
        result=output
    return result

def excitation(kind,pitch,seconds,seed,rate=RATE):
    samples=round(seconds*rate);rng=np.random.default_rng(seed)
    if kind=='noise':return rng.normal(size=samples)
    if kind!='periodic' or not np.isfinite(pitch) or not 70<=pitch<=350:
        raise ValueError('Choose noise or periodic excitation in70..350Hz')
    phase=rng.uniform(0,1);t=np.arange(samples)/rate
    harmonics=np.arange(1,int(np.ceil(rate/(2*pitch))))
    # A band-limited impulse-like source, rather than a learned waveform.
    return np.cos(2*np.pi*(t[:,None]*pitch+phase)*harmonics).mean(axis=1)

def fit_all_pole(signal,rate=RATE):
    """Unregularized six-lag least squares; no true parameter inputs."""
    y=np.asarray(signal,dtype=float)
    if y.ndim!=1 or len(y)<32 or not np.all(np.isfinite(y)):raise ValueError('Finite waveform required')
    y=y-np.mean(y);scale=float(np.sqrt(np.mean(y*y)))
    if scale<=1e-15:raise ValueError('Insufficient signal energy')
    y=y/scale
    design=np.stack([y[6-lag:len(y)-lag] for lag in range(1,7)],axis=1)
    estimate,residuals,rank,singular=np.linalg.lstsq(design,y[6:],rcond=None)
    roots=np.roots(np.r_[1.,-estimate]);poles=sorted([z for z in roots if z.imag>1e-8],key=np.angle)
    valid=len(poles)==3 and all(0<abs(z)<1 for z in poles)
    return {'valid_three_stable_pairs':bool(valid),'matrix_rank':int(rank),
            'condition_number':float(singular[0]/singular[-1]),
            'estimated_centers_hz':[float(np.angle(z)*rate/(2*np.pi)) for z in poles],
            'estimated_bandwidths_hz':[float(-np.log(abs(z))*rate/np.pi) for z in poles],
            'pole_radii':[float(abs(z)) for z in poles],
            'scope':'Native linear parameter fit assuming a sixth-order all-pole output. Periodic input violates the white-innovation assumption; invalid or biased estimates remain results.'}

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def save(path,value):Path(path).write_text(json.dumps(value,indent=2)+'\n')

def prepare(root):
    root=Path(root);root.mkdir(parents=True,exist_ok=False)
    sets=[[500,1500,2500],[700,1100,2700],[350,1800,3000]];widths=[70,100,140]
    cases=[]
    for index,formants in enumerate(sets):
        for seed in [101,202,303]:
            cases.append({'id':f'noise-{index}-{seed}','kind':'noise','pitch':None,'seed':seed,
                          'formants':formants,'bandwidths':widths,'seconds':4.})
            for pitch in [90,140,220,300]:
                cases.append({'id':f'periodic-{index}-{pitch}-{seed}','kind':'periodic','pitch':pitch,'seed':seed,
                              'formants':formants,'bandwidths':widths,'seconds':2.})
    plan={'registered_utc':datetime.now(timezone.utc).isoformat(),'cases':cases,'sample_rate':RATE,
          'warmup_seconds':.25,'noise_center_max_error_hz':50.,'noise_bandwidth_max_error_hz':80.,
          'source_sha256':{str(p):sha(p) for p in Path('speech_controls').glob('*.py')},
          'hypothesis':'Can native all-pole parameter fitting recover known resonances under broadband excitation, and how does periodic excitation/pitch change its identifiability?',
          'scope':'Native DSP and identifiability control only. Exact supplied source, coefficients, arithmetic, fit and WAV encoding; no neural weights, human vowel labels, teacher speech, speech intelligibility or cross-modal-learning claim.',
          'limitations':'Synthetic stationary three-resonator signals, known filter order and native initialization. Pitch independence of coefficients is architecturally supplied. Broadband innovation matches the fit assumption; periodic excitation does not. No neural predictor or existing learned-cycle comparison yet. Concurrent controller training precludes throughput claims.'}
    save(root/'plan.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for name in plan['source_sha256']:archive.add(name,arcname=name)
    print(json.dumps({'cases':len(cases),'neural_models':0}),flush=True)

def run(root):
    root=Path(root);plan=json.loads((root/'plan.json').read_text())
    for name,checksum in plan['source_sha256'].items():
        if sha(name)!=checksum:raise ValueError('Registered DSP source changed')
    rows=[]
    for case in plan['cases']:
        directory=root/case['id'];directory.mkdir(exist_ok=False)
        source=excitation(case['kind'],case['pitch'],case['seconds']+plan['warmup_seconds'],case['seed'])
        audio=filter_signal(source,case['formants'],case['bandwidths'])
        audio=audio[round(plan['warmup_seconds']*RATE):]
        fit=fit_all_pole(audio)
        if fit['valid_three_stable_pairs']:
            fit['max_center_error_hz']=float(np.max(np.abs(np.array(fit['estimated_centers_hz'])-case['formants'])))
            fit['max_bandwidth_error_hz']=float(np.max(np.abs(np.array(fit['estimated_bandwidths_hz'])-case['bandwidths'])))
        else:fit.update(max_center_error_hz=None,max_bandwidth_error_hz=None)
        fit['broadband_predeclared_pass']=(fit['valid_three_stable_pairs'] and fit['max_center_error_hz']<=plan['noise_center_max_error_hz'] and fit['max_bandwidth_error_hz']<=plan['noise_bandwidth_max_error_hz']) if case['kind']=='noise' else None
        scale=float(np.max(np.abs(audio)));pcm=(audio/(scale if scale else 1)*16000).astype('<i2')
        with wave.open(str(directory/'signal.wav'),'wb') as wav:
            wav.setnchannels(1);wav.setsampwidth(2);wav.setframerate(RATE);wav.writeframes(pcm.tobytes())
        np.save(directory/'samples.npy',audio,allow_pickle=False)
        row={'case':case,'samples':len(audio),'wav_scale':scale,'fit':fit,
             'samples_sha256':sha(directory/'samples.npy')}
        save(directory/'metrics.json',row);rows.append(row)
    save(root/'metrics.json',{'complete':True,'rows':rows,'scope':plan['scope'],'limitations':plan['limitations']})
    print(json.dumps({'cases':len(rows),'broadband_passes':sum(r['fit']['broadband_predeclared_pass'] is True for r in rows),
                      'periodic_valid_fits':sum(r['case']['kind']=='periodic' and r['fit']['valid_three_stable_pairs'] for r in rows)}),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('action',choices=['prepare','run']);parser.add_argument('--root',type=Path,required=True)
    args=parser.parse_args();{'prepare':prepare,'run':run}[args.action](args.root)
