# Frozen length sweep for Sum of Squares

This is public benchmark calibration, not a new algorithm or a confirmatory holdout.
[Csirik et al.](https://arxiv.org/abs/cs/0210013), Introduction and Section 8.2,
identify U{8,11} and U{9,12} as bounded-waste distributions where Best Fit has
linear expected waste. U{j,k} means independent uniform integer sizes 1 through j
with capacity k. Use those two positive controls and the symmetric U{10,11} as
a comparison. The paper does not promise finite-sample wins for every stream.

Use seeds 0 through 95 per distribution, with independently domain-separated
random streams via SHA-256. Score prefixes of length 60, 300 and 1,000 of the same
stream at each seed. Compare imperative Best Fit, published Sum of Squares and
the restricted-opening variant without tuning. Verify feasibility using the
existing independent certificate checker. Report actual bins, unused capacity
in bin units, paired mean bins saved vs Best Fit and 95% percentile bootstrap
intervals over 2,000 resamples of whole seeds within each cell. The intervals
are descriptive and not corrected for multiple cells. Prefix results are
correlated across lengths. Also report win/tie/loss counts and early openings.
The volume bound is a lower bound, not an assertion of exact offline optimum.

A positive result means the benchmark can distinguish known comparators under
the relevant input regime; it does not mean OPENEND generated a better policy.
No model calls. Retain and report all cells, including null or adverse results.
