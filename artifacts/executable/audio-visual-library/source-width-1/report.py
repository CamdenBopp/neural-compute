from pathlib import Path
import json
out=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text())
a=read(out/'audit.json')
rows=read(out/'results.json')
lines=['# Varying the audio example’s pulse count','',
       'Four previously tested visual requests were held fixed while the audio reference used three, four or five pulses per character. The two modified sources were created mechanically from the verified original. All three audio sources passed six PCM message checks under their respective specifications. New programming calls used identical greedy settings and independent conversations. Width four reused the four original direct proposals after verifying exact prompt identity.','',
       '| Visual task | Required lengths, A–D | Emitted with 3-bit example | With 4-bit example | With 5-bit example |',
       '|---|---|---|---|---|']
for seed in dict.fromkeys(r['seed'] for r in rows):
    rs=[next(r for r in rows if r['seed']==seed and r['width']==w) for w in (3,4,5)]
    def group(m):return ', '.join(str(m.get(c,'?')) for c in 'ABCD')
    lines.append('| '+' | '.join([str(seed),group(rs[0]['expected'])]+[group(r['counts']) for r in rs])+' |')
lines.extend(['',f"Changing from three to five pulses in the source produced {a['rises']} increased output counts, {a['falls']} decreases, {a['ties']} ties and {a['missing']} unavailable comparisons. Whole-program successes out of four were "+', '.join(str(a['passed'].get(str(w),0)) for w in (3,4,5))+' in order of increasing source width. Correct length can still accompany incorrect bit values or timing. The sixteen paired measurements share four codebooks and three conditions. These are descriptive observations rather than independent replicates.','',
              'At the prior four-bit width, all erroneous lengths had been four. The manipulated references also change bit patterns, comments, program size and generation context. Any change in an emitted length can be attributed to varying the supplied source under deterministic inference, but pulse count alone is not uniquely isolated. The original outcomes and all failing modules are retained.','',
              '[Registered comparison](PROTOCOL.md) · [Candidate programs, singleton counts and per-task outcomes](results.json) · [Independent replay audit](audit.json)'])
(out/'RESULTS.md').write_text('\n'.join(lines)+'\n')
