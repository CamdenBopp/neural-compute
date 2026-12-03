"""Test separate voiced and residual-noise controls against a shared spectral envelope."""
import argparse
from pathlib import Path

import numpy as np
from scipy.linalg import svd
from scipy.ndimage import gaussian_filter1d
from scipy.signal import resample_poly

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_say_timing as timing
from media_library import unified_speech_strategy as speech
from media_library import unified_speech_word_repair as repair

from .experiment import save
from .word_production import (AcousticProduction, BANDS, BANK, FFT, HARMONICS,
                              RATE, WIDTH, frame_features, sentence)

FRAMES = 65
TIMES = np.linspace(0, 1, FRAMES)
RANK = 96


def measured_controls(clip):
    baseline = frame_features(clip, TIMES)
    signal = resample_poly(clip, RATE, repair.RATE)
    size = 256
    window = np.hanning(size)
    weights = np.sqrt(window)
    centered = np.pad(signal, size//2)
    frames = np.lib.stride_tricks.sliding_window_view(centered, size)[
        np.rint(TIMES * (len(signal) - 1)).astype(int)]
    freq = np.fft.rfftfreq(FFT, 1/RATE)
    time = (np.arange(size) - size//2) / RATE
    meta = []
    for frame, old in zip(frames, baseline):
        _, f0, score = old[-3:]
        pitch = np.exp(f0)
        noise = frame
        harmonic = np.zeros_like(frame)
        if score > .32:
            carrier = 2*np.pi*time[:, None]*pitch*HARMONICS[HARMONICS*pitch<.47*RATE]
            design = np.concatenate([np.cos(carrier), np.sin(carrier)], axis=1)
            weighted = design * weights[:, None]
            gram = weighted.T@weighted
            regularized = gram + 0.4*np.eye(len(gram))
            coefficient = np.linalg.solve(regularized, weighted.T@(frame*weights))
            harmonic = design@coefficient
            noise = frame-harmonic
        tracks = []
        for lane in (harmonic, noise):
            spectrum = gaussian_filter1d(abs(np.fft.rfft(lane*window, n=FFT)),2.2)
            shape = np.interp(BANDS, freq, spectrum)
            log_shape = np.log(np.maximum(shape/max(np.mean(shape), 1e-7), .03))
            rms = np.sqrt(np.mean((lane*weights)**2)/np.mean(window))
            tracks.extend([*log_shape,np.log(max(rms,2e-5))])
        meta.append([*tracks, f0])
    return np.asarray(meta, dtype=np.float32)


class SplitProduction(AcousticProduction):
    def noise_frequencies(self, generator):
        return np.linspace(55, 3970, 166)

    def render_noise(self, count, phase_seed, envelope):
        generator = np.random.default_rng(phase_seed)
        noise_hz = self.noise_frequencies(generator)
        phases = generator.uniform(0, 1, len(noise_hz))
        n, gain = envelope(1, np.broadcast_to(noise_hz, (count, len(noise_hz))))
        raw = self.oscillator(np.arange(count)[:, None] / RATE * noise_hz + phases)
        noise = np.sum(raw * n, axis=1) / np.sqrt(np.maximum(.5 * np.sum(n*n, axis=1), 1e-8))
        return gain * noise

    def render(self, controls, count, phase_seed, *, resonant=True):
        clock=np.arange(count)/max(count-1,1)
        locations=np.linspace(0,1,len(controls))
        last=len(controls)-1
        point=clock*last
        left=np.floor(point).astype(int)
        right=np.minimum(left+1,last)
        mix=(point-left)[:,None]
        pitch=np.exp(np.interp(clock,locations,controls[:,-1])).clip(80,340)

        def envelope(lane, hz):
            start = lane*(WIDTH+1)
            bands=controls[:,start:start+WIDTH]
            extended=np.exp(bands.clip(-4,3))@self.smoothing.T
            j=np.floor(hz).astype(int).clip(0,extended.shape[1]-1)
            k=np.minimum(j+1,extended.shape[1]-1)
            ratio=(hz-j).clip(0,1)
            lo=extended[left[:,None],j]*(1-ratio)+extended[left[:,None],k]*ratio
            hi=extended[right[:,None],j]*(1-ratio)+extended[right[:,None],k]*ratio
            gain=np.exp(np.interp(clock,locations,controls[:,start+WIDTH])).clip(0,.4)
            return lo*(1-mix)+hi*mix,gain

        hfreq=pitch[:,None]*HARMONICS
        h,h_gain=envelope(0,hfreq)
        h*=hfreq<.49*RATE
        phase=np.cumsum(pitch)/RATE
        voiced=self.oscillator(phase[:,None]*HARMONICS)
        tone=np.sum(voiced*h,axis=1)/np.sqrt(np.maximum(.5*np.sum(h*h,axis=1),1e-8))
        return h_gain * tone + self.render_noise(count, phase_seed, envelope)


def run(out):
    out.mkdir(parents=True,exist_ok=False)
    samples=connected.samples(BANK/"connected-word-bank")
    keys=sorted(samples)
    descriptors=np.stack([measured_controls(timing.trim_unit(samples[key])) for key in keys])
    del samples
    mean=descriptors.mean(axis=0)
    scale=descriptors.reshape(-1,descriptors.shape[-1]).std(axis=0).clip(min=.08)
    centered=((descriptors-mean)/scale).reshape(len(keys),-1)
    u,s,v=svd(centered,full_matrices=False,lapack_driver="gesdd")
    coefficients=u[:,:RANK]*s[:RANK]
    basis=v[:RANK]
    np.savez_compressed(out/"split-controls.npz",keys=np.array(keys).astype(str),
                        coefficients=coefficients,basis=basis,mean=mean,scale=scale)
    reconstructed=(coefficients@basis).reshape(descriptors.shape)*scale+mean
    oracles=dict(zip(keys,descriptors))
    fitted=dict(zip(keys,reconstructed))
    previous=Path("artifacts/resonance/matched-word-1")
    source={row["uid"]:row for row in speech.load(BANK/"fresh-50/candidates.json")}
    engine=SplitProduction()
    result=[]
    for ordinal,row in enumerate(speech.load(previous/"audio.json")):
        uid=row["uid"]
        spec=source[uid]
        voice=spec["voice_index"]
        paths={k:row["files"][k] for k in ("recorded","say","descriptor-oracle")}
        for key,lookup in (("split-measured",oracles),("split-rank96",fitted)):
            wave=sentence(engine,spec,lambda word:lookup[voice,word],ordinal)
            path=out/f"{uid}-{key}.wav"
            repair.emit(path,wave)
            paths[key]=str(path)
        result.append(dict(row,files=paths))
        if ordinal%6==5:
            print(ordinal+1,"matched renders",flush=True)
    save(out/"audio.json",result)
    save(out/"protocol.json",dict(
        conditions=["recorded","descriptor-oracle","split-measured","split-rank96"],sentences=len(result),
        spectral_frames=FRAMES,rank=RANK,training_word_voice_cells=len(keys),
        retained_variance=float(np.sum(s[:RANK]**2)/np.sum(s*s)),
        controls="Offline regularized harmonic fit separates voiced and residual-noise envelopes. "
                 "Each source is generated by the learned sine table and shaped by the same learned resonance kernel.",
        caveat="The measured condition receives oracle acoustic descriptors, not a text predictor. "
               "The rank-96 condition retrieves learned acoustic coefficients, not audio. All use identical reference word timings. "
               "The split-vs-original comparison also changes frame density and the harmonic roll-off; it does not isolate just the source split.",
        tts_inference_calls=0, recorded_samples_in_synthesis=0))


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("out",type=Path)
    run(p.parse_args().out)
