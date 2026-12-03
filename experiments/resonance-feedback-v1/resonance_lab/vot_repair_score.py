"""Grade aspiration repairs with an independent /p/ versus /b/ acoustic contrast."""
import argparse
from math import gcd
from pathlib import Path

import numpy as np
from scipy.io.wavfile import read
from scipy.signal import resample_poly
import torch
from transformers import Wav2Vec2FeatureExtractor, Wav2Vec2ForCTC
from huggingface_hub import hf_hub_download

from media_library.unified_speech_strategy import load, save

from .phone_contrast_score import scores
from .phone_feedback_score import MODEL, REVISION
from .vot_benchmark import tiers
from .vot_repair import with_gap_change

TAILS = {
    "PALM": ("ɑː m", "ɑ m"), "PAT": ("æ t",), "PATCH": ("æ tʃ",),
    "PEACH": ("iː tʃ", "i tʃ"), "PEAK": ("iː k","i k"),
    "PEAS": ("iː z","i z"), "PEAT": ("iː t","i t"), "PILL": ("ɪ l",),
    "POLL": ("oʊ l",), "POX": ("ɑː k s","ɑ k s","ɒ k s"),
    "PUG": ("ʌ ɡ","ɐ ɡ"), "PUN": ("ʌ n","ɐ n"),
    "PUNCH": ("ʌ n tʃ","ɐ n tʃ"), "PUNK": ("ʌ ŋ k","ɐ ŋ k"),
}


def waveform_rows(fixtures, receipts):
    rows = []
    for record in receipts:
        plant = record["planted_shift_ms"]
        if not np.isclose(plant,-30,atol=.1):
            continue
        stem = fixtures/"train"/"voiceless"/record["uid"]
        rate, pcm = read(stem.with_suffix(".wav"))
        signal = pcm.astype(np.float32)/32768
        labels = tiers(stem.with_suffix(".TextGrid"))
        word = record["word"]
        start,end = next((a,b) for a,b,token in labels["words"] if token==word)
        release,voicing = next((a,b) for a,b,tag in labels["vot"] if tag=="vot")
        first = round((release+.012)*rate)
        last = round((voicing-.012)*rate)
        divisor = gcd(rate,16000)
        arms = {"native":0., **{k:record["arms"][k]["true_residual_ms"]
                               for k in ("unrepaired","one_step","three_tries")}}
        for arm, delta in arms.items():
            edited, actual = with_gap_change(signal,rate,first,last,delta)
            segment = edited[max(0,round((start-.012)*rate)):round((end+actual/1000+.012)*rate)]
            wave = resample_poly(segment,16000//divisor,rate//divisor).astype(np.float32)
            rows.append((record["uid"],word,arm,wave))
    return rows


@torch.inference_mode()
def run(fixtures, receipt_root, out):
    rows = waveform_rows(fixtures,load(receipt_root/"measurements.json"))
    torch.set_num_threads(4)
    device = "mps" if torch.backends.mps.is_available() else "cpu"
    extractor = Wav2Vec2FeatureExtractor.from_pretrained(MODEL,revision=REVISION,local_files_only=True)
    model = Wav2Vec2ForCTC.from_pretrained(MODEL,revision=REVISION,local_files_only=True).eval().to(device)
    book = load(Path(hf_hub_download(MODEL,"vocab.json",revision=REVISION,local_files_only=True)))
    records = []
    for start in range(0,len(rows),8):
        batch = rows[start:start+8]
        inputs = extractor([r[3] for r in batch],sampling_rate=16000,return_tensors="pt",
                           padding=True,return_attention_mask=True)
        try:
            logits = model(**{k:v.to(device) for k,v in inputs.items()}).logits.cpu()
        except RuntimeError:
            if device=="cpu":
                raise
            device = "cpu"
            model.to(device)
            logits = model(**inputs).logits.cpu()
        probabilities = logits.log_softmax(dim=-1)
        lengths = model._get_feat_extract_output_lengths(inputs["attention_mask"].sum(dim=-1)).tolist()
        for i,(uid,word,arm,_) in enumerate(batch):
            tails = TAILS[word]
            hypotheses = [[book[phone],*[book[p] for p in tail.split()]] for phone in ("p","b") for tail in tails]
            values = scores(probabilities[i],lengths[i],hypotheses,model.config.pad_token_id)
            margin = float(max(values[:len(tails)]) - max(values[len(tails):]))
            records.append(dict(uid=uid,word=word,arm=arm,p_minus_b=margin))
    by_case = {(r["uid"],r["arm"]):r["p_minus_b"] for r in records}
    report = {}
    for arm in ("native","unrepaired","one_step","three_tries"):
        subset = [r for r in records if r["arm"]==arm]
        report[arm] = dict(cases=len(subset),p_favored=sum(r["p_minus_b"]>0 for r in subset),
                           median_log_margin=float(np.median([r["p_minus_b"] for r in subset])),
                           improved_over_perturbed=sum(r["p_minus_b"]>by_case[r["uid"],"unrepaired"]+1e-6 for r in subset))
    out.mkdir(parents=True,exist_ok=False)
    save(out/"grades.json",records)
    save(out/"scores.json",dict(phonetizer=MODEL,revision=REVISION,cohort="Only 30 ms shortening, one per utterance.",
                               systems=report,verifier_input="Target word waveform cropped at coarse source word bounds. "
                              "Forced choice with a shared tail inventory. The CTC model did not select repairs."))
    print(report,flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("fixtures",type=Path)
    parser.add_argument("repairs",type=Path)
    parser.add_argument("out",type=Path)
    args = parser.parse_args()
    run(args.fixtures,args.repairs,args.out)
