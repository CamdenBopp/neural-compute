# A model-generated single-literal repair

The first fixed-width adapter's visual program on task 112016 failed the development message DBCA. The decoder reported a 90 ms pause where 29 ms was required. One repair prompt included this measurement. The other also located the problem at symbol A, bit 3. Both generated programs changed the same executable literal from 90 to 29. After removing comments and whitespace, all remaining code matched the failed program.

Both unedited repairs passed the original two development and four sealed messages, plus all five additional probes. No repaired source or held-out example was supplied in either request. The measurement itself gives the desired value. This case shows that the model can apply the correction; the added trace location provided no measurable improvement here. It is one example in an ongoing comparison and has no same-budget, zero-feedback control.

[Original program](../weight-transfer/audio-7101/none/112016/attempt-0/candidate.c) · [Repair from the numerical error](audio-7101/generic/visual/112016/attempt-0/candidate.c) · [Repair with added location](audio-7101/trace/visual/112016/attempt-0/candidate.c)

The first seed has now finished all seven paired failures. Each arm repaired two of seven and all four accepted repairs passed five additional probes apiece. Both repaired visual task 112016. The ordinary error alone also repaired visual task 113003; the extra location instead helped on audio task 102012. These are paired outcomes on the same failures. [First-seed results](audio-7101/results.json)
