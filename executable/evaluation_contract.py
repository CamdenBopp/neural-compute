"""Carry explicit additional acceptance conditions into later library replay."""
from pathlib import Path


def apply(directory, verdict, contract):
    if set(contract)-{'text_exact'}:
        raise ValueError('Unsupported additional evaluation contract')
    result=dict(verdict)
    if 'text_exact' in contract:
        path=Path(directory)/'text.txt'
        actual=path.read_text() if path.exists() else None
        result['text_exact_passed']=actual==contract['text_exact']
        if not result['text_exact_passed']:
            result.update(passed=False,error='Additional exact-text acceptance condition failed')
    return result
