"""Generate independent state-covering messages and replay archived visual executables."""
from collections import deque
import json
from pathlib import Path
import sys

from executable.controller_transfer import sha
from executable.runtime import execute
from executable.topology_verifier import verify

out = Path(__file__).resolve().parent
study = out.parent/"weight-transfer"
primary = out.parent.parent/"weight-transfer-1"
def read(path):
    return json.loads(path.read_text())
def save(path, value):
    with path.open("x") as stream:
        json.dump(value,stream,indent=2)
        stream.write("\n")

def transition(spec, state, symbol):
    slot = 4 * state + "ABCD".index(symbol)
    return state ^ (spec["codebook"][symbol].count("1") % 2), 1 << slot

def coverage(spec, messages):
    mask = 0
    for message in messages:
        state = 0
        for symbol in message:
            state, bit = transition(spec,state,symbol)
            mask |= bit
    return mask.bit_count()

def cover(spec, alphabet):
    queue = deque([(0,0,"")])
    visited = {(0,0)}
    while queue:
        state, mask, word = queue.popleft()
        if mask == 255:
            return word
        for c in alphabet:
            next_state, bit = transition(spec,state,c)
            pair = next_state, mask|bit
            if pair not in visited:
                visited.add(pair)
                queue.append((*pair,word+c))
    raise ValueError("Unreachable case")

def prepare():
    jobs = []
    for job in read(primary/"plan.json")["jobs"]:
        spec = job["spec"]
        probes = []
        for alphabet in ("ABCD","DCBA"):
            word = cover(spec,alphabet)
            while word in job["dev"]+job["sealed"]+probes:
                word += alphabet[0]
            assert len(word) <= job["bound"] and coverage(spec,[word]) == 8
            probes.append(word)
        jobs.append(dict(seed=spec["seed"], messages=probes, dev_cases=coverage(spec,job["dev"]),
                         sealed_cases=coverage(spec,job["sealed"]), spec=spec))
    save(out/"plan.json",jobs)

def run(actor):
    parent = primary if actor=="base" else study
    assert read(parent/f"{actor}-status.json")["state"]=="complete"
    target = out/actor
    target.mkdir()
    lookup = {j["seed"]:j for j in read(out/"plan.json")}
    rows = []
    for r in read(parent/actor/"results.json"):
        seed,context = r["seed"],r["context"]
        module = parent/actor/context/str(seed)/"attempt-0/program.wasm"
        j = lookup[seed]
        observations = []
        if module.exists():
            for i,msg in enumerate(j["messages"]):
                case = target/context/str(seed)/str(i)
                execution = execute(module,msg,case,seed=seed)
                verdict = verify(case,j["spec"],msg,execution)
                save(case/"verification.json",verdict)
                observations.append(verdict["passed"])
        rows.append(dict(seed=seed,context=context,accepted=r["passed"],checks=observations,
                         module=sha(module) if module.exists() else None))
    save(target/"results.json",rows)

if __name__=="__main__":
    if sys.argv[1]=="prepare":
        prepare()
    else:
        run(sys.argv[1])
