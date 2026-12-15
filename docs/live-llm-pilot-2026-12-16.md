# Live LLM feasibility pilot: December 16, 2026

This pilot tested whether a small local model could generate valid OPENEND bin-packing policies under the existing bounded grammar. It did not test generalization.

| Setting | Value |
| --- | --- |
| Model | Qwen2.5-Coder 1.5B Q4_K_M, Ollama 0.40.22, local CPU |
| Model digest | `d7372fd828518a4d38b1eb196c673c31a85f2ed302b3d1e406c4c2d1b64a0668` |
| Conditions | Uniform vs. reference-distance-weighted parent selection |
| Seeds and budget | 42, 137, 2024; 4 calls per seed/condition; 512 output tokens per call; 40,000 total-token ceiling per arm-run |
| Data | Existing synthetic training suite, 12 streams per family; no holdout scored |

All 24 live calls returned valid proposals, comprising 8 syntactically distinct expressions. The best generated policy tied the Best Fit reference at 1,476 training bins. All six arm-runs therefore selected the reference fallback. The probability distributions differed, but the sampled parent policy was identical in all 12 paired positions. This run does not establish equivalence or rule out a weighting benefit.

Saved-response replay reproduced all 24 attempts with no new model calls. The raw journals are retained separately. To replay the saved run, use the source snapshot shipped with those artifacts and run `PYTHONPATH=src python -m openend.utility_runner replay /path/to/saved-run`.

Before interpreting a larger live comparison, specify the parent-exposure measures and attempt budget up front. Report how often the arms actually choose different parents, whether or not the utility result differs.
