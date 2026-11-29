"""Locate discrepancies in archived frames without discarding failed codewords."""
import json
import sys
from collections import Counter
from pathlib import Path
from executable.verifiers import visual_segments, VerificationError

out = Path(__file__).resolve().parent
def read(path):
    return json.loads(path.read_text())

def words(case,spec):
    segments = visual_segments(case,spec)
    if len(segments)%2:
        raise ValueError("Odd segment count")
    previous = 0
    current = ""
    result = []
    cursor = 0
    for signal,gap in zip(segments[::2],segments[1::2]):
        label,start,end = signal
        gap_label,gstart,gend = gap
        if label not in (0,1) or gap_label!=2 or cursor!=start or gstart!=end:
            raise ValueError("Unexpected frame order")
        if abs(end-start-spec["bit_ms"])>2.1:
            raise ValueError("Wrong pulse duration")
        current += str(previous^label)
        previous = label
        duration = gend-gstart
        if abs(duration-spec["symbol_gap_ms"])<=2.1:
            result.append(current)
            current = ""
        elif abs(duration-spec["bit_gap_ms"])>2.1:
            raise ValueError("Wrong gap duration")
        cursor = gend
    if current:
        raise ValueError("Incomplete symbol")
    return result

def compare(expected,actual):
    if expected==actual:
        return "correct"
    if len(expected)==len(actual):
        return "wrong bit at expected width"
    if len(actual)==4 and actual==expected[:4].ljust(4,"0"):
        return "truncated or zero-padded to four"
    return "other width mismatch"

def analyze(actor):
    jobs = {j["seed"]:j for j in read(out/"plan.json")}
    rows = []
    for r in read(out/actor/"results.json"):
        j = jobs[r["seed"]]
        trials = []
        for i,passed in enumerate(r["checks"]):
            case = out/actor/r["context"]/str(r["seed"])/str(i)
            message = j["messages"][i]
            expected = [j["spec"]["codebook"][c] for c in message]
            result = dict(message=message,passed=passed,expected=expected)
            try:
                actual = words(case,j["spec"])
            except (ValueError,VerificationError) as exc:
                result["trace_error"]=str(exc)
            else:
                result["observed"]=actual
                if len(actual)==len(expected):
                    result["discrepancies"]=dict(Counter(compare(e,a) for e,a in zip(expected,actual)))
                assert passed==(actual==expected and (case/"text.txt").read_text()=="DONE" and read(case/"result.json")["ok"])
            trials.append(result)
        rows.append(dict(seed=r["seed"],context=r["context"],accepted=r["accepted"],trials=trials))
    (out/actor/"trace-diagnosis.json").write_text(json.dumps(rows,indent=2)+"\n")

if __name__=="__main__":
    analyze(sys.argv[1])
