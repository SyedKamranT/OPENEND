# Frozen live pilot: one load-profile feature

On the existing-bin-only action set, test whether exposing the normalized
change in the squared load histogram improves search. Use exactly 16 calls to
local `qwen2.5-coder:1.5b`, temperature 0.7 and seeds 0–15, one input template,
no repairs or resampling. A policy is a bounded JSON triple of integer weights
for squared normalized gap, exact fit, and negative normalized histogram delta.
Apply each raw proposal twice: unchanged, and with the histogram contribution
set to zero. No native generated code. Invalid and duplicate proposals retain
their attempt slots.

First use a hand-coded feature-positive control on a separate fixed seed to
verify a changed placement on the same stream. Use domain-separated U{8,11},
U{9,12}, U{10,11} streams; 8 train and 16 fresh evaluation streams per distribution,
at 300 and 1,000 items, shared prefixes. Compare Best Fit, restricted
Sum of Squares and the prior fixed restricted blend. Pick the strongest
deterministic baseline on training and use it as the fallback for both arms.
For each arm, freeze the first best candidate only if it strictly beats that
baseline on train. Then evaluate the frozen picks and baseline controls. Report
the fixed baseline's total, the strongest evaluation reference separately,
coverage, invalid counts, paired changed training placements, bin totals and
no family more than 5% worse; the practical trigger is >=1% pooled improvement
against the strongest evaluation reference. Do not claim equivalence or novelty
from 16 calls. If no qualifying gain, do the requested 60-minute research-only
review before selecting another implementation effort.
