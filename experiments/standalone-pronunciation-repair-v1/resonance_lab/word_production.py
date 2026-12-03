"""Compare recorded words and word-trained neural waveform production on matched sentences."""
import argparse
from pathlib import Path
from time import perf_counter

import mlx.core as mx
import mlx.nn as nn
import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.signal import resample_poly

from media_library import unified_speech_connected_words as connected
from media_library import unified_speech_say_timing as timing
from media_library import unified_speech_strategy as speech
from media_library import unified_speech_word_repair as repair
from primitives import load_model, oscillate

from .experiment import infer, save, train
from .operator import RATE, Renderer, coordinate

BANK = Path("artifacts/unified-model/word-clarity-1")
RESONANCE = Path("artifacts/resonance/feedback-seed-40101/resonance.safetensors")
WIDTH = 32
FRAMES = 43
SEED = 67230
FFT = 512
HARMONICS = np.arange(1,65)
NOISE_HZ = np.linspace(78,3970,166)
BANDS = np.linspace(0,RATE/2,WIDTH)
TIMES = np.linspace(0,1,FRAMES)


def frame_features(clip, positions=TIMES):
    clip=resample_poly(clip,8192,11025)
    frame_length=256
    padding=np.pad(clip,(frame_length//2,frame_length//2))
    indices=np.rint(np.asarray(positions)*(len(clip)-1)).astype(int)
    windows=np.lib.stride_tricks.sliding_window_view(padding,frame_length)[indices]
    band_freq=np.fft.rfftfreq(FFT,1/RATE)
    period=np.arange(round(RATE/340),round(RATE/80)+1)
    lag=np.zeros((len(windows),len(period)))
    for i,step in enumerate(period):
        front,back=windows[:,:-step],windows[:,step:]
        lag[:,i]=np.sum(front*back,axis=1)/np.maximum(np.linalg.norm(front,axis=1)*np.linalg.norm(back,axis=1),1e-7)
    maxima=(lag[:,1:-1]>=lag[:,:-2])&(lag[:,1:-1]>lag[:,2:])
    best=np.max(np.where(maxima,lag[:,1:-1],0),axis=1)
    eligible=maxima&(lag[:,1:-1]>=np.maximum(.42,.9*best[:,None]))
    selected=np.argmax(eligible,axis=1)+1
    pitch=np.where(eligible.any(axis=1),RATE/period[selected],145.)
    voicing=np.clip((best-.40)/.45,0,1)
    rms=np.sqrt(np.mean(windows**2,axis=1))
    voicing*=np.clip((rms-.002)/.01,0,1)
    spectrum=np.abs(np.fft.rfft(windows*np.hanning(frame_length),n=FFT,axis=1))
    # The teacher extracts an envelope, while the synthesizer uses learned oscillator
    # amplitudes. The waveform phases never enter the learned voice training targets.
    smooth=gaussian_filter1d(spectrum,4,axis=1)
    bands=np.array([np.interp(BANDS,band_freq,f) for f in smooth])
    bands=np.log(np.maximum(bands/np.maximum(bands.mean(axis=1,keepdims=True),1e-6),.035))
    return np.column_stack([bands,np.log(np.maximum(rms,2e-5)),np.log(pitch),voicing])


def network(inputs):
    return nn.Sequential(nn.Linear(inputs,144),nn.GELU(),nn.Linear(144,144),nn.GELU(),nn.Linear(144,WIDTH+3))


def encoding(vocab,voices,word,voice,position=TIMES):
    pos=np.asarray(position)
    tags=np.broadcast_to(np.r_[np.eye(len(vocab))[vocab.index(word)],np.eye(len(voices))[voices.index(voice)]],
                          (len(pos),len(vocab)+len(voices)))
    return np.column_stack([tags,pos,pos**2,pos**3,abs(pos-.5)]).astype(np.float32)


def materials(samples,vox,vocab):
    examples,truth,lookup,lengths=[],[],{},{}
    for word in vocab:
        for voice in vox:
            clip=timing.trim_unit(samples[voice,word])
            features=frame_features(clip)
            examples.append(encoding(vocab,vox,word,voice))
            truth.append(features)
            lookup[voice,word]=features
            lengths[voice,word]=len(clip)
    return np.concatenate(examples),np.concatenate(truth),lookup,lengths


def fit(samples,vox,vocab,directory,name):
    x,y,_,_=materials(samples,vox,vocab)
    mean=y.mean(axis=0)
    scale=y.std(axis=0).clip(min=.08)
    learned=network(x.shape[-1])
    loss=train(learned,x,(y-mean)/scale,4300,lr=.0022)
    learned.save_weights(str(directory/f"{name}.safetensors"))
    np.savez(directory/f"{name}-normalization.npz",mean=mean,scale=scale)
    print(name,"trained on",len(samples),"word/voice clips;",round(loss,5),flush=True)
    return learned,mean,scale


class AcousticProduction:
    def __init__(self):
        self.table=oscillate(load_model(Path("artifacts/compute.safetensors")),np.arange(4097)/4096)
        self.kernel=Renderer(RESONANCE)
        self.kernel.refresh()
        detuning=coordinate(np.arange(RATE//2+1)[:,None],BANDS[None,:],np.full(WIDTH,145.))
        basis=np.interp(detuning,self.kernel.grid,self.kernel.response).clip(.00001)**4
        basis*=np.abs(np.arange(RATE//2+1)[:,None]-BANDS[None,:])<270
        self.smoothing=basis/np.maximum(basis.sum(axis=1,keepdims=True),1e-12)

    def oscillator(self,phase):
        return np.interp((phase%1)*4096,np.arange(4097),self.table)

    def render(self, controls, count, phase_seed, *, resonant=True, phase_override=None,
               noise_time=None, noise_frequencies=NOISE_HZ):
        clock=np.arange(count)/max(count-1,1)
        positions=np.linspace(0,1,len(controls))
        gain,pitch,voicing=(np.interp(clock,positions,controls[:,i]) for i in (-3,-2,-1))
        pitch=np.exp(pitch).clip(80,340)
        phase=np.cumsum(pitch/RATE) if phase_override is None else phase_override
        hfreq=pitch[:,None]*HARMONICS
        knot_envelopes=(np.exp(controls[:,:WIDTH]) @ self.smoothing.T) if resonant else None
        last=len(controls)-1
        boundaries=np.clip((clock*last).astype(int),0,last)
        fraction=clock*last-boundaries
        next_row=np.minimum(boundaries+1,last)

        def weight(frequencies):
            if knot_envelopes is None:
                index=frequencies/(RATE/2)*(WIDTH-1)
                envelopes=np.exp(controls[:,:WIDTH])
            else:
                index=frequencies
                envelopes=knot_envelopes
            i=np.floor(index).astype(int).clip(0,envelopes.shape[-1]-1)
            j=np.minimum(i+1,envelopes.shape[-1]-1)
            sub=(index-i).clip(0,1)
            f=(1-sub)*envelopes[boundaries[:,None],i]+sub*envelopes[boundaries[:,None],j]
            g=(1-sub)*envelopes[next_row[:,None],i]+sub*envelopes[next_row[:,None],j]
            return f*(1-fraction[:,None])+g*fraction[:,None]

        harmonic=weight(hfreq)*(hfreq<.49*RATE) / np.sqrt(HARMONICS)
        h=self.oscillator(phase[:,None]*HARMONICS)
        voiced=np.sum(h*harmonic,axis=1)/np.sqrt(np.maximum(.5*np.sum(harmonic**2,axis=1),1e-8))
        noise=weight(np.broadcast_to(noise_frequencies,(count,len(noise_frequencies))))
        phase_seed=np.random.default_rng(phase_seed).uniform(0,1,len(noise_frequencies))
        clock_noise=np.arange(count)/RATE if noise_time is None else noise_time
        raw=self.oscillator(clock_noise[:,None]*noise_frequencies+phase_seed)
        breath=np.sum(raw*noise,axis=1)/np.sqrt(np.maximum(.5*np.sum(noise**2,axis=1),1e-8))
        return np.exp(gain).clip(0,.30)*(voicing.clip(0,1)*voiced+(1-voicing.clip(0,1))*breath)


def word_windows(spans):
    half=round(.004*repair.RATE)
    for i,(first,last) in enumerate(spans):
        left=half if i and spans[i-1][1]==first else 0
        right=half if i+1<len(spans) and spans[i+1][0]==last else 0
        yield first-left,last+right,left,right


def sentence(production,row,controls,case_index,*,resonant=True):
    sample_count = row.get("samples")
    if sample_count is None:
        sample_count = len(speech.audio(row["reference"]))
    output=np.zeros(sample_count)
    words=repair.tokenise(row["text"])
    assert len(words)==len(row["intervals"])
    for i,(word,(start,stop,left,right)) in enumerate(zip(words,word_windows(row["intervals"]))):
        params=controls(word)
        target=production.render(params,max(8,round((stop-start)*RATE/repair.RATE)),
                                 SEED+case_index*100+i,resonant=resonant)
        normalized=resample_poly(target,11025,8192)
        unit=np.pad(normalized,(0,max(0,stop-start-len(normalized))))[:stop-start].copy()
        for width,back in ((left*2,False),(right*2,True)):
            width=width or round(.002*repair.RATE)
            fade=.5-.5*np.cos(np.linspace(0,np.pi,width))
            if back:
                unit[-width:]*=fade[::-1]
            else:
                unit[:width]*=fade
        output[start:stop]+=unit
    return repair.normalized(output)


def run(out,count):
    out.mkdir(parents=True,exist_ok=False)
    seed=np.random.default_rng(SEED)
    mx.random.seed(SEED)
    vocab,_=repair.inventory()
    voices=sorted(speech.load(BANK/"voices.json"))
    recordings={"connected":connected.samples(BANK/"connected-word-bank"),"isolated":repair.units(BANK)}
    models={k:fit(v,voices,vocab,out,k) for k,v in recordings.items()}
    observed=materials(recordings["connected"],voices,vocab)[2]
    production=AcousticProduction()
    archive=BANK/"fresh-50"
    source=speech.load(archive/"candidates.json")
    # Draw the same number of short, medium and long examples, with no repeat texts.
    choices=[]
    for group in ("short","medium","long"):
        group_rows=[row for row in source if row["group"]==group]
        chosen=seed.choice(len(group_rows),size=min(count//3,len(group_rows)),replace=False)
        choices.extend(group_rows[i] for i in chosen)
    manifest=[]
    started=perf_counter()
    for j,row in enumerate(choices):
        uid=row["uid"]
        voice=row["voice_index"]
        result=dict(uid=uid,text=row["text"],voice=row["voice"],group=row["group"],intervals=row["intervals"],
            files={"recorded":row["files"][row["plans"]["connected"]],"say":row["reference"]})
        for key,(network_,mean,scale) in models.items():
            predict=lambda word:infer(network_,encoding(vocab,voices,word,voice))*scale+mean
            audio=sentence(production,row,predict,j)
            file=out/f"{uid}-neural-{key}.wav"
            repair.emit(file,audio)
            result["files"]["neural-"+key]=str(file)
        oracle=sentence(production,row,lambda word:observed[voice,word],j)
        file=out/f"{uid}-descriptor-oracle.wav"
        repair.emit(file,oracle)
        result["files"]["descriptor-oracle"]=str(file)
        manifest.append(result)
        if j%6==5:
            print(j+1,"/",len(choices),"matched speech renders",flush=True)
    save(out/"audio.json",manifest)
    save(out/"protocol.json",dict(cases=len(manifest),seed=SEED,render_seconds=perf_counter()-started,
        tts_inference_calls=0,phoneme_recording_lookups_at_neural_inference=0,
        clock="The same cached reference timing for every condition.",
        neural="Word identity, known voice and word position predicted bands, pitch, energy and voicing. Phase from shared learned sine. Resonance kernel reused for spectral interpolation.",
        matched_recordings="Raw connected clips used for previous baseline and offline training targets only.",
        oracle="Precomputed acoustic descriptors from the connected clips directly drive the same waveform synthesis; waveform samples and phases are never replayed in this arm.",
        scope="New sentences over a fixed known vocabulary and familiar voices. No text-to-phoneme generalization."))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("out",type=Path)
    cli.add_argument("--count",type=int,default=24)
    args=cli.parse_args()
    run(args.out,args.count)
