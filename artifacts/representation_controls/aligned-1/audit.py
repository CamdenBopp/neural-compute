"""Audit aligned views, grouped splits and deliberately ambiguous I/O tasks."""
from collections import defaultdict, Counter
import hashlib
import json
from pathlib import Path
import numpy as np
from representation_controls.corpus import text_bytes,decoded,ir_views,normalize_operands

root=Path('artifacts/representation_controls/aligned-1')
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
plan=read(root/'plan.json');corpus=read(root/'corpus.json')
assert corpus['complete'] and len(corpus['rows'])==324
for name,digest in plan['source_sha256'].items():assert sha(Path(name))==digest
families=defaultdict(list);semantics=defaultdict(list);byte_ids=defaultdict(set);splits=Counter()
ir_graph_pairs=0
for row in corpus['rows']:
    directory=root/row['id'];views=read(directory/'views.json')
    assert sha(directory/'views.json')==row['views_sha256']
    assert row['inputs']==list(range(32))
    family=row['family'];assert family in plan['families']
    expected=[family['a']*x+family['b']+(row['c'] if x%2 else 0) for x in range(32)]
    assert row['outputs']==expected
    assert row['c'] in [-7,0,5] and row['optimization'] in ['O0','O2','Oz']
    assert row['variant'] in ['expression','branch']
    for index in range(4):assert read(directory/f'command-{index}.json')['returncode']==0
    raw=text_bytes((directory/'program.o').read_bytes())
    assert raw.hex()==views['machine_code_hex']
    assert hashlib.sha256(raw).hexdigest()==row['machine_code_sha256']
    instructions=decoded((directory/'disassembly.txt').read_text(),raw)
    assert instructions==views['decoded_instructions']
    assert normalize_operands(instructions)==views['normalized_operands']
    ir,graph=ir_views((directory/'program.ll').read_text())
    assert ir==views['llvm_ir'] and graph==views['data_flow']
    all_model_views=json.dumps(views)
    for forbidden in [str(root),'program.c','family-',row['semantic_id']]:assert forbidden not in all_model_views
    ids={n['id'] for n in graph['nodes']};assert len(ids)==len(graph['nodes'])
    assert all(e['from'] in ids and e['to'] in ids for e in graph['edges'])
    families[family['id']].append(row);semantics[row['semantic_id']].append(row)
    byte_ids[row['machine_code_sha256']].add(row['semantic_id']);splits[family['split']]+=1
    ir_graph_pairs+=1
assert all(len(v)==1 for v in byte_ids.values()),'Same raw instruction bytes assigned incompatible semantic IDs'
ambiguities=[]
for identity,rows in families.items():
    assert len(rows)==18 and len({r['family']['split'] for r in rows})==1
    assert len({tuple(r['outputs'][x] for x in plan['support_inputs']) for r in rows})==1
    for x in plan['query_inputs']:assert len({r['outputs'][x] for r in rows})==3
    ambiguities.append({'family':identity,'split':rows[0]['family']['split'],
                        'shared_support_outputs':[rows[0]['outputs'][x] for x in plan['support_inputs']],
                        'distinct_query_functions':3,'builds':18})
for identity,rows in semantics.items():
    assert len(rows)==6 and len({r['family']['split'] for r in rows})==1
    assert {(r['variant'],r['optimization']) for r in rows}=={(v,o) for v in plan['variants'] for o in plan['optimization_levels']}
    assert len({tuple(r['outputs']) for r in rows})==1
optimization_variation={}
for variant in plan['variants']:
    counts=[]
    for rows in semantics.values():counts.append(len({r['machine_code_sha256'] for r in rows if r['variant']==variant}))
    optimization_variation[variant]={'semantic_functions':len(counts),'different_bytes_across_optimizations':sum(n>1 for n in counts)}
result={'passed':True,'builds':324,'semantic_functions':54,'families':18,'build_splits':dict(splits),
        'native_input_checks_recorded':corpus['native_input_checks'],'view_pairs_checked':ir_graph_pairs,
        'exact_raw_instruction_fingerprints':len(byte_ids),'optimization_variation':optimization_variation,
        'io_only_information_control':{'exact_query_success_ceiling':1/3,'minimum_mean_squared_error_original_units':float(np.var([-7.,0.,5.])),
                                     'assumption':'Balanced hidden c and numerical-only input: the four support pairs plus query x. No task text, family metadata, source, code, ID or other c-correlated side channel.'},
        'ambiguous_families':ambiguities,
        'scope':'Artifact/schema, execution-record consistency, exact compiled-view reconstruction, split and information-bound audit. No new neural model or emulator; native agreement was checked during collection, not rerun here.'}
(root/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:v for k,v in result.items() if k!='ambiguous_families'}),flush=True)
