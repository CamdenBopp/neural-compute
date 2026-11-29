# What program views add to ambiguous examples

Four numerical examples show how each program behaves on even numbers. Three possible programs produce identical answers on those examples and differ on every odd input. The test asks for the odd answers in six held-out families. The fitted numerical-only predictor reached the best possible mean squared error for its information (218/9), or 4.92 RMSE. It predicts the conditional mean; none of its rounded answers were an exact match. A classifier optimizing exact accuracy has a different theoretical ceiling of one third.

Each cell below gives both hash seeds in registered order. The table uses demonstrations plus the named code view. RMSE is in original output units. Rounded exact is the fraction of odd-input queries whose predicted integer matched.

| Program view | All build settings RMSE | All settings rounded exact | Held-out Oz RMSE | Held-out Oz rounded exact |
|---|---:|---:|---:|---:|
| raw | 3.88 / 2.26 | 58.1% / 52.8% | 4.63 / 2.73 | 45.5% / 37.5% |
| decoded | 2.28 / 3.17 | 30.4% / 27.5% | 2.13 / 3.42 | 25.2% / 26.6% |
| normalized | 2.80 / 3.95 | 25.3% / 19.6% | 2.74 / 4.45 | 28.1% / 24.0% |
| ir | 3.50 / 3.44 | 7.3% / 20.3% | 3.58 / 3.49 | 5.6% / 19.8% |
| graph | 4.04 / 4.06 | 12.8% / 18.0% | 4.16 / 4.18 | 17.4% / 17.4% |

All five code views reduced error when combined with demonstrations in both hash seeds and both scenarios. All 20 combined conditions worsened when each prediction was compared against all three behavior variants sharing its numerical input, source form and optimization setting. This control isolates the program-to-target pairing. With code alone, all-settings RMSE ranged from 17.00 to 28.94. Accurate prediction here depends heavily on the demonstrations.

Raw bytes had the best rounded exact rate in both seeds, while rankings by mean squared error changed with the hash seed. These are results for a small linear predictor of local token patterns. The architecture assumes outputs are affine across the odd query coordinates; all programs in this corpus meet that assumption. Source forms, compilers and the underlying grammar are narrowly bounded. The graph view is serialized, and the shared vocabulary already contains training-family Oz tokens. Results do not establish that raw bytes are intrinsically superior or that the predictor executes ARM64.

All 44 fitted conditions retain coefficients and per-build predictions. The audit recomputed the predictions, checked the held-out indices and data hashes, and reproduced both scoring metrics. No neural checkpoint or media benchmark was changed. [Full scores](results.json) · [Paired shuffle control and family errors](audit.json) · [Registered method](PROTOCOL.md)
