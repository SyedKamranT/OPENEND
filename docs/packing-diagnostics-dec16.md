# Why the residual hinge lost, and a literature baseline

## Residual hinge: training-only postmortem

Replayed all 24 rules on the two original 48-stream training blocks, with an independent imperative Best Fit baseline. For each pair, classify only the first different placement, while both policies still share a bin state. This avoids counting a chain of downstream differences as separate first causes. Final bin differences still reflect the full subsequent trajectory.

| Family | Candidate × stream comparisons | Better / tied / worse | Net extra bins |
| --- | ---: | ---: | ---: |
| Bimodal | 576 | 0 / 181 / 395 | +570 |
| Paired | 576 | 0 / 162 / 414 | +662 |
| Triplets | 576 | 8 / 432 / 136 | +141 |
| Uniform | 576 | 0 / 225 / 351 | +480 |

All eight per-stream wins occurred on triplets; no candidate won either full training block. Of 2,304 comparisons, 389 first diverged by passing up an exact fit, 1,841 by taking a wider nonzero gap, and 74 never diverged. Comparisons whose first change was a wider nonzero gap account for +1,468 of the +1,853 pooled extra bins; first changes that passed up an exact fit account for the other +385. This is a descriptive grouping, not a causal attribution. Adding the exact-fit bonus lowered pooled excess bins from +1,264 to +589 across matched rules, but did not rescue the approach. These comparisons reuse streams and policies; they are not 2,304 independent samples. No development outcome was used or changed for this diagnosis.

## Literature baseline: Sum of Squares

[Csirik et al.'s Sum of Squares](https://arxiv.org/abs/cs/0210013) tracks the number of bins at each load level. Unlike OPENEND's current expression policies, it can choose to open a fresh bin even if an existing bin fits. We compared the published rule and a restricted-opening ablation against Best Fit under the [frozen development protocol](protocol-sum-squares-v1.md).

| Block | Streams | Best Fit | Sum of Squares | Restricted Sum of Squares | Early openings (published rule) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 | 96 | 2,942 | 3,041 | 2,971 | 414 |
| 1 | 96 | 2,924 | 3,023 | 2,957 | 425 |

Neither variant passed the practical improvement screen. The published variant did not win a stream; the restricted variant won three, all triplets, and was worse in aggregate on both blocks. On these short artificial streams, early opening made the Sum of Squares result worse in every family. This ablation identifies the effect of allowing early opening **for this scoring rule and these streams**, not for arbitrary learned rules. The comparison does not refute the original paper's distributional guarantees.

## Reproduce

```sh
PYTHONPATH=src python -m openend.hinge_diagnostic > hinge-diagnostic.json
PYTHONPATH=src python -m openend.sum_squares_baseline > sum-squares.json
PYTHONPATH=src pytest -q tests/integration/test_packing_diagnostics.py tests/integration/test_residual_hinge.py
```

Both experiments are deterministic and call no model. The first replay reproduced 48 saved candidate totals and 192 family totals. The second used new streams from the same four distributions. The next stronger check is a predeclared length sweep including the paper's perfectly packable i.i.d. discrete example, before choosing more model prompts or declaring Best Fit universally stronger.
