# Development-selected fallback across devices

For the second mixed-width seed, reuse the other device's proposal only after the primary proposal fails on the requested device. Selection sees the original prompt and two development messages. We recorded the decision before evaluating four sealed and four newly randomized messages on that device.

| Requested device | Passed on first proposal | Passed after fallback | Total proposals | Generated tokens charged to policy | Held-out messages passed by selected programs |
|---|---:|---:|---:|---:|---:|
| audio | 5/8 | 6/8 | 11 | 8,487 | 48/48 |
| visual | 3/8 | 6/8 | 13 | 9,970 | 48/48 |

The cost column charges the full generation length of each archived proposal used, even when its source failed to compile. Both directions reuse the same underlying eight codebooks and model generations. The harness supplied the alternative request and mapped it back to the requested device. The individual tasks had already been examined. These counts measure the benefit of a software fallback on this cohort; comparison with a second same-device proposal at the same budget and prospective evaluation remain open.

[All selection decisions and evaluations](mixed-7102/results.json) · [Recorded protocol](PROTOCOL.md)
