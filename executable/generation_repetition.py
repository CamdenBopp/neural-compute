"""Post-hoc descriptive repetition audit; never feeds a repair or selects models."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

from executable.experiment import save


def describe(record):
    ids=record['generated_token_ids']
    lines=[line.strip() for line in record['text'].splitlines() if line.strip()]
    counts=Counter(lines)
    streak=longest=0;previous=None
    for line in lines:
        streak=streak+1 if line==previous else 1
        longest=max(longest,streak);previous=line
    windows=Counter(tuple(ids[i:i+16]) for i in range(max(0,len(ids)-15)))
    return {'generated_tokens':record['generated_tokens'], 'hit_token_cap':record['hit_token_cap'],
            'unique_token_ids':len(set(ids)), 'nonempty_lines':len(lines),
            'distinct_nonempty_lines':len(counts),
            'most_frequent_line_occurrences':max(counts.values(),default=0),
            'longest_identical_line_streak':longest,
            'most_frequent_16_token_window_occurrences':max(windows.values(),default=0)}


def audit(roots,output):
    output=Path(output)
    if output.exists():raise ValueError('Choose a new immutable audit output')
    rows=[]
    for root in roots:
        for path in sorted(Path(root).rglob('generation.json')):
            record=json.loads(path.read_text())
            rows.append({'generation':str(path),'generation_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                         'adapter_sha256':record.get('adapter_weights_sha256'),**describe(record)})
    result={'records':len(rows),'rows':rows,
            'scope':'Post-hoc descriptive output statistics. Empty lines removed and other lines stripped only for exact-line counting. Token windows overlap; their counts are not independent events. No threshold defines failure or truncation cause, no semantic equivalence is inferred, and no feedback, candidate replacement or checkpoint selection uses these values.'}
    save(output,result)
    print(json.dumps({'records':len(rows),'output':str(output)}),flush=True)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('roots',type=Path,nargs='+');parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();audit(args.roots,args.output)
