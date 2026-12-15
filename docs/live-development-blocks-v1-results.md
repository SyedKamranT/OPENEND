# Live development-block comparison: December 16, 2026

We ran the [frozen protocol](live-development-blocks-v1.md) with local CPU inference through Ollama 0.40.22. Each model had 64 proposal slots: 2 synthetic blocks × 2 search seeds × 2 selection arms × 8 calls. Both runs filled their budgets and replayed all attempts from saved responses without inference.

| Local model | Valid / live requests | Different parents | Training ties / wins over Best Fit | Reference fallback | Median request time |
| --- | ---: | ---: | ---: | ---: | ---: |
| Qwen2.5-Coder 1.5B Q4_K_M | 64 / 64 | 5 / 32 | 17 / 0 | 8 / 8 | 0.59 s |
| Qwen3.5 9B Q4_K_M | 64 / 64 | 0 / 32 | 6 / 0 | 8 / 8 | 6.28 s |

All selected policies were Best Fit. Each model and arm used **1,501 bins on block 0** and **1,464 bins on block 1** on the development-evaluation streams after training selection was frozen. These are two blocks, not 32 independent observations. No useful improvement was observed, and this pilot cannot establish equivalence or rank the models generally.

For 1.5B, two of the five changed parent selections happened while the ordered archive still matched between arms. For 9B, all 32 ordered archives matched at selection time, and the shared draws never changed the parent despite different sampling weights. The 9B run therefore provided no observed parent separation. Timing is descriptive for this CPU, model configuration and workload.

Full model digests: `d7372fd828518a4d38b1eb196c673c31a85f2ed302b3d1e406c4c2d1b64a0668` (1.5B), `56671c2ab9385f9cfcb404638e32cd62d88e3501d44822208363c010179a3c90` (9B). The replay command for either saved run is `PYTHONPATH=src python -m openend.block_runner replay /path/to/saved-run`. Raw journals are retained separately.

For the next mechanism study, audit parent exposure before interpreting utility. Do not select seeds or extend the run based on these utility results.
