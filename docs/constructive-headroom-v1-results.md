# Constructive headroom calibration: development results

[Protocol frozen before scoring](https://github.com/SyedKamranT/OPENEND/blob/1a47620a8a25c7dee5228ee3fcfc35c7fbca8075/docs/protocol-constructive-headroom-v1.md).
This run used 96 public synthetic streams in eight blocks, five fixed
existing-bin-only references, zero model calls, and no search. The
[machine-readable report](../data/benchmark/constructive-headroom-v1.json)
retains every block, both families and the separate controls.

| Family | First Fit | Best Fit | Worst Fit | Blend 4 | Restricted SS | Offline OPT |
|---|---:|---:|---:|---:|---:|---:|
| Pairs | 3,190 | 3,131 | 3,476 | 3,134 | 3,190 | 2,880 |
| Triplets | 3,111 | 3,105 | 3,214 | 3,106 | 3,119 | 2,880 |
| Total | 6,301 | 6,236 | 6,690 | 6,240 | 6,309 | 5,760 |

Each input contains exactly 6,000 units, and its offline witness packs
them in 60 bins of capacity 100. The lower and upper bounds agree in
all 96 cases. No sorted multiset repeats. Each online assignment is
separately checked for capacity and for unjustified new-bin opening.

Best Fit wins the pooled comparison. The offline gap is **476/6,236 =
7.63%**, above the frozen 3% calibration line. A 1% saving requires
6,173 bins or fewer, i.e. 63/476 = 13.24% of the offline gap, compared
with [282/338 = 83.43% on the earlier suite](certified-histogram-headroom-dec17.md).
This changes the benchmark and reference, not the performance of an algorithm.
The family regression limit remains 5%. None of the eight blocks has the
1% target ruled out by the offline bounds.

The separate exact-fit-else-loose rule used eight bins versus ten for each
reference on four deliberately constructed control cases. This verifies
that the action checker permits an online win on those cases, **not** that
it is achievable on the 96-case panel. The panel reuses known workload
ideas and is not a blind test. Do not start further inference until there
is a representative, independently specified online positive control.

## Reproduce from the repository root

```sh
PYTHONPATH=src python -m openend.constructive_headroom > /tmp/constructive-report.json
cmp /tmp/constructive-report.json data/benchmark/constructive-headroom-v1.json
PYTHONPATH=src python -m pytest -q tests/integration/test_constructive_headroom.py
```

The report includes the SHA-256 of the ordered input and witness records.
The verifier uses only Python's standard library and the repository.
