import json
from pathlib import Path
out=Path(__file__).resolve().parent
actor="mixed-7102"
rows=json.loads((out/actor/"results.json").read_text())
assert len(rows)==16
lines=["# Development-selected fallback across devices","","For the second mixed-width seed, reuse the other device's proposal only after the primary proposal fails on the requested device. Selection sees the original prompt and two development messages. We recorded the decision before evaluating four sealed and four newly randomized messages on that device.","","| Requested device | Passed on first proposal | Passed after fallback | Total proposals | Generated tokens charged to policy | Held-out messages passed by selected programs |","|---|---:|---:|---:|---:|---:|"]
for medium in ("audio","visual"):
    group=[r for r in rows if r["medium"]==medium]
    assert len(group)==8
    for r in group:
        a=r["attempts"]
        assert len(a) in (1,2) and a[0]["proposal"]==medium
        if len(a)==2:
            assert a[0]["development"]!=[True,True] and a[1]["proposal"]!=medium
        if r["winner"]:
            assert a[-1]["development"]==[True,True] and r["winner"]==a[-1]["proposal"] and len(r["checks"])==8
    passed=[r for r in group if len(r["checks"])==8 and all(r["checks"])]
    checked=sum(len(r["checks"]) for r in group)
    lines.append(f"| {medium} | {sum(r['winner']==medium for r in passed)}/8 | {len(passed)}/8 | {sum(len(r['attempts']) for r in group)} | {sum(a['tokens'] for r in group for a in r['attempts']):,} | {sum(sum(r['checks']) for r in group)}/{checked} |")
lines+=["","The cost column charges the full generation length of each archived proposal used, even when its source failed to compile. Both directions reuse the same underlying eight codebooks and model generations. The harness supplied the alternative request and mapped it back to the requested device. The individual tasks had already been examined. These counts measure the benefit of a software fallback on this cohort; comparison with a second same-device proposal at the same budget and prospective evaluation remain open.","","[All selection decisions and evaluations](mixed-7102/results.json) · [Recorded protocol](PROTOCOL.md)"]
(out/"RESULTS.md").write_text("\n".join(lines)+"\n")
print("\n".join(lines[6:8]))
