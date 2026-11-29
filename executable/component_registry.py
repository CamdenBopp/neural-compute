"""Load source-preserving verified function bundles in dependency order."""
import hashlib
import json
from pathlib import Path


def load_bundle(entry):
    nodes=[];loaded=set();active=set()
    def visit(path):
        path=Path(path).resolve()
        if path in active:raise ValueError('Cyclic component dependency')
        if path in loaded:return
        if len(active)>=16:raise ValueError('Component dependency depth exceeds 16')
        source=(path/'function.c').read_bytes();digest=hashlib.sha256(source).hexdigest()
        if digest!=path.name:raise ValueError('Component source integrity check failed')
        observations=[json.loads(item.read_text()) for item in sorted((path/'observations').glob('*.json'))]
        if not observations or not all(item['passed']==item['total'] and not item['function_modified'] for item in observations):
            raise ValueError('Component lacks passing source-preserving probes')
        root=observations[0]
        for item in observations[1:]:
            if any(item.get(key)!=root.get(key) for key in ['contract','signature','dependencies']):
                raise ValueError('Component observations disagree on their interface')
        active.add(path)
        for dependency in root.get('dependencies',[]):visit(dependency)
        active.remove(path);loaded.add(path)
        nodes.append({'entry':str(path),'sha256':digest,'source':source.decode(),'observations':observations})
    visit(entry)
    return {'source':'\n\n'.join(node['source'] for node in nodes),'nodes':nodes,'root':nodes[-1]['observations'][0]}
