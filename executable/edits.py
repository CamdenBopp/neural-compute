"""Strict atomic application of model-proposed literal C edits; no fuzzy fixes."""
import json
import re

INSTRUCTION='''Return one fenced json object with this schema: {"edits":[{"search":"exact existing text","replace":"replacement text"}]}. Use at most 8 edits. Each nonempty search must occur exactly once in the CURRENT SOURCE at the point it is applied. Edits are applied sequentially and atomically; any invalid edit rejects the entire proposal. Use valid JSON string escaping for newlines. Do not return the entire C program, a diff, or prose. You must propose the actual code changes; the harness performs no automatic corrections.'''


def apply_edits(source,response):
    blocks=re.findall(r'```json\s*\n(.*?)```',response,re.S|re.I)
    proposal=json.loads(blocks[-1] if blocks else response.strip())
    if not isinstance(proposal,dict) or set(proposal)!={'edits'}:raise ValueError('Return an object with only the edits key')
    edits=proposal['edits']
    if not isinstance(edits,list) or not 1<=len(edits)<=8:raise ValueError('Provide 1 to 8 literal edits')
    current=source;applied=[]
    for index,edit in enumerate(edits):
        if not isinstance(edit,dict) or set(edit)!={'search','replace'} or not all(isinstance(edit[key],str) for key in edit):
            raise ValueError('Each edit requires only string search and replace fields')
        search,replacement=edit['search'],edit['replace']
        if not search or search==replacement:raise ValueError(f'Edit {index}: empty search or unchanged replacement')
        offset=current.find(search)
        if offset<0:raise ValueError(f'Edit {index}: search is absent; an exact unique occurrence is required')
        if current.find(search,offset+1)>=0:raise ValueError(f'Edit {index}: search is not unique')
        current=current[:offset]+replacement+current[offset+len(search):]
        if len(current.encode())>65536:raise ValueError('Patched source exceeds 64 KiB')
        applied.append(edit|{'offset':offset})
    return current,applied


def request(source,feedback):
    return 'CURRENT SOURCE (the exact base for your next edits):\n```c\n'+source+'\n```\nDEVELOPMENT FEEDBACK:\n'+feedback+'\n'+INSTRUCTION
