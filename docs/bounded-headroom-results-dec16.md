# Bounded deterministic headroom: December 16, 2026

The [frozen protocol](protocol-bounded-headroom-v1.md) evaluated 48 distinct canonical Best Fit perturbations and three reference controls per training block. No model was called. This family uses the existing bounded interpreter, including explicit coefficients outside the narrower constants allowed in the live model's proposal schema, so it is not an exhaustive test of that schema or of the interpreter.

| Block | Strict training wins | Training ties | Frozen training bins | Frozen development bins | Best Fit development bins |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0 | 0/48 | 22/48 | 1,451 | 1,458 | 1,458 |
| 1 | 0/48 | 23/48 | 1,469 | 1,467 | 1,467 |

Both frozen selections were Best Fit, also the strongest aggregate reference on these splits. Neither passed the 1% aggregate / 5% family screen: the aggregate improvement was zero, and no family regressed. Development scores are for the frozen selections and controls, not for all 48 candidates. Exact offline replay matched the recorded benchmark.

These fresh streams belong to the existing synthetic families, not new distributions. This rules out a strict training win among these particular perturbations on these blocks. It does not show that no bounded expression can beat Best Fit. Next prioritize checking whether a structurally different, preregistered family is behaviorally distinct before allocating more model calls.
