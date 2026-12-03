"""Discover reusable byte programs in image lessons and test them on PCM audio."""
import collections
import itertools
import json
import tempfile
import wave
from pathlib import Path

import mlx.core as mx
import mlx.nn as nn
import mlx.optimizers as optim
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1] / 'artifacts' / 'invented-routines'
NAMES = ('add37', 'xor91', 'rotate_left_1', 'multiply_5', 'swap_nibbles', 'gray_encode')
U = np.arange(256, dtype=np.uint16)
OPS = np.array([U+37, U^91, (U<<1)|(U>>7), U*5, (U<<4)|(U>>4), U^(U>>1)], dtype=np.uint8)
BASE = tuple((i,) for i in range(len(OPS)))
PAD = len(OPS)
WIDTH = 6
SEEDS = (1729, 3709, 7919)
PROBES = np.random.default_rng(10492).choice(256, 32, replace=False).astype(np.uint8)
EVAL = np.arange(256, dtype=np.uint8)


def execute(program, x):
    for op in program:
        x = OPS[op, x]
    return x


def features(y):
    return np.unpackbits(np.asarray(y, dtype=np.uint8), axis=-1).astype(np.float32)*2-1


def encode(programs):
    result = np.full((len(programs), WIDTH), PAD)
    for i, p in enumerate(programs):
        result[i, :len(p)] = p
    return result


def lookup_examples(programs):
    return features(np.stack([execute(p, PROBES) for p in programs]))


def model():
    return nn.Sequential(nn.Linear(256,128), nn.Tanh(), nn.Linear(128,WIDTH*(PAD+1)))


def train(net, programs, epochs, seed):
    x, y = mx.array(lookup_examples(programs)), mx.array(encode(programs))
    opt = optim.Adam(learning_rate=.002)
    def loss(net, a, b):
        logits = net(a).reshape(-1,PAD+1)
        return nn.losses.cross_entropy(logits,b.reshape(-1),reduction='mean')
    grad = nn.value_and_grad(net,loss)
    rng = np.random.default_rng(seed)
    for _ in range(epochs):
        for batch in np.array_split(rng.permutation(len(programs)),max(1,len(programs)//48)):
            _,g = grad(net,x[mx.array(batch)],y[mx.array(batch)])
            opt.update(net,g)
            mx.eval(net.parameters(),opt.state)


def probabilities(net, seen):
    logits=net(mx.array(features(seen)[None,:])).reshape(WIDTH,PAD+1)
    return np.asarray(mx.softmax(logits,axis=-1))


def greedy(prob):
    program = []
    for token in prob.argmax(1):
        if token==PAD: break
        program.append(int(token))
    return tuple(program)


def search(seen, prob, library, cap, fuel):
    # Breadth-first by number of calls. The same frozen neural predictor ranks
    # continuations from a parent. Macro scores average primitive log likelihood.
    vocab = BASE + tuple(library)
    logs = np.log(np.maximum(prob,1e-9))
    order = {}
    for pos in range(WIDTH):
        options = [p for p in vocab if pos+len(p)<=WIDTH]
        order[pos] = sorted(options,key=lambda p:-np.mean([logs[pos+j,k] for j,k in enumerate(p)]))
    queue = collections.deque([((), PROBES, ())])
    known = {PROBES.tobytes()}
    attempts = ops = 0
    while queue:
        prefix, prev, calls = queue.popleft()
        for token in order[len(prefix)]:
            if attempts==cap or ops+len(token)>fuel: return None, (), attempts, ops
            pred = execute(token,prev)
            attempts += 1
            ops += len(token)
            key = pred.tobytes()
            if key in known: continue
            p = prefix+token
            route = calls+(token,)
            if key==seen.tobytes(): return p,route,attempts,ops
            known.add(key)
            if len(p)<WIDTH: queue.append((p,pred,route))
    return None, (), attempts, ops


def substitute(seq, word):
    out=[]; i=0
    while i<len(seq):
        if seq[i:i+len(word)]==word:
            out.append(word); i+=len(word)
        else:
            out.append((seq[i],)); i+=1
    return out


def mine(solutions):
    # A definition costs its body plus a symbol. Mint at most one callable
    # routine, and only when verified programs become shorter after paying it.
    candidates={p[i:i+n] for p in solutions for n in (2,3,4)
                for i in range(len(p)-n+1)}
    gains={c:sum(len(p)-len(substitute(p,c)) for p in solutions)-len(c)-1 for c in candidates}
    if not gains:return (),0
    word=max(sorted(candidates),key=gains.get)
    return (word,) if gains[word]>0 else (),max(0,gains[word])


def task_sets(rng, motif, forbidden):
    # Image lessons use wrappers on one side. Audio tasks wrap both sides.
    wrappers=[p for n in (1,2) for p in itertools.product(range(PAD),repeat=n)]
    def unique(pool,limit):
        seq=[]
        for i in rng.permutation(len(pool)):
            p=pool[i]
            signature=execute(p,EVAL).tobytes()
            if signature in forbidden:continue
            forbidden.add(signature); seq.append(p)
            if len(seq)==limit:break
        assert len(seq)==limit
        return seq
    lessons=unique([w+motif for w in wrappers]+[motif+w for w in wrappers],36)
    tests=unique([(a,)+motif+(b,) for a,b in itertools.product(range(PAD),repeat=2)],24)
    return lessons,tests


def media_inputs():
    y,x=np.indices((64,64))
    image=((x*3+y*5+(x//8)*23) % 256).astype(np.uint8)
    t=np.arange(8192)/8192
    pcm=np.rint(128+50*np.sin(2*np.pi*110*t)+36*np.sin(2*np.pi*220*t)+25*np.sin(2*np.pi*330*t)).astype(np.uint8)
    # Both lesson interfaces supply the same calibration ramp in the medium.
    # Blind score also tests the media payload and exhaustive byte semantics.
    image[0,:32]=PROBES
    pcm[:32]=PROBES
    return image,pcm


def record_search(p, inp, net, library, cap, fuel):
    target=execute(p,inp)
    seen=target.ravel()[:32]
    prog,calls,n,f=search(seen, probabilities(net,seen),library,cap,fuel)
    success=prog is not None and np.array_equal(execute(prog,EVAL),execute(p,EVAL)) and np.array_equal(execute(prog,inp),target)
    return dict(success=success,program=prog,calls=calls,candidates=n,primitive_calls=f)


def write_wav(path, pcm):
    with wave.open(str(path),'wb') as out:
        out.setparams((1,1,8192,0,'NONE','not compressed'))
        out.writeframes(pcm.tobytes())


def run():
    ROOT.mkdir(exist_ok=True)
    out=Path(tempfile.mkdtemp(prefix='discovery-',dir=ROOT))
    plan=dict(seeds=SEEDS, primitives=NAMES,objective='Induce one anonymous reusable byte routine from verified image lessons; transfer to held-out audio tasks. Withhold entire input/output functions, not just media files.',
              split='One hidden random three-op motif per curriculum. 36 unique one-sided training transforms and 24 unique two-sided audio transforms per seed. 32 byte probes embedded in each medium, its full payload and all 256 possible bytes scored.',
              search='Same neural predictor, exact 1100 attempted program extension cap and 1300 primitive execution cap per transfer task. All arms share acquisition, capped at 10000 of each per task. Charge failed tasks full candidate cap for capped-cost statistic.',
              controls='No macro, learned macro, equal-length random macro, and an oracle supplied the planted motif. Compression may decline to add a macro. No target prompts name a skill. Program order learned from generic supervision only.',
              internalization='Primitive-only one-shot decoding from same base checkpoint, then 60 epochs on verified image solutions vs 60 epochs on unrelated programs of matched lengths, exact semantic evaluation on held-out audio. No library, search, or repair at test.',
              limitations='Underlying domain explicitly shared 8-bit scalar transforms, calibration coordinates, reversible primitive vocabulary, fixed search depth and one macro slot. Hidden recurrence planted by experimenter. Search uses homegrown deterministic byte interpreter.')
    (out/'protocol.json').write_text(json.dumps(plan,indent=2))
    image,pcm=media_inputs()
    Image.fromarray(image).save(out/'image-input.png')
    write_wav(out/'audio-input.wav',pcm)
    rows=[]
    for seed in SEEDS:
        rng=np.random.default_rng(seed)
        mx.random.seed(seed)
        motif=tuple(map(int,rng.choice(PAD,3,replace=False)))
        forbidden=set()
        lessons,tests=task_sets(rng,motif,forbidden)
        # Generic prior sees neither test/lesson functions nor the planted trigram.
        generic=[]
        while len(generic)<1800:
            n=int(rng.integers(1,7))
            p=tuple(map(int,rng.integers(PAD,size=n)))
            if motif in [p[i:i+3] for i in range(len(p)-2)] or execute(p,EVAL).tobytes() in forbidden:continue
            generic.append(p)
        net=model(); train(net,generic,5,seed)
        ckpt=out/f'base-{seed}.safetensors'; net.save_weights(str(ckpt))
        history=[]; verified=[]
        for p in lessons:
            r=record_search(p,image,net,(),10000,10000)
            history.append(dict(task=p,**r))
            if r['success']:verified.append(r['program'])
        library,gain=mine(verified)
        libpath=out/f'library-{seed}.json'
        libpath.write_text(json.dumps(dict(routines=library,compression_gain=gain,verified_images=len(verified)),indent=2))
        library=tuple(tuple(p) for p in json.loads(libpath.read_text())['routines'])
        sham=()
        if library:
            while True:
                c=tuple(map(int,rng.integers(PAD,size=len(library[0]))))
                if all(not np.array_equal(execute(c,EVAL),execute(w,EVAL)) for w in (motif,*library)):
                    sham=(c,); break
        tasks=[]
        for p in tests:
            arms={name:record_search(p,pcm,net,lib,1100,1300) for name,lib in
                  [('none',()),('mined',library),('sham',sham),('oracle',(motif,))]}
            tasks.append(dict(task=p,arms=arms))
        def direct(net,p):
            guess=greedy(probabilities(net,execute(p,pcm)[:32]))
            return bool(np.array_equal(execute(guess,EVAL),execute(p,EVAL)))
        controls=[]
        for p in verified:
            while True:
                control=tuple(map(int,rng.integers(PAD,size=len(p))))
                if execute(control,EVAL).tobytes() not in forbidden:break
            controls.append(control)
        direct_results={name:[direct(net,p) for p in tests] for name in ('base',)}
        for name,corpus in [('unrelated',controls),('distilled',verified)]:
            net.load_weights(str(ckpt))
            if corpus:train(net,corpus,60,seed)
            net.save_weights(str(out/f'{name}-{seed}.safetensors'))
            direct_results[name]=[direct(net,p) for p in tests]
        for i,r in enumerate(tasks):
            r['direct']={name:result[i] for name,result in direct_results.items()}
        row=dict(seed=seed,planted=motif,library=library,sham=sham,compression=gain,lessons=history,tests=tasks,
                 generic_programs=generic,unrelated_programs=controls)
        rows.append(row)
        example=next((r for r in tasks if r['arms']['mined']['success'] and any(len(t)>1 for t in r['arms']['mined']['calls'])),None)
        if example and verified:
            write_wav(out/f'audio-reuse-{seed}.wav',execute(example['arms']['mined']['program'],pcm))
            Image.fromarray(execute(verified[0],image)).save(out/f'image-lesson-{seed}.png')
        (out/'results.json').write_text(json.dumps(rows))
        print(seed,'acquired',len(verified),'macro',library,'planted',motif,'search',
              {a:sum(t['arms'][a]['success'] for t in tasks) for a in tasks[0]['arms']},
              'one-shot',{a:sum(v) for a,v in direct_results.items()},flush=True)
    totals={}
    for a in ('none','mined','sham','oracle'):
        g=[t['arms'][a] for r in rows for t in r['tests']]
        totals[a]=dict(solved=sum(t['success'] for t in g),tasks=len(g),
                       capped_candidates=sum(t['candidates'] if t['success'] else 1100 for t in g),
                       macro_solutions=sum(t['success'] and any(len(p)>1 for p in t['calls']) for t in g))
    totals['one_shot']={a:sum(t['direct'][a] for r in rows for t in r['tests']) for a in ('base','distilled','unrelated')}
    (out/'summary.json').write_text(json.dumps(totals,indent=2))
    print(out,totals,flush=True)


if __name__=='__main__':
    run()
