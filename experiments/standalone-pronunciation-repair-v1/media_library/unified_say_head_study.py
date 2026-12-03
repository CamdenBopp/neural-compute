"""Matched controls for the loss, width, and style sharing of the acoustic head."""
import argparse
import json
from pathlib import Path
import tempfile

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
from mlx.utils import tree_flatten
import numpy as np

from . import unified_core as core
from . import unified_say_repair_eval as tests
from . import unified_say_train as study
from . import unified_say_voice as say

SEED = 658527


class StyleGroups(say.VoiceAdapter):
    def __init__(self, speakers):
        super().__init__(len(speakers))
        self.special = tuple(voice["name"] in tests.CONVERSATIONAL for voice in speakers)
        self.other_profile = nn.Sequential(nn.Linear(72+96,160), nn.GELU(),
                                           nn.Linear(160,core.BANDS*8+1))

    def profile_values(self, latent, speaker, speaker_id=None):
        x = mx.concatenate([latent, speaker], axis=-1)
        route = mx.array(self.special)[speaker_id]
        output = mx.where(route[:,None], self.profile(x), self.other_profile(x))
        return output[:,:-1].reshape(-1,core.BANDS,8), output[:,-1]


def widened(network):
    original = network.voice_adapter.profile
    width = original.layers[0].weight.shape[0]
    expanded = nn.Sequential(nn.Linear(72+96,2*width), nn.GELU(), nn.Linear(2*width,core.BANDS*8+1))
    layer = expanded.layers[0]
    layer.weight = mx.concatenate([original.layers[0].weight,layer.weight[width:]],axis=0)
    layer.bias = mx.concatenate([original.layers[0].bias,layer.bias[width:]],axis=0)
    out = expanded.layers[-1]
    out.weight = mx.concatenate([original.layers[-1].weight,mx.zeros_like(out.weight[:,width:])],axis=1)
    out.bias = original.layers[-1].bias
    network.voice_adapter.profile = expanded


def classifier_input(spectra):
    bands = spectra[:,:128].reshape(-1,32,4,8,6).mean(axis=(2,4))
    center = bands - bands.mean(axis=(1,2),keepdims=True)
    scale = mx.sqrt(mx.mean(center**2,axis=(1,2),keepdims=True)+.045)
    return (center / scale).reshape(len(spectra),-1)


def projection(spectra):
    return mx.array(core.interpolate(spectra,core.SPEECH_FRAMES).astype(np.float32))


def prepare_classifier(arrays, refs, vocabulary, out, steps):
    observer = nn.Sequential(nn.Linear(32*8,192),nn.GELU(),nn.Linear(192,len(vocabulary)))
    def loss(model, x, words):
        return nn.losses.cross_entropy(model(classifier_input(x)),words,reduction="mean")
    gradient = nn.value_and_grad(observer,loss)
    opt = optim.Adam(.0012)
    rng = np.random.default_rng(SEED+1)
    for i in range(steps):
        selected = rng.integers(len(arrays[0]),size=144)
        target = projection(arrays[3][selected])
        error, gradients = gradient(observer,target,mx.array(arrays[0][selected,1]))
        opt.update(observer,gradients)
        mx.eval(observer.parameters(),opt.state,error)
    test = [r for r in refs if r["name"] in tests.CONVERSATIONAL]
    expected = np.concatenate([r["ids"][:,1] for r in test])
    spectra = projection(np.concatenate([r["spectra"] for r in test]))
    accuracy = float(np.mean(np.array(observer(classifier_input(spectra))).argmax(axis=1)==expected))
    observer.freeze()
    observer.save_weights(str(out/"spectral-observer.safetensors"))
    study.dump(out/"observer-check.json",dict(training_steps=steps, heldout_words=len(expected),
                                              heldout_conversational_accuracy=accuracy))
    print("Frozen word observer",accuracy,"on",len(expected),"held-out conversational words",flush=True)
    return observer


def condition(net, data, observer=None):
    ids, flags, voice, target, expected = data
    spectrum,duration = net.named_speech(ids,flags,voice)
    residual = spectrum-target
    temporal = residual[:,:,1:]-residual[:,:,:-1]
    frequencies = residual[:,1:,:]-residual[:,:-1,:]
    result = mx.mean(residual**2)+.55*mx.mean(temporal**2)+.12*mx.mean(frequencies**2)+.22*mx.mean(
        (duration-expected)**2)
    if observer is not None:
        token = nn.losses.cross_entropy(observer(classifier_input(spectrum)),ids[:,1],reduction="mean")
        result = result + .035*token
    return result


def verify_same_start(initial, arms, arrays):
    test = [mx.array(x[:256]) for x in arrays[:3]]
    y,d = initial.named_speech(*test)
    for key, model in arms.items():
        a,b = model.named_speech(*test)
        assert bool(mx.allclose(a,y,atol=0.00004,rtol=0.00001).item()), key
        assert bool(mx.allclose(b,d,atol=0.00004,rtol=0.00001).item()), key


def render(out, eval_refs, arms, vocabulary):
    rows = tests.load(eval_refs/"reference.json")
    for key, net in arms.items():
        folder=out/key
        folder.mkdir()
        for row in rows:
            audio = folder/(row["uid"]+".wav")
            say.emit(net,row["text"],vocabulary,row["voice_index"],audio)
            row["files"][key]=str(audio)
    study.dump(out/"audio.json",rows)


def run(checkpoint, bank, eval_refs, steps, observer_steps):
    out = Path(tempfile.mkdtemp(prefix="say-head-study-",dir=checkpoint.parent.parent))
    print("Run directory",out,flush=True)
    vocab = tests.load(checkpoint.parent/"vocabulary.json")
    inventory = tests.load(checkpoint.parent/"voices.json")
    stats = tests.load(bank/"collection.json")
    stats = [r for voice in inventory for r in stats if r["name"] == voice["name"]]
    assert len(inventory) == len(stats)
    arrays, intervals, refs = study.bank(bank,vocab,stats)
    for file, rows in (("vocabulary.json",vocab),("voices.json",inventory)):
        study.dump(out/file,rows)
    study.dump(out/"protocol.json",dict(
        starting_checkpoint=str(checkpoint), steps=steps, observer_steps=observer_steps, seed=SEED,
        identical="Training bank, 128 words per update, draws, regular loss, learning-rate schedule",
        losses="Baseline acoustic objective vs same loss plus 0.035 × frozen word classifier cross entropy",
        capacity="160 vs 320 internal channels in spectral residual profile; eight time knots unchanged",
        sharing="Separate residual profiles for eight conversational and 52 other voices, initialized as identical copies",
        frozen="Original shared backbone, CAD, 3D, temporal speech decoder; only named-voice adapter parameters vary",
        heldout="Six new prompts on eight conversational voices; Whisper confirms alternating three on all eight",
    ))
    mx.random.seed(SEED)
    original = say.SayVoice(len(vocab),len(inventory))
    original.load_weights(str(checkpoint))
    arms = {}
    for label in ("matched","word-loss","wide","split-style"):
        n = say.SayVoice(len(vocab),len(inventory))
        if label == "split-style":
            n.voice_adapter = StyleGroups(inventory)
        n.load_weights(str(checkpoint),strict=label!="split-style")
        if label == "split-style":
            n.voice_adapter.other_profile.update(n.voice_adapter.profile.parameters())
        if label == "wide":
            widened(n)
        arms[label]=n
    verify_same_start(original,arms,arrays)
    def param(net):
        return sum(p.size for _,p in tree_flatten(net.voice_adapter.parameters()))
    study.dump(out/"adapter-sizes.json",{key:param(net) for key,net in arms.items()})

    observer = prepare_classifier(arrays,refs,vocab,out,observer_steps)
    def objective(label):
        auxiliary = observer if label=="word-loss" else None
        return lambda net,data: condition(net,data,auxiliary)
    optimizers = {}
    grad = {}
    for key, net in arms.items():
        net.freeze()
        net.voice_adapter.unfreeze()
        optimizers[key] = optim.Adam(.00042)
        grad[key] = nn.value_and_grad(net,objective(key))
    rng = np.random.default_rng(SEED)
    for step in range(1,steps+1):
        selected = rng.integers(len(inventory),size=128)
        first,count = intervals[selected].T
        indices = first+(rng.random(len(selected))*count).astype(int)
        data = tuple(mx.array(x[indices]) for x in arrays[:3])+(projection(arrays[3][indices]),
                                                               mx.array(arrays[4][indices],dtype=mx.float32))
        losses = {}
        for key,net in arms.items():
            loss,g = grad[key](net,data)
            optimizers[key].update(net,g)
            mx.eval(net.trainable_parameters(),optimizers[key].state,loss)
            losses[key]=loss.item()
        if step==steps*3//5:
            for opt in optimizers.values():
                opt.learning_rate=.00019
        if step%300==0 or step==steps:
            row=dict(step=step,**losses)
            print(row,flush=True)
            with (out/"training.jsonl").open("a") as log:
                log.write(json.dumps(row)+"\n")
    fixed = {n:p for n,p in tree_flatten(original.parameters()) if not n.startswith("voice_adapter.")}
    for label,net in arms.items():
        params=dict(tree_flatten(net.parameters()))
        assert all(bool(mx.array_equal(params[key],value).item()) for key,value in fixed.items())
        net.save_weights(str(out/(label+".safetensors")))
    render(out,eval_refs,{"starting":original,**arms},vocab)
    study.dump(out/"complete.json",dict(steps=steps,geometry_unchanged=True))


if __name__ == "__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("checkpoint",type=Path)
    cli.add_argument("bank",type=Path)
    cli.add_argument("eval_refs",type=Path)
    cli.add_argument("--steps",type=int,default=1500)
    cli.add_argument("--observer-steps",type=int,default=980)
    args=cli.parse_args()
    run(args.checkpoint,args.bank,args.eval_refs,args.steps,args.observer_steps)
