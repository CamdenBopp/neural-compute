# A benchmark that requires instruction order

Across 24 parameter families, a Mac executed 48 three-instruction ARM64 programs for every input from 0 to 255. All 12,288 outputs matched the independent arithmetic oracle, and the loaded instructions matched the object file bytes. Each pair contains identical instruction words in different order. The four support examples give identical answers within each pair.

| Selector input | Exact on all 3,024 held-out queries | Exact on the 1,040 order-sensitive queries | Entire programs correct |
|---|---:|---:|---:|
| No order feature | 2,504 | 520 | 6/12 |
| Sorted instruction words | 2,504 | 520 | 6/12 |
| Ordered bytes | 3,024 | 1,040 | 12/12 |
| First decoded opcode | 3,024 | 1,040 | 12/12 |

All rows use the same two supplied candidate computations and the same decoded operand values. Only the selector inputs differ. The ordered-byte selector recovered which supplied sequence to apply on all six held-out families. Reading a single opcode achieved the same result. This creates an informative control for future sequence models: discarding order costs half the order-sensitive answers, yet a perfect score can still arise from a simple routing rule. Overall accuracy of 82.8% for an order-blind selector hides its chance-level performance where order matters.

[Native corpus](corpus.json) · [Setup and grouped splits](plan.json) · [Selector protocol](READOUT_PROTOCOL.md) · [Measured outcomes](selector-results.json)
