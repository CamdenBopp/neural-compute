"""Training-only vocabulary and explicit model-input views for aligned code."""
import argparse
from collections import Counter
from datetime import datetime,timezone
import json
from pathlib import Path
import re
import tarfile
import numpy as np
from representation_controls.corpus import sha,save,SUPPORT,QUERIES

PARENT=Path('artifacts/representation_controls/aligned-1')
VIEWS=('raw','decoded','normalized','ir','graph')
VOCABULARY_SIZE=1024
TOKEN_CAP=8192
OUTPUT_SCALE=256.

def lexical(text):
    result=[]
    for match in re.finditer(r'0x[0-9a-fA-F]+|[A-Za-z_.$]+|[0-9]|[^\s]',text):
        token=match[0]
        result.extend(['lex:hex',*['lex:'+c for c in token[2:].lower()]] if token.startswith('0x') else ['lex:'+token])
    return result

def view_tokens(view,kind):
    if kind=='raw':return ['byte:'+str(b) for b in bytes.fromhex(view['machine_code_hex'])]
    if kind in ['decoded','normalized']:
        rows=view['decoded_instructions'] if kind=='decoded' else view['normalized_operands']['instructions']
        return lexical(' '.join('<instruction> '+r['mnemonic']+' '+r['operands'] for r in rows))
    if kind=='ir':
        ir=view['llvm_ir']
        return lexical('<arguments> '+' '.join(ir['arguments'])+' '.join('<instruction> '+line for line in ir['instructions']))
    if kind=='graph':
        graph=view['data_flow'];parts=[]
        for node in graph['nodes']:
            parts.append('<node> '+str(node['id'])+' '+node['kind']+' '+node.get('opcode','')+' '+node['text'])
        for edge in graph['edges']:
            parts.append('<edge> '+str(edge['from'])+' '+edge['kind']+' '+str(edge['to']))
        return lexical(' '.join(parts))
    raise ValueError('Unknown representation')

def vocabulary(training_tokens):
    # The byte alphabet is fixed public syntax, not inferred from test files.
    result={'<PAD>':0,'<UNK>':1,**{'byte:'+str(b):b+2 for b in range(256)}}
    terms=sorted({t for tokens in training_tokens for t in tokens if not t.startswith('byte:')})
    for token in terms:result[token]=len(result)
    if len(result)>VOCABULARY_SIZE:raise ValueError('Fixed embedding vocabulary capacity exceeded')
    return result

def encode(tokens,vocab):
    if not tokens or len(tokens)>TOKEN_CAP:raise ValueError('Empty or over-cap representation; do not truncate')
    return np.array([vocab.get(t,1) for t in tokens],dtype=np.int32)

def inputs(data,indices,kind,mode):
    indices=np.asarray(indices)
    if mode not in ['io_only','code_only','code_and_io']:raise ValueError('Unknown conditioning mode')
    support=np.array(data['support'][indices],copy=True)
    if mode=='code_only':support.fill(0)
    if mode=='io_only':
        code=np.zeros((len(indices),1),np.int32);lengths=np.ones(len(indices),np.int32)
    else:
        if kind not in VIEWS:raise ValueError('Choose code representation')
        lengths=data['lengths_'+kind][indices]
        code=data['tokens_'+kind][indices,:int(np.max(lengths))]
    return support,code,lengths

def prepare(root):
    root=Path(root)
    corpus=json.loads((PARENT/'corpus.json').read_text());audit=json.loads((PARENT/'audit.json').read_text())
    assert corpus['complete'] and audit['passed']
    rows=corpus['rows'];family_ids=sorted({r['family']['id'] for r in rows if r['family']['split']=='train'})
    selected=np.random.default_rng(67292).permutation(len(family_ids))[-3:]
    validation={family_ids[int(i)] for i in selected}
    split=[('test' if r['family']['split']=='test' else 'validation' if r['family']['id'] in validation else 'train') for r in rows]
    tokens={kind:[] for kind in VIEWS}
    for row in rows:
        path=PARENT/row['id']/'views.json'
        assert sha(path)==row['views_sha256']
        view=json.loads(path.read_text())
        for kind in VIEWS:tokens[kind].append(view_tokens(view,kind))
    vocab=vocabulary([ts for kind in VIEWS for ts,group in zip(tokens[kind],split) if group=='train'])
    root.mkdir(parents=True,exist_ok=False)
    save(root/'vocabulary.json',vocab)
    data={'support':np.array([[[x/31,r['outputs'][x]/OUTPUT_SCALE] for x in SUPPORT] for r in rows],dtype=np.float32),
          'targets':np.array([[r['outputs'][x]/OUTPUT_SCALE for x in QUERIES] for r in rows],dtype=np.float32),
          'query_x':np.array(QUERIES,dtype=np.float32)[:,None]/31}
    statistics={}
    for name in ['train','validation','test']:data['indices_'+name]=np.array([i for i,s in enumerate(split) if s==name],dtype=np.int32)
    for kind in VIEWS:
        encoded=[encode(ts,vocab) for ts in tokens[kind]]
        lengths=np.array([len(v) for v in encoded],dtype=np.int32)
        matrix=np.zeros((len(rows),int(np.max(lengths))),dtype=np.int32)
        for index,value in enumerate(encoded):matrix[index,:len(value)]=value
        data['tokens_'+kind]=matrix;data['lengths_'+kind]=lengths
        statistics[kind]={name:{'builds':int(len(data['indices_'+name])),
                                'tokens':int(sum(lengths[i] for i in data['indices_'+name])),
                                'unknown_tokens':int(sum(np.sum(encoded[i]==1) for i in data['indices_'+name])),
                                'maximum_tokens':int(max(lengths[i] for i in data['indices_'+name]))}
                          for name in ['train','validation','test']}
    np.savez_compressed(root/'features.npz',**data)
    plan={'registered_utc':datetime.now(timezone.utc).isoformat(),'parent_corpus':str(PARENT),
          'parent_corpus_sha256':sha(PARENT/'corpus.json'),'parent_audit_sha256':sha(PARENT/'audit.json'),
          'source_sha256':{str(p):sha(p) for p in Path('representation_controls').glob('*.py')},
          'embedding_capacity':VOCABULARY_SIZE,'actual_vocabulary':len(vocab),'token_cap':TOKEN_CAP,
          'output_scale':OUTPUT_SCALE,'vocabulary_sha256':sha(root/'vocabulary.json'),'features_sha256':sha(root/'features.npz'),
          'validation_family_rule':'Three of twelve original training families, selected by seeded67292permutation; original test families unchanged.',
          'rows':[{'id':r['id'],'family_id':r['family']['id'],'semantic_id':r['semantic_id'],'split':s,
                   'variant':r['variant'],'optimization':r['optimization']} for r,s in zip(rows,split)],
          'statistics':statistics,
          'model_input_whitelist':['support[4,2] unless code-only','selected code tokens and lengths unless numerical-only','query_x'],
          'scope':'Native feature preparation, no model training. PAD0/UNK1; fixed public byte alphabet; other vocabulary built only from training views across all formats. Digits/hex digits split to retain unseen numbers without injecting their true parameter values. All tokens retained; over-cap views fail instead of truncating.',
          'limitations':'Graph serialized as tokens for a future common sequence backbone, not a specialized GNN. Equal model capacity will not imply equal sequence length, active parameters or FLOPs. Vocabulary is shared across training formats, not learned from test data. Labels/IDs/paths/splits are metadata, never input features.'}
    save(root/'plan.json',plan)
    with tarfile.open(root/'source.tar.gz','w:gz') as archive:
        for name in plan['source_sha256']:archive.add(name,arcname=name)
    print(json.dumps({'vocabulary':len(vocab),'build_splits':dict(Counter(split)),
                      'maximum_lengths':{kind:int(np.max(data['lengths_'+kind])) for kind in VIEWS},'neural_models':0}),flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--root',type=Path,required=True);args=parser.parse_args();prepare(args.root)
