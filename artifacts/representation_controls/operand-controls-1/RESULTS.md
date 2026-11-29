# Execution order was unnecessary for the parity benchmark

The numerical demonstrations leave three possible odd-input behaviors. A bag of whole ARM64 instructions separated every one of the three variants within all 36 held-out family/source/optimization groups. Sorting those instructions actually reduced prediction error in both hash seeds. This benchmark measures access to information in compiled code, but success on it does not require following instructions in program order.

| Assembly features plus numerical examples | RMSE, all optimization settings | RMSE, held-out Oz | Rounded exact, all settings |
|---|---:|---:|---:|
| intact | 2.28 / 3.17 | 2.13 / 3.42 | 30.4% / 27.5% |
| literal_multiset | 4.29 / 4.45 | 4.42 / 4.44 | 7.4% / 8.0% |
| masked | 4.98 / 4.84 | 5.09 / 4.84 | 19.2% / 15.1% |
| mnemonics | 4.78 / 4.79 | 4.81 / 4.84 | 7.4% / 11.1% |
| sorted_lines | 2.08 / 2.34 | 1.87 / 2.33 | 31.2% / 29.2% |

All RMSE cells give the two registered hash seeds in order; the numerical-only value was 4.92. Literal values alone recover some signal. Removing them from instructions generally moves RMSE toward the numerical-only floor. Keeping literals attached to their instructions while sorting the lines produces lower RMSE than retaining literals alone. This is evidence for predictive local patterns on this corpus, not proof of which algorithm was learned.

The original-view control reproduced the frozen probe metrics. All 60 fits retain coefficients and predictions. Literal masking leaves bare branch destinations and register numbers intact. The sorted view preserves code length, ingredients, and operand associations. [Per-fit scores and ambiguity](comparison.json) · [Prospective control definitions](PROTOCOL.md)
