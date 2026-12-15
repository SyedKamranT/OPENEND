# Fixed-parent diagnostic: December 16, 2026

A [fixed-parent live test](fixed-parent-assay-v1.md) isolated proposal generation from parent selection. Local Qwen2.5-Coder 1.5B returned 24 valid responses, all of which replayed. Each parent received eight calls across two synthetic training-only blocks with identical seed lists.

| Starting heuristic | Improved on starting heuristic | Beat best reference |
| --- | ---: | ---: |
| First Fit | 4/8 | 0/8 |
| Best Fit | 0/8 | 0/8 |
| Worst Fit | 6/8 | 0/8 |

The model could improve weaker starting points under this budget. It did not clear the best-reference threshold. These are descriptive counts, not independent trials or a general model-quality estimate. No evaluation split was scored for this diagnostic.

In a separate historical-training positive control, the evaluator scored the existing documented witness at 1,475 bins versus Best Fit's 1,476. Feeding it to the selector changed the outcome from fallback to a selected generated policy; a tied candidate did not. This is an engineering control, not a newly discovered heuristic, a practical (1%) gain, or fresh evaluation evidence.

Critical reading of the live sampler comparison: equal evaluation totals follow mechanically from identical selected policies. With two development blocks and weak parent exposure, these experiments do not establish equivalence. A stronger follow-up must demonstrate exposure and proposal headroom separately, not only increase calls.
