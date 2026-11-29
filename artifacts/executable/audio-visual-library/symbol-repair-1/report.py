import json
from pathlib import Path
import itertools
out=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
traces=read(out.parent/'symbol-traces-1/audit.json')
rows=read(out/'results.json')
plan=read(out/'plan.json')
assert len(rows)==len(plan['cases'])*2==6
alphabet='ABCD'
for t in traces:
    assert {r['message'] for r in t['results']}==set(alphabet)|{a+b for a,b in itertools.product(alphabet,repeat=2)}
lines=['# Single-symbol errors and one-attempt repair','',
       'Every controller from the previous prospective cohort was executed on all four individual symbols and sixteen ordered pairs. Observations come from rendered frame colors and timestamps. The trace decoder inverted the differential encoding across the entire observed message and checked pulse lengths, gap classes, continuity, and word boundaries. Programs stayed frozen.','',
       '| Original condition | Codebook seed | Requested → emitted singleton words that differed | Pairs consistent with singletons |',
       '|---|---:|---|---:|']
for t in traces:
    if t['accepted']:continue
    mismatches=', '.join(f"{c}: {w} → {'/'.join(t['single'].get(c,[]))}" for c,w in t['expected'].items() if t['single'].get(c)!=[w])
    pairs=sum(r.get('matches_singletons',False) for r in t['results'])
    lines.append(f"| {t['arm']} | {t['seed']} | {mismatches} | {pairs}/16 |")
lines.extend(['','| Repair condition | First-attempt verified programs | Additional message checks on accepted programs |','|---|---:|---:|'])
for arm in plan['arms']:
    group=[r for r in rows if r['arm']==arm]
    extra=[v for r in group for v in r['extra']]
    for r in group:
        c=next(c for c in plan['cases'] if c['seed']==r['seed'] and c['parent_arm']==r['parent'])
        d=out/arm/f"{r['parent']}-{r['seed']}"/'attempt-0'
        assert read(d/'messages.json')==c['chat']+[dict(role='user',content=c[arm])]
        g=read(d/'generation.json')
        assert g['temperature']==0 and g['seed']==98001 and g['max_tokens']==3600 and g['adapter'] is None
        assert g['generated_token_ids']==list(map(int,(d/'response.partial.txt.token_ids.jsonl').read_text().splitlines()))
    lines.append(f"| {arm} | {sum(r['passed'] for r in group)}/{len(group)} | {sum(extra)}/{len(extra)} |")
lines.extend(['','Both repair arms saw the prior request, the prior answer, a development failure notification and the same request to check symbol encoding. The feedback arm additionally saw four observed singleton outputs. The model received no pair results, corrected code or sealed results. Selection was retrospective. The three failed programs span only two codebooks, and the follow-up reused the old acceptance suite. The extra checks evaluate new messages drawn only for accepted repairs. This comparison can locate a failure and test corrective prompting, but does not establish weight-level learning or general repair ability.','',
              '[All 240 trace records](../symbol-traces-1/audit.json) · [Repair protocol](PROTOCOL.md) · [Compiled-program verdicts](results.json)'])
(out/'RESULTS.md').write_text('\n'.join(lines)+'\n')
