"""Describe static interface references and observed clock state, without rescoring."""
import argparse
import json
from pathlib import Path
import re

import wasmtime
from executable.source_policy import TOKENS


def main():
    parser=argparse.ArgumentParser();parser.add_argument('factorial_session',type=Path);args=parser.parse_args()
    records=json.loads((args.factorial_session/'arms.json').read_text());engine=wasmtime.Engine();rows=[]
    for record in records:
        for generation in sorted(Path(record['run']).glob('*/attempt-*/generation.json')):
            directory=generation.parent;source=directory/'candidate.c'
            code=TOKENS.sub(lambda match:' '*len(match.group()),source.read_text()) if source.exists() else ''
            identifiers=set(re.findall(r'\b[A-Za-z_]\w*\b',code));imports=None
            if (directory/'program.wasm').exists():
                module=wasmtime.Module(engine,(directory/'program.wasm').read_bytes());imports=[item.module+'.'+item.name for item in module.imports]
            observed=[json.loads(path.read_text()).get('simulated_ms') for path in sorted(directory.glob('development-*/result.json'))]
            rows.append({'arm':record['arm']['name'],'attempt':directory.name,'source':str(source) if source.exists() else None,
                'compiled_imports':imports,'named_identifiers_in_candidate_code':sorted(identifiers&{'NC_SIGNAL_ZERO','NC_SIGNAL_ONE','NC_GAP'}),
                'observed_development_simulated_ms':observed})
    result={'scope':'Imports show statically referenced host functions, not dynamic call counts. Identifier presence excludes strings/comments but does not establish execution. Nonzero observed simulated time establishes that time was advanced during that run. No score changes.', 'attempts':rows}
    (args.factorial_session/'adoption.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps(rows,indent=2))


if __name__=='__main__':main()
