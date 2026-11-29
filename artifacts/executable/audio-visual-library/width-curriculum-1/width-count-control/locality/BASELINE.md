# Does a one-symbol specification edit affect unrelated output?

Across four visual protocols, the reference programs passed 16/16 additional message executions. All four messages that omitted the edited symbol produced identical frame sequences before and after the specification change. Adding two occurrences of that symbol produced exactly two additional pulses under the revised specification. The comparison checks timestamps and hashes of PNG contents.

The frozen model failed the primary evaluation on all four original and all four revised specifications. Three protocol pairs produced executables on both sides of the edit. On the message omitting the changed symbol, two of those three pairs changed the output frames. The remaining pair produced identical frames that still failed decoding. All twelve fresh executions from the three executable pairs failed the independent decoder. For the fourth protocol neither proposal compiled.

The diagnostic measures the effects of regenerating an entire program from a slightly different prompt. It does not isolate changes within any particular branch of the model-generated source. [Reference executions](reference/results.json) · [Frozen-model executions](base/results.json) · [Probe design](PROTOCOL.md)
