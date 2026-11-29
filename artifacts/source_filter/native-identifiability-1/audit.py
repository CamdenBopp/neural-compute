"""Check saved audio through its inverse all-pole recurrence and fit conditions."""
import hashlib
import json
from pathlib import Path
import numpy as np

root=Path('artifacts/source_filter/native-identifiability-1')
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
plan=read(root/'plan.json');results=read(root/'metrics.json')
assert results['complete'] and len(results['rows'])==45
for name,digest in plan['source_sha256'].items():assert sha(Path(name))==digest
checks=[]
for case,row in zip(plan['cases'],results['rows']):
    assert row['case']==case
    path=root/case['id']/'samples.npy';assert sha(path)==row['samples_sha256']
    audio=np.load(path,allow_pickle=False);rate=plan['sample_rate']
    assert len(audio)==row['samples']==round(case['seconds']*rate)
    warm=round(plan['warmup_seconds']*rate);total=len(audio)+warm
    rng=np.random.default_rng(case['seed'])
    if case['kind']=='noise':source=rng.normal(size=total)
    else:
        phase=rng.uniform(0,1);t=np.arange(total)/rate
        harmonics=np.arange(1,int(np.ceil(rate/(2*case['pitch']))))
        source=np.real(np.exp(2j*np.pi*(t[:,None]*case['pitch']+phase)*harmonics)).mean(axis=1)
    denominator=np.array([1.]);gain=1.
    for center,width in zip(case['formants'],case['bandwidths']):
        radius=np.exp(-np.pi*width/rate);angle=2*np.pi*center/rate
        denominator=np.convolve(denominator,[1,-2*radius*np.cos(angle),radius**2]);gain*=1-radius
    inverse=sum(denominator[k]*audio[6-k:len(audio)-k] for k in range(7))/gain
    error=float(np.max(np.abs(inverse-source[warm+6:])))
    assert error<1e-7
    fit=row['fit'];assert fit['valid_three_stable_pairs']
    poles=[]
    for center,width,radius in zip(fit['estimated_centers_hz'],fit['estimated_bandwidths_hz'],fit['pole_radii']):
        assert abs(width+np.log(radius)*rate/np.pi)<1e-6 and 0<radius<1
        z=radius*np.exp(2j*np.pi*center/rate);poles.extend([z,z.conjugate()])
    estimated=np.real(np.poly(poles));y=audio-np.mean(audio);y/=np.sqrt(np.mean(y*y))
    design=np.stack([y[6-k:len(y)-k] for k in range(1,7)],axis=1)
    residual=y[6:]+design@estimated[1:]
    normal=design.T@residual
    normalized=float(np.max(np.abs(normal))/(np.linalg.norm(design)*np.linalg.norm(y[6:])))
    assert normalized<1e-8
    center_error=float(np.max(np.abs(np.array(fit['estimated_centers_hz'])-case['formants'])))
    width_error=float(np.max(np.abs(np.array(fit['estimated_bandwidths_hz'])-case['bandwidths'])))
    assert center_error==fit['max_center_error_hz'] and width_error==fit['max_bandwidth_error_hz']
    if case['kind']=='noise':
        assert fit['broadband_predeclared_pass']==(center_error<=50 and width_error<=80)
    else:assert fit['broadband_predeclared_pass'] is None
    checks.append({'id':case['id'],'inverse_excitation_max_error':error,'normalized_normal_equation_error':normalized})
result={'passed':True,'cases':len(checks),'checks':checks,
        'scope':'Independent inverse-filter recurrence, source reconstruction, pole stability/width consistency, least-squares normal equations and saved metric checks. Native-only numerical validation; no neural learning or perceptual result.'}
(root/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='checks'}),flush=True)
