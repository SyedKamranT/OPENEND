# Matched load-aware search: first results

A [frozen protocol](protocol-load-blend-v1.md) compared six fixed weights under each of two action sets. Training used 96 workload-prefix cases; evaluation used 192 fresh workload-prefix cases after recording one choice per action set. Both phases used the same three literature distributions at 300 and 1,000 items. The two prefixes of a given stream are related.

| Action set | Weight | Role | Bins | Saved vs Best Fit | Win / tie / loss |
| --- | ---: | --- | ---: | ---: | ---: |
| Existing bins first | 0 | Best Fit control | 56,189 | 0 | 0 / 192 / 0 |
| Existing bins first | 4 | Selected in training | 56,117 | 72 (0.128%) | 60 / 122 / 10 |
| Existing bins first | 16 | Restricted Sum of Squares control | 56,154 | 35 (0.062%) | 55 / 107 / 30 |
| Early opening allowed | 16 | Selected in training; published Sum of Squares | 56,075 | 114 (0.203%) | 93 / 70 / 29 |

The restricted blend saved 33, 34 and 5 bins in U{8,11}, U{9,12} and U{10,11} respectively. Both selected policies missed the 1% practical threshold. At *fixed* weight 16, optional early opening saved 79 more bins than restricted opening. That is a direct action-set comparison for [Sum of Squares](https://arxiv.org/abs/cs/0210013); the selected-model gap of 42 bins is **not** a pure early-opening effect because the selected weights differ. Intermediate weights with early opening were not evaluated after selection. We do not infer a universal best weight, nor treat these public synthetic draws as a final holdout.

The checks reproduced Best Fit and both Sum of Squares endpoints on every applicable stream, matched an independent brute-force placement objective on fixtures, and verified that training choices were saved before evaluation generation. Both runs produced identical artifact bytes. There were no LLM calls.

```sh
PYTHONPATH=src python -m openend.load_blend output-dir
PYTHONPATH=src pytest -q tests/integration/test_load_blend.py
```

Run result SHA-256: `0fdbdc8472bfe8262c65062447b8409b6d86c8cde8597bb7edf821df60db2f8c`.

## Decision for the next experiment

Keep the two Sum of Squares variants and the fixed restricted blend as explicit references, not as evidence of discovery. For a live pilot, start with the existing-bin-only setup and change only the information available to a candidate scoring rule: allow one bounded feature for the change in the squared bin-load histogram. A paired true-vs-zeroed feature replay of identical proposals will show whether the feature changes actual placements; compare any separately trained selections on fresh streams only. Match local model, number of proposals and seeds, compare with matched-budget deterministic search, and keep the early-opening action out of this experiment. Freeze the grammar, stream hashes, candidate budget and primary endpoint before inference. A placement change alone is not a win.
