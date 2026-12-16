# Live histogram feature pilot

The [frozen protocol](protocol-histogram-live-v1.md) tested exactly one feature: the change in the squared load histogram. We made 16 real requests to local Qwen2.5-Coder 1.5B, pinned to digest d7372fd828518a4d38b1eb196c673c31a85f2ed302b3d1e406c4c2d1b64a0668. All 16 outputs validated; 12 triples were unique. Evaluating the identical proposals with and without the feature changed placements on the training suite for 14 of 16 proposals, counted by attempts. Assignment differences can propagate downstream.

| Selection | Train bins (48 prefix cases) | Fresh dev bins (96 prefix cases) |
| --- | ---: | ---: |
| Best Fit | 14,127 | 28,063 |
| Restricted Sum of Squares | 14,123 | 28,046 |
| Frozen deterministic restricted blend | 14,117 | 28,024 |
| Feature active: selected triple (1, 2, 3) | 14,116 | 28,028 |
| Feature masked: fallback to restricted blend | 14,117 | 28,024 |

The active arm saved one training bin but used four more bins than the strongest deterministic reference on fresh development. Neither arm met the 1% screen. This is a small paired pilot on public synthetic distributions, not proof that the feature is useless. No external API or arbitrary generated code was used. Focused regression suite: 19 passed. Offline replay matched all four hashed evidence files exactly. Fresh development input digest: `6e3123091ed822e3dc24144d905f2fc1a06f15a25d322222678162cfdaafa5c7`.

Reproduce using `PYTHONPATH=src python -m openend.histogram_live run-dir` with local Ollama and the pinned model; replay retained responses offline with `PYTHONPATH=src python -m openend.histogram_live replay-dir --replay run-dir`. Raw response evidence is stored separately.
