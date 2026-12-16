# OPENEND benchmark headroom gate

Run `PYTHONPATH=src python -m openend.headroom_gate --improvement-bps 100`
to reproduce the no-model audit of the public sweep. It preserves every cell,
records the canonical input-row SHA-256, the selected fixed reference and all
reference totals, and uses the sum of the independently valid per-stream bounds:
the larger of the volume ceiling and number of items larger than half a bin.
At 100 basis points, the maximum allowed bin count is
`floor(baseline * 9900 / 10000)`. Equality with the bound is NOT RULED OUT.
This is a necessary condition, not a promise of better packing.

| Workload at 1,000 items | Baseline | Lower bound | 1% target at most | Result |
|---|---:|---:|---:|---|
| U{8,11} | 39,479 | 39,274 | 39,084 | IMPOSSIBLE |
| U{9,12} | 40,227 | 40,012 | 39,824 | IMPOSSIBLE |

The other seven cells remain visible. The CLI recomputes the public sweep.
Use the pure `gate()` function as a preflight with an independently verified
lower bound and a frozen, action-matched baseline in a future search. The gate
is not yet wired into live model entry points, and the mixed-action public
reference set is for calibration only. Bound calculations do not change the
engineering acceptance threshold or claim an exact optimum for these cells.

The shared-prefix proof control separates offline from online achievability.
With capacity 10, both [4,7,2,4,3] and [4,7,2,1,6] have offline optimum two.
The common prefix has loads (6,7), (4,9), or (4,7,2) if optional opening is
permitted. The best possible continuation pairs require (2,3), (3,2), and
(3,3) bins respectively. A deterministic policy with reset state and no suffix
metadata must use at least five bins in total; four is possible offline.
The same lower bound holds in expectation for randomized policies with identical
prefix distributions, not necessarily for independently sampled realizations.
