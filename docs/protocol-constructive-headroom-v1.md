# Constructive headroom calibration v1: frozen before scoring

This is a **public development benchmark**, not a new independent or external holdout.
The question is whether the existing-bin action space has room worth investigating,
not whether a new heuristic has been discovered. No model calls, candidate search,
private data, held-out samples, tuning, or changes to the research lock.

## Fixed design

- Capacity 100. Eight blocks indexed 0–7, six separate streams per family per block,
  two families. Every stream contains 60 planted, full-capacity groups. In pairs,
  draw a uniformly from 15–49 and pair with 100-a. In triplets, draw independent
  a,b from 20–40 inclusive, then use 100-a-b. Shuffle the entire stream once.
  This reuses the original OPENEND paired/triplet construction, not its streams.
  Use Python's Random with a big-endian SHA-256 integer seed from the ASCII string
  `openend-constructive-headroom-v1:block:family:replicate` after replacing the
  last three tokens by decimal block, literal pairs or triplets, and decimal
  replicate (0–5). Generate 120 or 180 items, respectively; no overlapping prefixes.
- Assert no duplicate sorted multiset across all 96 cases; fail rather than redraw.
  Keep original group labels solely in the offline certificate, renumber bins in
  first-appearance order and validate the complete witness. Volume/100 equals 60,
  giving a matching lower bound. No policy receives future items or group labels.
- Fixed references, in tie order: First Fit, Best Fit, Worst Fit, existing-bin blend
  weight 4, restricted Sum of Squares. A new bin is permitted only if none fits.
  Select one minimum-total reference across all cases; report all reference totals,
  each family and all blocks. Never pick different winners per case. Compare the
  same pooled winner to OPT at every level. Blocks are descriptive units.
- Let B be its total and O the sum of certified optima. Target T=floor(99B/100).
  Keep the 1% improvement and maximum 5% family regression screen unchanged.
  Reject the aggregate target as impossible only if O>T. Flag the calibration as
  **roomier** only when 100(B-O)>=3B (at least 3% offline headroom), versus
  338/28,131 on the prior public suite. Otherwise retain and report the result;
  never discard a family, change a threshold, or replace the seed panel.
- Positive control outside the workload totals: capacity 10 streams (4,7,2,4,3)
  and (4,7,3,6), each also with its first two items reversed. Compare all five
  references with a fixed rule that takes an exact fit if possible and otherwise
  the least-loaded feasible bin (oldest tie). Verify valid existing-bin assignments.
  This deliberately constructed diagnostic is not a general-purpose win or a new
  proposal, and is never counted toward the calibration.
- Stop after scoring and byte replay. A larger offline gap may be wholly or partly
  unreachable online. Do not launch inference based on this flag alone. Require a
  future, separately locked online positive control on representative streams,
  matched budgets and independently specified partitions before comparing proposals.
  No population estimate, p-value, equivalence, or novelty claim.
