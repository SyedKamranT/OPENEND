# Exact offline headroom for the matched histogram suite

This is a post-experiment benchmark audit, not a new holdout or another model run.
It uses the identical 96 synthetic cases and fixed, existing-bin-only reference
as the [matched proposer study](matched-proposer-results-dec17.md). The suite
hash is `dc97f00ba70e181bfa35306abddd0fa3c8e653e2765510f8b180a419e1885983`.

| Stratum | Exact offline optimum | Fixed blend | Maximum possible saving |
| --- | ---: | ---: | ---: |
| Uniform 1–8, capacity 11 | 8,566 | 8,641 | 75 |
| Uniform 1–9, capacity 12 | 8,654 | 8,705 | 51 |
| Uniform 1–10, capacity 11 | 10,573 | 10,785 | 212 |
| Total | 27,793 | 28,131 | 338 |

A 1% improvement must save at least 282 bins, or **83.4%** of all available
offline headroom. The exact offline optimum stays 56 bins below the target
of 27,849, so the aggregate target is **not ruled out**. The cheap gate
counted up to 396 bins of headroom; exact certificates tighten that number
by 58. An offline solver knows every future item. This audit does not show
that an online policy can attain the same saving.

## Proof and reproduction

The certificate stores nonnegative integer dual weights and a denominator.
Verification enumerates every capacity-feasible bin pattern and checks
its weight is at most that denominator. The rounded-up weighted demand is
a valid lower bound. A separate integer record counts packing patterns
whose aggregate covers the demand; surplus items can be removed. The lower
and upper bounds agree in all 96 cases. Floating-point solver success is
not treated as a proof: the verifier checks both witnesses with integers.

From the repository root, verification requires no NumPy, SciPy, inference
or network access:
```sh
PYTHONPATH=src python scripts/certify_histogram_headroom.py verify data/benchmark/histogram-headroom-v2-certificate.json
PYTHONPATH=src:. python -m pytest -q tests/integration/test_histogram_headroom_certificate.py
```
To rebuild the certificate rather than verify it, install NumPy and SciPy
(the measured build used SciPy 1.17.0) and use the script's `build` command
with a new destination. Different solver versions may produce different
valid witnesses. This remains a calibration tool for the pinned small-capacity
suite, not a replacement for the established pre-inference gate.

**Study decision:** Keep this suite as a documented calibration case. Do not
change the 1% threshold or spend more model calls on the same prompt.
Before a new comparison, freeze separate workload blocks and an
action-matched reference, and report their pre-search headroom.
