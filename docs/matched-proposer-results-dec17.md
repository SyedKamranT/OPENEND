# Matched local-model and uniform-proposal development check

Code evaluated: `2e64eb5628097020e8aa137cc0c6c86f7d09e9f0`. This compares proposal sources, not weighted versus uniform **parent** selection. The already-versioned [protocol](protocol-histogram-matched-control.md) fixes attempt budgets, training-only selection, and the gated evaluation suite. Neither arm changes the existing-bin action set.

| Proposal source | Attempts / valid / distinct triples | Full-feature train / evaluation bins | Masked train / evaluation bins |
|---|---:|---:|---:|
| Local Qwen2.5-Coder 1.5B, pinned digest | 16 / 16 / 12 | 14,018 / 28,133 | 14,019 / 28,131 |
| Uniform integer draws, fixed seed | 16 / 16 / 16 | 14,017 / 28,133 | 14,019 / 28,131 |
| Same-action fixed blend reference | — | 14,019 / 28,131 | 14,019 / 28,131 |

Both full-feature selections regressed by two bins on the 96 evaluation cases. Both masked arms kept the reference. Neither met the 1% aggregate screen (target ≤27,849 bins). The conservative lower bound was 27,735, so the gate did not rule out that target; it did not certify attainability. The three family deltas (size/capacity 8/11, 9/12, 10/11) for model and uniform were respectively (+2,+1,−1) and (+1,+3,−2) bins. Equal totals do not mean identical behavior or equivalence.

The training and evaluation suite hashes and evaluation reference totals matched across arms. The uniform control reused no full/masked score evaluations in its 32 evaluations. The live runner cached by full triple, not effective masked triple; its 12 distinct triples each produced two evaluation passes. The 16 genuine loopback calls returned the same decoded triples, in order, as the previous live histogram run with the same prompt and sampling seeds. This is evaluation of reused proposal content on another suite, not independent evidence of model-proposal diversity. Reported Ollama token counts were 3,552 prompt and 400 generated. Candidate-attempt ceilings, not realized compute, were matched.

## Reproduction

Run from the repository root with Python 3.11–3.13. Use paths that do not already exist.

```bash
PYTHONPATH=src python -m openend.block_runner run /tmp/openend-offline640
PYTHONPATH=src python -m openend.block_runner replay /tmp/openend-offline640
PYTHONPATH=src python -m openend.histogram_control
PYTHONPATH=src python -m openend.histogram_prospective /tmp/openend-preflight
```

The 640-attempt offline replay matched with zero model calls; all eight block means remained zero. The deterministic proposal-source output replayed byte for byte. Live replay requires the retained private response recordings; all four replayed JSON artifacts matched. Fifteen focused integration tests passed. No generated arbitrary code, client data, or paid model services were involved.

## External comparators

- [DeepMind FunSearch paper](https://www.nature.com/articles/s41586-023-06924-6) and [pinned program database](https://github.com/google-deepmind/funsearch/blob/cc53f274237d7ab05c19df939edbc1f9616a7c19/implementation/programs_database.py): executable priority functions and island search with a per-test score signature. OPENEND's fixed coefficient grammar and this uniform triple draw do not reproduce it.
- [EoH paper](https://proceedings.mlr.press/v235/liu24bs.html) and [pinned repository](https://github.com/FeiLiu36/EoH/tree/472545785c936dcfc863d2bc0d6109cf23c7ce62): evolved natural-language heuristic descriptions and executable code, including online packing. Neither arm in this check runs EoH; no relative performance claim follows.

**Decision:** do not spend more calls on the same prompt and seed schedule. This single-seed development contrast does not establish equivalence, superiority, or generalization. A stronger analysis needs contrasting proposal sources and seeds, independently frozen blocks with meaningful headroom, and prespecified uncertainty at the block level.
