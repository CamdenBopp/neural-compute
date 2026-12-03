"""Reload the public learned kernel and verify a deterministic feedback case."""
from pathlib import Path
import json, numpy as np
from resonance_lab.experiment import analyzer, compressed, infer, normalize, plant
from resonance_lab.harmonic_feedback import from_harmonics
from resonance_lab.learned_inverse import invert
from resonance_lab.operator import Renderer

root=Path("artifacts/resonance/feedback-seed-40101")
oscillator=Renderer(root/"resonance.safetensors",phase_seed=40101)
prior=analyzer()
prior.load_weights(str(root/"sparse-analyzer.safetensors"))
target=normalize(np.array([[365,1820,3060,306,315,306]]))
bias=np.array([[.21,-.19,.18,-.24,.24,-.21]])
command=target.copy()
trace=[]
for _ in range(5):
    state=plant(command,bias)
    wave=oscillator.audio(state,[216],breath=0.)
    trace.append(float(np.mean(abs(normalize(state)-target))))
    features,harmonics=from_harmonics(wave)
    measured=invert(oscillator.kernel,harmonics,infer(prior,compressed(features)))
    command=np.clip(command+.83*np.clip(target-measured,-.28,.28),-.33,1.33)
assert trace[-1]<.01 and trace[-1]<trace[0]*.10,trace
print(json.dumps({"normalized_error_trace":trace,"external_tts_calls":0},indent=2))
