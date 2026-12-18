# Pinned FunSearch public benchmark calibration

Source: [DeepMind notebook, revision cc53f274](https://github.com/google-deepmind/funsearch/blob/cc53f274237d7ab05c19df939edbc1f9616a7c19/bin_packing/bin_packing.ipynb).
The scores are attributed to DeepMind Technologies Limited (2023; upstream software Apache-2.0). This replay adapter is a reimplementation, not the upstream evaluator. No upstream notebook or instance data is vendored. Before processing, it checks the notebook Git blob; the report also records its SHA-256. Only the two data literals are parsed, never notebook code. The notebook SHA-256 is eec45846a8661722addbb856179327cf2ede0bc502e32be4ad58a6ac54e0aca6.

| Public suite | Best Fit | Same-action published rule | Native optional opening |
|---|---:|---:|---:|
| OR3, 20 × 500, capacity 150 | 4,240 | 4,196 | 4,149 |
| Weibull, 5 × 5,000, capacity 100 | 10,335 | 10,344 | 10,007 |

The inspected implementation preserves earliest eligible bin index on ties and original order. Native moved to an empty bin while an existing bin fit 945 times on OR3 and 8,483 times on Weibull. The restricted arms never do so. Capacity and item multiplicities are checked for all 75 paths. The OR3 rule under the restricted action set wins 18 instances, ties one, loses one and saves 44 bins (1.04% relative to Best Fit). It is a positive control on published development data, not independent generalization or an OPENEND discovery. On the distinct constructive development panel it used 6,246 vs Best Fit's 6,236 under the restriction; optional native opening used 6,136.

The notebook's printed native Weibull mean implies 10,007 and matches this rerun. An earlier exploratory implementation reported 10,010; its discrepancy is unresolved, so do not use it as the pinned result. For this replay, exact-integer scaling of the Weibull score also gave 10,007 native and 10,344 restricted. Restricting Weibull's eligible vector changes not just the action space but the max and adjacent-difference terms; interpret this as a harness sensitivity, not an isolated effect. [EoH's published evaluator](https://github.com/FeiLiu36/EoH/blob/472545785c936dcfc863d2bc0d6109cf23c7ce62/examples/bp_online/evaluation/evaluation.py) similarly considers empty bins. This replay does not reproduce EoH's search or evaluate model proposals.

Download the pinned notebook as `upstream.ipynb` from the source. With Python and NumPy 2.3.5, run:
```sh
python scripts/calibrate_funsearch_public.py upstream.ipynb > replay.json
cmp replay.json data/benchmark/funsearch-public-calibration-v1.json
PYTHONPATH=scripts python -m unittest discover -s tests/integration -p test_calibrate_funsearch_public.py
```
Source, data order, numeric semantics, and action eligibility are part of the reproduction contract. Zero LLM calls.
