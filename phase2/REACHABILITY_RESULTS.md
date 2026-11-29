# Training on instructions that leave a solution reachable

Allowing multiple valid continuations changed which complete programs search found, with little change in total success. Across three seeds of the same 58 unseen operation combinations, the reachability-trained guide solved 47/174 at 256 calls. Its matched imitation control solved 46/174. The fixed training-frequency guide solved 69/174.

| Training label for a candidate instruction | 64 calls | 256 calls | Successes at 256 by seed |
|---|---:|---:|---|
| Teacher's next instruction | 11 | 46 | 14, 15, 17 |
| Any legal completion within three total instructions | 10 | 47 | 18, 16, 13 |
| A shortest legal completion | 11 | 46 | 14, 16, 16 |
| Historical standalone frequency guide | 9 | 69 | 23, 23, 23 |

The first three arms use the same shallow network features, fits on identical rows, fixed search procedure and 50/50 mixture with frequency guidance. Only the target column differs. Reachability gained 14 task presentations and lost 13 relative to imitation. Shortest-completion guidance gained three and lost three. The primary budget was 256; at 64 calls the standalone frequency guide is weaker. The repeated seeds use common task templates.

The label generator enumerated 3,800 legal training prefixes, applied the existing structural and semantic exclusions at every step, and considered 4,565 candidate decisions from 296 demonstrated states per repetition. Among those decisions, 296 matched the demonstration, 878 permitted a bounded completion, and 310 began a shortest completion. Broad reachability can reward irrelevant intermediate computations while room remains. The shortest variant added only 14 positive decisions beyond the canonical traces. Independent enumeration on 1,024 fresh numerical probes confirmed the label totals. Every returned program was independently replayed on support and query inputs. [Protocol](../artifacts/phase2/reachability/labels-1/PROTOCOL.md) · [Audit and exact counts](../artifacts/phase2/reachability/labels-1/audit.json)

The result weakens the hypothesis that broadening the teacher labels alone would fix compositional generalization with this representation. The guide sees candidate operands, operation, depth and requested values. Reachability may depend on relationships to *other* available registers, which the model never directly sees. Offline enumeration supplies privileged labels; native arithmetic, search and stopping remain external. This pilot supplies no reason to select a new architecture or claim a transfer gain. The more decisive project endpoint remains whether acquiring a routine on one medium improves another under the no-curriculum, library and weight controls.
