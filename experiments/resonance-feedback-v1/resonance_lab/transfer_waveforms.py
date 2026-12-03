"""Test frozen resonance weights against a different filter topology on concrete signals."""
import argparse
from pathlib import Path

import numpy as np
from scipy.signal import freqz,iirpeak

from primitives import load_model,oscillate,write_audio

from .experiment import save
from .operator import Renderer,coordinate

PROJECTS = (
    {"label":"musical_resonator","rate":16000,"center":1840,"width":120,
     "frequencies":[1080,1600,1720,1780,1840,1900,1960,2160,2480]},
    {"label":"radio_baseband_filter","rate":48000,"center":9300,"width":420,
     "frequencies":[6300,8300,8880,9090,9300,9510,9720,10300,12300]},
)


def amplitude(wave,rate,frequencies):
    clock=np.arange(len(wave))/rate
    phases=2*np.pi*clock[:,None]*np.asarray(frequencies)
    return 2*np.abs(np.exp(-1j*phases).T@wave)/len(wave)


def run(root):
    rows=[]
    osc=load_model(Path("artifacts/compute.safetensors"))
    table=oscillate(osc,np.arange(4097)/4096)
    phases=np.linspace(.10,.90,9)
    for directory in sorted(root.glob("feedback-seed-*")):
        synth=Renderer(directory/"resonance.safetensors")
        synth.refresh()
        for index,project in enumerate(PROJECTS):
            rate,center,width=(project[k] for k in ("rate","center","width"))
            frequencies=np.asarray(project["frequencies"])
            amps=np.array([.10,.12,.11,.09,.11,.10,.095,.11,.10])
            z=coordinate(frequencies,center,width)
            mask=np.interp(z,synth.grid,synth.response).clip(0)
            clock=np.arange(rate//2)/rate
            position=(clock[:,None]*frequencies+phases)%1
            learned_surface=np.interp(position*4096,np.arange(4097),table)
            observed=amplitude(learned_surface@(amps*mask),rate,frequencies)
            b,a=iirpeak(center,center/width,fs=rate)
            _,response=freqz(b,a,worN=frequencies,fs=rate)
            expected=abs(response)*amps
            error=np.abs(20*np.log10(np.maximum(observed,1e-8)/np.maximum(expected,1e-8)))
            rows.append(dict(seed=int(directory.name.rsplit("-",1)[1]),condition=project,
                 learned_amplitudes=observed.tolist(),native_iir_amplitudes=expected.tolist(),
                 db_error=error.tolist(),median_db_error=float(np.median(error)),
                 learned_in_band_to_far_out_db=float(20*np.log10(observed[4]/max(observed[[0,-1]]))),
                 native_in_band_to_far_out_db=float(20*np.log10(expected[4]/max(expected[[0,-1]])))))
            if index==0 and directory.name.endswith("40101"):
                write_audio(root/"musical-resonator.wav",learned_surface@(amps*mask),rate)
    save(root/"independent-filter-transfer.json",rows)
    print({r["condition"]["label"]:round(r["median_db_error"],3) for r in rows[-2:]},flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("directory",type=Path)
    run(cli.parse_args().directory)
