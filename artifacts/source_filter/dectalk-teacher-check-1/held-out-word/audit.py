"""Check donor controls, plan coverage and nearest-word scoring from archived outputs."""
import hashlib
from pathlib import Path
import json
from collections import defaultdict

out=Path(__file__).resolve().parent
rows=json.loads((out/"results.json").read_text())
assert len(rows)==72 and len({(r["target"],r["donor"],r["control"],r["rate"]) for r in rows})==72
digests=defaultdict(set)
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
for r in rows:
    assert r["nearest"]==min(r["distances"],key=r["distances"].get)
    assert r["donor"]!=r["target"] and len(r["distances"])==8
    control=r["control"]
    p=out/r["target"]/r["donor"]/control/"audio.wav"
    if control=="src":
        digests[r["onset"]].add(digest(p))
    if control=="end":
        digests[r["donor"]].add(digest(p))
assert len(digests)==8 and all(len(hashes)==1 for hashes in digests.values())
for name in ("see","she","fee","tea"):
    reference=out.parent/"fitted/stabilized"/name/"11/audio.wav"
    assert digests[name]=={digest(reference)}
for arm in ("mix","src","end"):
    g=[r for r in rows if r["control"]==arm]
    print(arm, {target:sum(r["correct"] for r in g if r["target"]==target) for target in ("sigh","shy","fie","tie")})
for arm,field in (("src","onset"),("end","donor")):
    g={(r[field],r["rate"]):r["nearest"]==r[field] for r in rows if r["control"]==arm}
    print(arm,"matches own word across rates",sum(g.values()),len(g))
