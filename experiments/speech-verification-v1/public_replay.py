"""Replay recorded decisions and exercise the signal verifier without recorded voices."""
import argparse
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from media_library import speech_render, unified_speech_fresh_benchmark as bench
from media_library import unified_speech_seam_verifier as seam
from media_library import unified_speech_strategy as strategy

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE/"evidence"/"word-clarity-1"


def replay():
    source = EVIDENCE/"fresh-50"
    expected = strategy.load(source/"results.json")
    candidates = strategy.load(source/"candidate-scores.json")
    cases = strategy.load(source/"prompts.json")
    by_uid = {row["uid"]:row for row in cases}
    for row in candidates:
        uid = row["uid"]
        assert row["text"]==by_uid[uid]["text"]
        row["reference"] = f"unbundled/{uid}/say.wav"
        row["files"] = {key:f"unbundled/{uid}/renderer-{i}.wav"
                        for i,key in enumerate(dict.fromkeys(row["plans"].values()))}
    with TemporaryDirectory() as scratch:
        bench.OUT = Path(scratch)

        def no_audio(*_):
            pass

        bench.blind = no_audio
        strategy.save(bench.OUT/"candidates.json",candidates)
        for name in ("guard-whisper","guard-wav2vec2","heldback-whisper-small"):
            strategy.save(bench.OUT/f"{name}.json",strategy.load(source/f"{name}.json"))
        with redirect_stdout(StringIO()):
            bench.route()
            bench.summarize()
        original = strategy.load(source/"decisions.json")
        actual = strategy.load(bench.OUT/"decisions.json")
        assert actual==original, "Routing differs from the recorded decisions"
        result = strategy.load(bench.OUT/"results.json")
        assert result==expected, "Summary differs from the recorded benchmark totals"
    print("Replayed all 50 routing decisions and results from recorded scores.")
    for name in ("connected","mild","automatic"):
        m=expected["groups"]["all"][name]
        print(f"{name:10s} {m['both']:2d}/50 passed both checks, {m['errors']}/{m['words']} word errors")
    print(f"Fallbacks {expected['fallback']}/50")


def fixture(write_dir=None):
    from scipy.io.wavfile import write

    rate = speech_render.RATE
    count = 3*rate
    time = np.arange(count)/rate
    f0 = 153+17*np.sin(2*np.pi*.37*time)+5*np.sin(2*np.pi*1.7*time)
    phase = np.cumsum(2*np.pi*f0/rate)
    envelope = .11*(.78+.19*np.sin(2*np.pi*1.4*time)**2)
    reference = envelope*(np.sin(phase)+.24*np.sin(2*phase+.17)+.10*np.sin(3*phase))
    points = np.rint(np.linspace(0,count,8)).astype(int)
    intervals = list(zip(points[:-1],points[1:]))
    options = {"analytic_reference":reference, **dict(seam.controls(reference,intervals))}
    scales = strategy.load(EVIDENCE/"seam-verifier.json")["scales"]
    received = {}
    if write_dir is not None:
        write_dir.mkdir(parents=True,exist_ok=True)
    for name,wave in options.items():
        rows=seam.boundary_measurements(reference,wave,intervals)
        verdict=seam.verdict(seam.features(rows),scales)
        received[name]=verdict["passes"]
        if write_dir is not None:
            write(write_dir/f"{name}.wav",rate,np.rint(wave*32767).astype("<i2"))
        print(f"{name:20} {verdict['score']:6.3f} {'pass' if verdict['passes'] else 'fail'}")
    assert received["analytic_reference"] and received["gain"] and received["channel"]
    assert not received["inserted_gaps"] and not received["injected_restarts"]

    # Exercise both of the archived spectral renderers with an analytic magnitude.
    hz = np.linspace(0,rate/2,129)
    magnitudes = np.log1p(8*np.exp(-((hz-300)/105)**2))
    spectra = np.tile(magnitudes[None,:,None],(3,1,48))
    durations = [.19,.31,.24]
    slow, slow_cost = speech_render.synthesize(spectra,durations,"griffin-49")
    fast, fast_cost = speech_render.synthesize(spectra,durations,"griffin-12")
    assert len(slow)==len(fast) and np.isfinite(fast).all() and fast_cost < slow_cost
    print(f"FFT transforms for the aligned analytic input: {slow_cost} versus {fast_cost}")


def train_fixture():
    import torch

    x = np.column_stack([np.repeat([-1.,1.],8), np.linspace(-.1,.1,16)]).astype(np.float32)
    expected = np.repeat([0,2],8)
    rewards = np.eye(len(strategy.STRATEGIES))[expected]
    with TemporaryDirectory() as workspace:
        path = Path(workspace)
        strategy.train(x,rewards,path)
        selected = strategy.routing_scores(x,strategy.read_policy(path)).argmax(axis=1)
        assert np.array_equal(selected,expected)
        trace = strategy.load(path/"training-trace.json")
        assert trace[-1]["reward"]>trace[0]["reward"]
    print("The sentence-level policy recovers both synthetic reward groups.")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--wav-dir",type=Path,help="Optionally write procedural signal fixtures")
    cli.add_argument("--train-fixture",action="store_true",help="Also test the policy gradient with local PyTorch")
    args=cli.parse_args()
    replay()
    fixture(args.wav_dir)
    if args.train_fixture:
        train_fixture()
