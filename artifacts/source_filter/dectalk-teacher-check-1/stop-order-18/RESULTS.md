# More filter coefficients restored the vowel contrast in the acoustic control

We increased the predictive filter from 10 to 18 coefficients per time bin. Every comparison used the same four words, alternate donors, teacher recordings and excitation.

| Measure | Order 10 | Order 18 |
|---|---:|---:|
| Whole “ee” donor classified as an “ee” vowel | 0/8 | 8/8 |
| Whole “ee” donor matched its exact word | 0/8 | 5/8 |
| Whole “ay” donor matched its exact word | 5/8 | 5/8 |
| Combined output matched intended word | 15/24 | 12/24 |
| Whole “ee” donor matched intended “ay” target | 15/24 | 0/24 |
| Whole “ay” donor matched intended “ay” target | 3/24 | 3/24 |

The combined order-18 outputs were all classified with an “ay” vowel. Their consonant was correct 12/24 times. “Day” matched in all six comparisons, “bay” and “pay” each in three, and “kay” in none. The 24 comparisons use twelve generated words at two reference rates and only four distinct target words. Median WebAssembly fuel for a combined output rose from 3,967,967 to 5,763,215 (45%).

Increasing filter order corrected the vowel classification of the whole “ee” controls on this reused corpus. It did not improve absolute composite word matching. Unlike at order 10, the combined order-18 output outperformed both of its whole-donor controls. The acoustic classifier and the synthetic voice remain the same across these comparisons; independent voices and listening assessments remain outstanding.

[Hear the order-18 “dee” donor](day/bay/src/audio.wav) · [Order-10 “dee” donor](../held-out-stops/day/bay/src/audio.wav) · [Order-18 combined “day”](day/bay/mix/audio.wav) · [Paired results and costs](comparison.json)
