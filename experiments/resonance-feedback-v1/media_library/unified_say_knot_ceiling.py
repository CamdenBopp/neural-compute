"""Measure how much of the missing speech signal fits a coarse time-interpolated residual."""
import argparse
import json
from pathlib import Path

import mlx.core as mx
import numpy as np

from . import unified_core as core
from . import unified_say_diagnostic_render as diagnostics


def basis(knots):
    indices = np.linspace(0, knots-1,core.SPEECH_FRAMES)
    low = np.floor(indices).astype(int)
    high = np.minimum(low+1,knots-1)
    fraction = indices-low
    matrix = np.zeros((core.SPEECH_FRAMES,knots))
    frame=np.arange(core.SPEECH_FRAMES)
    matrix[frame,low] += 1-fraction
    matrix[frame,high] += fraction
    return matrix


def run(source, checkpoint, initial):
    main, _, vocab, _ = diagnostics.loaded(checkpoint,initial)
    out = source/"knot-ceiling"
    out.mkdir(exist_ok=True)
    rows=[r for r in json.loads((source/"audio.json").read_text())
          if r["group"]=="conversational" and r["id"] in ("0300","0302","0305")]
    projections = {k: basis(k) @ np.linalg.pinv(basis(k)) for k in (8,16,24)}
    for k in projections:
        (out/f"knots-{k}").mkdir(exist_ok=True)
    accumulated={k: [] for k in projections}
    for row in rows:
        uid=row["uid"]
        with np.load(source/"direct"/f"{uid}.npz",allow_pickle=False) as data:
            teacher=core.interpolate(data["spectra"],core.SPEECH_FRAMES)
            length=data["durations"]
        ids,flags=(mx.array(x) for x in core.speech_inputs(row["text"],1,vocab))
        speaker=mx.full((len(ids),),row["voice_index"],dtype=mx.int32)
        spectrum,_=main.named_speech(ids,flags,speaker)
        estimate=np.array(spectrum)
        correction=teacher-estimate
        files = {arm:row["files"][arm] for arm in ("teacher-timing","oracle-word")}
        for k,project in projections.items():
            delta=correction @ project
            corrected=estimate+delta
            accumulated[k].append(float(np.mean((teacher-corrected)**2)))
            file=out/f"knots-{k}"/(uid+".wav")
            diagnostics.emit(file,core.waveform(corrected,length))
            files[f"knots-{k}"]=str(file)
        row["files"]=files
    (out/"audio.json").write_text(json.dumps(rows,indent=2))
    (out/"residual-rmse.json").write_text(json.dumps({n:float(np.sqrt(np.mean(loss))) for n,loss in accumulated.items()},
                                                   indent=2))


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    cli.add_argument("checkpoint",type=Path)
    cli.add_argument("initial",type=Path)
    args=cli.parse_args()
    run(args.source,args.checkpoint,args.initial)
