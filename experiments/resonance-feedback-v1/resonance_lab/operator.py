"""Render with a learned oscillator and one reusable learned resonance kernel."""
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import numpy as np

from primitives import load_model, oscillate

RATE = 8192
SAMPLES = 2048
STEP = RATE // SAMPLES
BINS = np.arange(1, SAMPLES//2)
FREQ = BINS*STEP
WEIGHTS = np.array([1.00, .84, .68],dtype=np.float32)
FLOOR = .04
LOW = np.array([270,1000,2180,75,75,75],dtype=np.float32)
HIGH = np.array([820,1960,3340,320,320,320],dtype=np.float32)
SPAN = HIGH-LOW
PLANT_LOW = LOW - [100,190,160,30,30,30]
PLANT_HIGH = HIGH + [125,155,145,95,95,95]


def kernel_network():
    return nn.Sequential(nn.Linear(1,32),nn.Tanh(),nn.Linear(32,32),nn.Tanh(),nn.Linear(32,1))


def teacher_kernel(normalized):
    detuning=normalized/np.maximum(1-normalized,1e-10)
    return 1/np.sqrt(1+detuning**2)


def coordinate(frequency,centers,widths):
    delta=np.abs(frequency-centers)
    return delta/(delta+.5*widths)


def teacher_shape(states, frequency=FREQ):
    states=np.asarray(states)
    z=coordinate(np.asarray(frequency)[...,None],states[...,None,:3],states[...,None,3:])
    return FLOOR + teacher_kernel(z) @ WEIGHTS


def normalize(states):
    return (np.asarray(states)-LOW)/SPAN


def denormalize(states):
    return LOW+SPAN*np.asarray(states)


class Renderer:
    """Additive synthesis. FFT and the analytic filter exist in the evaluator only."""
    def __init__(self, resonance=None, *, phase_seed=42, primitive=Path("artifacts/compute.safetensors")):
        self.kernel=kernel_network()
        if resonance is not None:
            self.kernel.load_weights(str(resonance))
        self.sine=load_model(primitive)
        # Sample the existing learned oscillator once. Integer accumulator addresses
        # make the synthesis basis exactly periodic over the evaluation segment.
        table=oscillate(self.sine,np.arange(SAMPLES)/SAMPLES).astype(np.float32)
        phases=np.random.default_rng(phase_seed).integers(SAMPLES,size=len(BINS))
        positions=(np.arange(SAMPLES)[:,None]*BINS+phases)%SAMPLES
        self.basis=np.ascontiguousarray(table[positions].T)
        self.grid=np.linspace(0,1,2049,dtype=np.float32)
        self.response=None

    def refresh(self):
        self.response=np.asarray(self.kernel(mx.array(self.grid[:,None]))).reshape(-1)

    def gains(self, states, frequency=FREQ):
        if self.response is None:
            self.refresh()
        states=np.asarray(states)
        z=coordinate(np.asarray(frequency)[...,None],states[...,None,:3],states[...,None,3:])
        learned=np.interp(z,self.grid,self.response)
        return FLOOR + np.maximum(learned,0) @ WEIGHTS

    def audio(self, states, pitch, *, voiced=True, breath=1.):
        states=np.atleast_2d(states)
        pitches=np.broadcast_to(np.asarray(pitch),(len(states),))
        if np.any(pitches%STEP) or np.any(pitches<64) or np.any(pitches>252):
            raise ValueError("Pitch must be a multiple of the test resolution within 64–252 Hz")
        if not np.isfinite(breath) or not 0 <= breath <= 1:
            raise ValueError("Breath must be between zero and one")
        gain=self.gains(states)
        if voiced:
            harmonic=(FREQ[None,:]%pitches[:,None])==0
            gain=gain*(breath+harmonic*22/np.sqrt(np.maximum(FREQ[None,:]/pitches[:,None],1)))
        else:
            gain=gain*breath
        wave=np.ascontiguousarray(gain,dtype=np.float32) @ self.basis
        return .075*wave/np.maximum(np.sqrt(np.mean(wave**2,axis=1,keepdims=True)),1e-6)
