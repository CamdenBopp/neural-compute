# Audio curriculum prepared for the symbol-boundary test

Each of the ten original audio codebooks contained sixteen bits in four words of length four. Each transformed codebook uses those same bits in the same concatenated order. One word has length three and another length five. Their positions vary across training requests. Each target still contains sixteen pulse calls, twelve short gaps and four long gaps. The six training and four validation targets are derived from previously verified model outputs by a deterministic source transformation.

All ten transformed programs compiled and passed eight audio cases apiece. Independent replay of the archived PCM confirmed all 48 training and 32 validation messages. The pinned tokenizer produced exactly the same prompt-token count and assistant-target count for every paired row. Both training corpora contain 4,604 assistant tokens per complete pass. Timing, sample rates, validation split and training settings are matched.

Eight additional visual codebooks were reserved before fitting either mixed-width adapter. The fresh mixed-width tasks have word lengths 3, 3, 4 and 5, a different distribution from the altered training examples. Scoring compares each adapted checkpoint with the corresponding fixed-width audio checkpoint and frozen base. Verified audio examples alone supply no visual score.

[Token counts and independent replay](corpus-audit.json) · [Codebook pairs](partitions.json) · [Reserved visual tasks](fresh-visual/plan.json)
