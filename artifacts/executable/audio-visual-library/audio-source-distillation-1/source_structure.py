"""Characterize accepted source edits without treating text similarity as semantic identity."""
import subprocess
import json
import re
from pathlib import Path

study = Path(__file__).resolve().parent
def structure(path):
    result = subprocess.run(["/usr/bin/clang", "-x", "c", "-fsyntax-only", "-Xclang",
                             "-dump-tokens", "-"], input=path.read_text(), text=True,
                            capture_output=True, check=True)
    tokens = []
    for line in result.stderr.splitlines():
        if "Loc=<<stdin>:" in line:
            token = re.match(r"^(\w+) '(.*)'\s+.*Loc=", line)
            if not token:
                raise ValueError(line)
            kind, spelling = token.groups()
            tokens.append((kind, None if kind in {"numeric_constant", "string_literal", "char_constant"}
                           else spelling))
    if not tokens:
        raise ValueError("No source tokens")
    return tokens

reference = structure(study.parent / "pilot-1/related.c")
audit = json.loads((study / "audit.json").read_text())
rows = []
for row in audit["details"]:
    if row["qualified"]:
        path = study / row["part"] / str(row["seed"]) / "attempt-0/candidate.c"
        try:
            equal = structure(path) == reference
            rows.append(dict(seed=row["seed"], identical_except_literals=equal))
        except Exception as error:
            rows.append(dict(seed=row["seed"], parse_error=str(error)))
(study / "source-structure.json").write_text(json.dumps(rows, indent=2) + "\n")
