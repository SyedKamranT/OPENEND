# FunSearch OR3 transfer on the constructive calibration

We checked whether a published heuristic supplies a positive control for the
**existing-bin-only** action space before spending more model calls. We used the
[DeepMind OR3 priority](https://github.com/google-deepmind/funsearch/blob/cc53f274237d7ab05c19df939edbc1f9616a7c19/bin_packing/bin_packing.ipynb)
with its original integer thresholds, no rescaling or tuning, on the [frozen
96 synthetic streams](protocol-constructive-headroom-v1.md). These streams are
public development calibration, not OR3 or a held-out test.

The restricted policy considers only eligible opened bins unless none fits.
The native-action variant also considers the next empty bin at every step; as the
OR3 priority scores bins independently and resolves ties by first index, listing
one empty bin rather than a suffix of equivalent empty bins gives the same choice.
Both versions score residual capacities before placement and use oldest-bin ties.
A verification pass confirmed the port matched the pinned function on all 5,050
feasible integer item and residual-capacity pairs in this suite's domain.

| 48 streams per family | Best Fit | OR3 restricted | OR3 native action |
|---|---:|---:|---:|
| Pairs | 3,131 | 3,141 | 3,118 |
| Triplets | 3,105 | 3,105 | 3,018 |
| Total | **6,236** | **6,246** | **6,136** |

The existing-bin variant lost by 10 bins, passing the family guard but missing the
1% aggregate cutoff of 6,173. The native-action variant saved 100 bins (1.60%),
but opened a bin early 1,878 times across the suite. Final counts differed between
the two variants on 74 of 96 streams. Replay checked capacity for both and checked
the no-early-open rule independently for the restricted policy. This isolates an
action-set sensitivity on this panel, not a fair same-action win or a discovery.
The locked positive-control prerequisite still isn't met, so this does not
authorize a new inference round.

```sh
PYTHONPATH=src python scripts/calibrate_funsearch_transfer.py > /tmp/funsearch-transfer.json
cmp /tmp/funsearch-transfer.json data/benchmark/funsearch-transfer-v1.json
PYTHONPATH=src python -m pytest -q tests/integration/test_funsearch_transfer.py
```

The report retains the vendored source hash, frozen input-and-witness hash, both
families, all eight blocks, and explicit cutoff. This run used zero model calls.
