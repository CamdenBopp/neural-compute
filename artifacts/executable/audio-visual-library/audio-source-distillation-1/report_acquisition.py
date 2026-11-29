"""Summarize closed acquisition slots after independent replay."""
import json
from pathlib import Path

study = Path(__file__).resolve().parent
def read(path):
    return json.loads((study / path).read_text())

audit = read("audit.json")
control = read("verbatim-control/results.json")
edits = read("source-structure.json")
assert len(audit["details"]) == len(control) == 12
assert {r["seed"] for r in edits} == {r["seed"] for r in audit["details"] if r["qualified"]}
turns = len([r for r in control if r["compiled"]])
messages = [passed for r in control for passed in r["development"]]
qualified = sum(audit["qualified"].values())
matched = sum(r.get("identical_except_literals") is True for r in edits)
errors = sum("parse_error" in r for r in edits)
body = f"""# Audio programs generated with a verified source example

The frozen model qualified {qualified}/12 new programs, with {audit["qualified"]["train"]}/8 training slots and {audit["qualified"]["valid"]}/4 validation slots. Each qualified controller passed two development messages, four sealed messages and five additional audio checks. Each task used a new codebook. The original source supplied a complete four-bit encoding algorithm and pulse scheduling pattern.

The unchanged reference compiled on {turns}/12 tasks and passed {sum(messages)}/{len(messages)} development messages. Copying it verbatim did not solve any task. Among the {len(edits)} qualified model outputs, {matched} had the same ordered C tokens originating in the source file after ignoring literal values, whitespace, and comments ({errors} tokenization errors). This comparison retains identifiers and operators and excludes included header contents. A mismatch can arise from a variable rename alone. It does not identify a new algorithm.

The archived per-trial metrics inherited the unaided runner's empty context-source field. The recorded messages, acquisition plan, source hash and assisted corpus manifest identify the reference that was actually supplied. Interpret these as source-assisted programs.

[Independent replay](audit.json) · [Verbatim control](verbatim-control/results.json) · [Per-program token comparisons](source-structure.json) · [Protocol](PROTOCOL.md)
"""
(study / "RESULTS.md").write_text(body)
