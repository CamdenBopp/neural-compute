"""Check whether feedback depends on the toy generator's broadband excitation."""
import argparse
from pathlib import Path
import numpy as np

from .experiment import (analyzer, compressed, controller, denormalize, draw, infer,
                         inputs, measurements, normalize, plant, save, spectrum)
from .operator import Renderer


def run(root):
    summaries=[]
    for source in sorted(root.glob("feedback-seed-*")):
        if not (source/"results.json").is_file():
            continue
        seed=int(source.name.rsplit("-",1)[1])
        rng=np.random.default_rng(seed+104)
        renderer=Renderer(source/"resonance.safetensors",phase_seed=seed)
        model=analyzer()
        model.load_weights(str(source/"analyzer.safetensors"))
        repair=controller()
        repair.load_weights(str(source/"controller.safetensors"))
        targets,pitch=draw(rng,64,held=True,extrapolate=True)
        bias=rng.uniform(-.27,.27,size=targets.shape)
        profiles={}
        for breath in (1.,.2,.04,0.):
            estimates={}
            initial=plant(targets,bias)
            got_f0,envelopes=spectrum(renderer.audio(initial,pitch,breath=breath))
            for name, estimate in (("dsp",measurements(envelopes)),
                ("learned",denormalize(infer(model,compressed(envelopes))))):
                relative=np.abs(estimate-initial)/initial
                estimates[name]=dict(center_error=float(relative[:,:3].mean()),
                                     bandwidth_error=float(relative[:,3:].mean()))
            outcomes={}
            for policy in ("learned_dsp","learned_analyzer","proportional_learned","target_region_dsp"):
                command=targets.copy()
                adjustments=[]
                for _ in range(5):
                    actual=plant(command,bias)
                    f0,env=spectrum(renderer.audio(actual,pitch,breath=breath))
                    err=abs(normalize(actual)-targets)
                    adjustments.append(dict(mae=float(err.mean()),pitch=float((f0==pitch).mean()),
                        recovery=float(np.mean(np.all(err[:,:3]<=.05,axis=1)&np.all(err[:,3:]<=.10,axis=1)))))
                    estimate=(normalize(measurements(env)) if policy in ("learned_dsp","target_region_dsp")
                              else infer(model,compressed(env)))
                    missing=targets-estimate
                    if policy=="target_region_dsp":
                        update=np.sign(missing)*np.maximum(abs(missing)-np.array([.025]*3+[.05]*3),0)
                    elif policy=="proportional_learned":
                        update=.85*missing
                    else:
                        update=infer(repair,inputs(command,targets,estimate))
                    command=np.clip(command+np.clip(update,-.26,.26),-.33,1.33)
                outcomes[policy]=adjustments
            profiles[str(breath)]=dict(observers=estimates,arms=outcomes,
                                       initial_pitch=float((got_f0==pitch).mean()))
        summaries.append(dict(seed=seed,breath=profiles))
        print(seed,{b:{k:(round(v[-1]["mae"],3),v[-1]["recovery"]) for k,v in scores["arms"].items()}
                    for b,scores in profiles.items()},flush=True)
    assert len(summaries)==3
    save(root/"excitation-stress.json",summaries)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory",type=Path)
    args=parser.parse_args()
    run(args.directory)
