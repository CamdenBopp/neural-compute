"""Replay feature whitelists, vocabulary isolation and grouped split boundaries."""
import hashlib
import json
from pathlib import Path
import numpy as np
from representation_controls.features import vocabulary,view_tokens,encode,inputs,VIEWS

root=Path('artifacts/representation_controls/features-1')
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
plan=read(root/'plan.json');parent=Path(plan['parent_corpus']);corpus=read(parent/'corpus.json')
assert sha(parent/'corpus.json')==plan['parent_corpus_sha256']
assert sha(root/'features.npz')==plan['features_sha256'] and sha(root/'vocabulary.json')==plan['vocabulary_sha256']
for name,digest in plan['source_sha256'].items():assert sha(Path(name))==digest
data=np.load(root/'features.npz',allow_pickle=False);tokens={kind:[] for kind in VIEWS}
families={};semantic_splits={};raw_splits={};vocab=read(root/'vocabulary.json')
for index,(meta,row) in enumerate(zip(plan['rows'],corpus['rows'])):
    assert meta['id']==row['id'] and meta['family_id']==row['family']['id']
    families.setdefault(meta['family_id'],set()).add(meta['split'])
    semantic_splits.setdefault(meta['semantic_id'],set()).add(meta['split'])
    raw_splits.setdefault(row['machine_code_sha256'],set()).add(meta['split'])
    view=read(parent/row['id']/'views.json')
    np.testing.assert_array_equal(data['support'][index],np.array([[x/31,row['outputs'][x]/256] for x in [0,8,16,24]],np.float32))
    np.testing.assert_array_equal(data['targets'][index],np.array([row['outputs'][x]/256 for x in range(1,32,2)],np.float32))
    for kind in VIEWS:
        tokens[kind].append(view_tokens(view,kind));encoded=encode(tokens[kind][-1],vocab)
        length=int(data['lengths_'+kind][index]);assert length==len(encoded)
        np.testing.assert_array_equal(data['tokens_'+kind][index,:length],encoded)
        assert not np.any(data['tokens_'+kind][index,length:])
assert all(len(s)==1 for s in [*families.values(),*semantic_splits.values(),*raw_splits.values()])
expected=vocabulary([ts for kind in VIEWS for ts,row in zip(tokens[kind],plan['rows']) if row['split']=='train'])
assert expected==vocab
unknown={kind:{group:0 for group in ['train','validation','test']} for kind in VIEWS}
for kind in VIEWS:
    for group in ['train','validation','test']:
        indices=data['indices_'+group]
        assert indices.tolist()==[i for i,row in enumerate(plan['rows']) if row['split']==group]
        unknown[kind][group]=int(sum(np.sum(data['tokens_'+kind][i,:data['lengths_'+kind][i]]==1) for i in indices))
        assert unknown[kind][group]==plan['statistics'][kind][group]['unknown_tokens']
# Every hidden-c/source/compiler variant of a family must have identical I/O-only input.
for family in families:
    indices=[i for i,row in enumerate(plan['rows']) if row['family_id']==family]
    support,code,lengths=inputs(data,indices,'raw','io_only')
    assert not np.any(code) and np.all(lengths==1)
    np.testing.assert_array_equal(support,np.repeat(support[:1],len(indices),axis=0))
    for kind in VIEWS:
        masked,_,_=inputs(data,indices,kind,'code_only');assert not np.any(masked)
result={'passed':True,'builds':len(plan['rows']),'families':len(families),'vocabulary_size':len(vocab),
        'unknown_tokens':unknown,'no_truncation':True,'split_family_overlap':False,
        'numerical_only_code_and_length_side_channel':False,
        'scope':'Full feature/label reconstruction, training-only vocabulary, semantic/raw-byte grouping and input-mask audit. No neural model loaded or trained.'}
(root/'audit.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result),flush=True)
