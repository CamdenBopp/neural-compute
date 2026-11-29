import json
from pathlib import Path

out=Path(__file__).resolve().parent
a=json.loads((out/'audit.json').read_text())
data=json.loads((out/'plan.json').read_text())
lines=['# Writing down current settings before adapting an audio routine','',
       'The frozen local model generated full C controllers for four fresh variable-width visual codebooks. In the two-stage arm, a separate call extracted current settings without seeing the audio example. Its raw response was appended verbatim after the example in the programming request. The direct arm saw the same request and source. A repetition control appended the original task’s encoding and timing sentences after the source. Each programming call had the same 3,600-token limit.','',
       '| Codebook seed | Audio symbol gap retained? | Settings note exact? | Direct | Repeated task text | Model note |',
       '|---|---|---|---|---|---|']
for j,n in zip(data['jobs'],a['notes'],strict=True):
    s=j['spec']
    outcomes=[next(r for r in a['rows'] if r['seed']==s['seed'] and r['arm']==arm) for arm in data['arms']]
    lines.append('| '+' | '.join([str(s['seed']),'yes' if s['symbol_gap_ms']==83 else 'no','yes' if n['exact'] else 'no']+['pass' if r['passed'] else r['stage']+' failure' for r in outcomes])+' |')
lines.extend(['','| Arm | Accepted tasks | Extra message checks on accepted programs | Generated C-response tokens |','|---|---:|---:|---:|'])
for arm in data['arms']:
    rs=[r for r in a['rows'] if r['arm']==arm]
    extra=[v for r in rs for v in r['extra_checks']]
    lines.append(f"| {arm} | {sum(r['passed'] for r in rs)}/4 | {sum(extra)}/{len(extra)} | {sum(r['tokens'] for r in rs)} |")
lines.extend(['',f"The note arm also spent {sum(n['extraction_tokens'] for n in a['notes'])} generated tokens across four extraction calls. It received no corrections, compiler feedback or retries. Extra messages and repeated arms are paired checks, not independent task families. Every accepted program passed two development and four sealed messages using the original independent decoder and finish check. All arms used the same supplied renderer and the same externally selected audio source. No weights changed. The repetition and note arms also place current information closer to generation and consume different amounts of context. Results concern short codebooks and one frozen model.",'','[Prospective protocol](PROTOCOL.md) · [Task and extraction prompts](plan.json) · [Audited decisions, costs and checks](audit.json)'])
(out/'RESULTS.md').write_text('\n'.join(lines)+'\n')
