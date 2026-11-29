import json
from datetime import datetime,timezone
from pathlib import Path
from executable.controller_transfer import sha
from executable.audit_index import execution_sha256,audits_for

out=Path(__file__).resolve().parent
study=out.parent/"retention"
for actor in ("base","audio-7101","audio-7102"):
    file=out/actor/"results.json"
    for row in json.loads(file.read_text()):
        if not row["accepted"]:
            continue
        library=Path("artifacts/executable/library") if actor=="base" else study/"library"
        entry=library/row["module_sha256"]
        module=entry/"program.wasm"
        assert sha(module)==row["module_sha256"]
        cases=row["cases"]
        assert len(cases)==17
        passed=lambda c:c["pcm_passed"] and c["wav_passed"]
        lengths=[len(c["message"]) for c in cases]
        note=dict(utc=datetime.now(timezone.utc).isoformat(),module_sha256=sha(module),execution_sha256=execution_sha256(module),
                  in_domain_passed=sum(passed(c) for c in cases),in_domain_total=len(cases),
                  tested_in_domain_lengths=sorted(set(lengths)),failed_in_domain_lengths=[n for n,c in zip(lengths,cases) if not passed(c)],
                  scope="Complete DTMF key and ordered-pair coverage at lengths 16 and 17, PCM and WAV decoding",
                  summary=str(file),trial=row["name"])
        dest=entry/"stress_audits"
        dest.mkdir(exist_ok=True)
        with (dest/"audio-distillation-keypad-coverage.json").open("x") as f:
            json.dump(note,f,indent=2)
        assert note in audits_for(module,library)
