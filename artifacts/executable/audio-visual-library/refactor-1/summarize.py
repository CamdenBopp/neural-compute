from collections import defaultdict
import json
from pathlib import Path
out=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
summary=defaultdict(list)
rows=read(out/'audit.json')
for r in rows:
    summary[r['arm']].append(r['passed'])
loop=read(out/'explicit-loop/results.json')
assert len(loop)==4
summary['explicit-loop']=[r['passed'] for r in loop]
jobs=read(out/'plan.json')['jobs']
lines=['# Source organization and visual reuse','',
       'The frozen model was asked to reorganize a previously verified audio program. Its new source moved codewords and timings into named settings but still contained 16 separate pulse calls. A mechanical control named the three timings. A supplemental experimenter-written example used one data-driven pulse loop. Each alternative reproduced the PCM bytes of the original on its six archived acceptance messages. The visual test required new words of lengths three through five and new timing values.','',
       '| Source shown | Previously failed targets (62000, 62001) | Fresh targets (72000, 72001) |','|---|---|---|']
for arm,values in summary.items():
    assert len(values)==4
    marks=['pass' if value else 'fail' for value in values]
    lines.append(f"| {arm} | {', '.join(marks[:2])} | {', '.join(marks[2:])} |")
checks=[v for r in rows for v in r['extra_checks']]
lines.extend(['',f'Each pass required two development and four sealed visual messages. Across accepted programs in the original three arms, {sum(checks)}/{len(checks)} additional matched messages passed. The two original-source failures were reused after verifying exact prompt identity. Only the final two targets were fresh. The old programs failed when the expected symbol gaps changed from 83 ms; both fresh tasks retained that symbol gap and changed other settings. These cohorts also differ in codewords. They cannot isolate a timing-specific cause.','',
              'A separate native control copied the four requested codewords and three durations into the explicit loop and passed all eight development messages. This checks that the supplied loop can express all four targets. It provides no model credit.','',
              'All arms use the same frozen weights, supplied pulse renderer and greedy generation budget. Example size, representation and code structure differ. The model received an explicit request to refactor; the one-loop template was written by the experimenter after inspecting the model’s refactored source. Neither the template nor the strategy can be credited to autonomous abstraction discovery.','',
              '[Protocol](PROTOCOL.md) · [Source checks](source-gate.json) · [Primary generation and replay](audit.json) · [Loop supplement](explicit-loop/results.json) · [Native binding control](explicit-loop/native-binding.json)'])
(out/'RESULTS.md').write_text('\n'.join(lines)+'\n')
