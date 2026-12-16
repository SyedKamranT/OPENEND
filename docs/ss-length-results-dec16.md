# Where Sum of Squares beats Best Fit

A [frozen public calibration](protocol-ss-length-v1.md) on three distributions discussed by [Csirik et al.](https://arxiv.org/abs/cs/0210013). Each distribution used 96 independently generated streams, with prefixes shared across lengths. Positive values are mean bins saved against Best Fit; brackets are descriptive paired bootstrap intervals.

| Workload | Items | Published Sum of Squares | Restricted opening | Mean early openings, published |
| --- | ---: | ---: | ---: | ---: |
| U{8,11} | 60 | -0.125 [-0.219, -0.042] | -0.052 [-0.115, 0.010] | 2.7 |
| U{8,11} | 300 | 0.188 [0.042, 0.333] | 0.146 [0.010, 0.271] | 14.9 |
| U{8,11} | 1000 | 0.771 [0.573, 0.969] | 0.740 [0.563, 0.938] | 51.6 |
| U{9,12} | 60 | -0.021 [-0.125, 0.073] | -0.094 [-0.167, -0.031] | 2.7 |
| U{9,12} | 300 | 0.219 [0.083, 0.344] | 0.094 [-0.031, 0.219] | 13.1 |
| U{9,12} | 1000 | 0.802 [0.615, 0.990] | 0.542 [0.365, 0.708] | 42.5 |
| U{10,11} | 60 | -0.292 [-0.448, -0.135] | -0.073 [-0.135, -0.010] | 4.3 |
| U{10,11} | 300 | 0.135 [-0.177, 0.438] | -0.125 [-0.229, -0.021] | 22.7 |
| U{10,11} | 1000 | 0.688 [0.104, 1.250] | -0.271 [-0.490, -0.063] | 71.1 |

- **The benchmark detected a reversal.** In each distribution, published Sum of Squares used more bins on average at 60 items and fewer at 1,000. At 1,000, its mean savings were about 0.13%–0.19% of Best Fit's bin count, below OPENEND's 1% practical threshold. These are finite results on these streams, not estimates of asymptotic rates.
- **Allowing early openings mattered most on the symmetric case.** At 1,000 items, published Sum of Squares used 0.688 fewer bins than Best Fit on average for U{10,11}; the restricted version used 0.271 more. This compares two action sets under the same scoring rule, not a claim about all early-opening policies.
- **Benchmark implication.** Keep the short synthetic suites for diagnosing failure modes, but do not use them alone to judge the quality of learned heuristics. Add literature workloads alongside the primary suite and report each separately. Comparing methods with different choices about when to open a bin requires an explicit ablation. No OPENEND-generated improvement was observed or tested here.

Run `PYTHONPATH=src python -m openend.ss_length_sweep > ss-length.json`.
The reference run checked 864 paired prefix cases per candidate arm, called no model, and replayed byte-for-byte.
Recorded output SHA-256: `97c93beda21f0a897e8010d480dc0a267d3c8b9dae43ac585487dcf8d457b1c1`.
