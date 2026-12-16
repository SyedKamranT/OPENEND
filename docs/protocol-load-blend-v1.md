# Frozen finite search: load profiles × optional early opening

Question: does a small, interpretable blend of Best Fit and Sum of Squares retain
its gains on fresh draws, and does that depend on the option to open a new bin
early? This is a deterministic reference search, not an LLM result.

Use both action sets: open a new bin only when none fit, or always allow it.
For old bin load h, capacity C, and m currently nonfull bins, minimize
(16-w)*(C-h)*2*(m+1) + w*C*delta, where delta is the change in the
[Sum of Squares](https://arxiv.org/abs/cs/0210013) objective from placement.
Treat the unused new bin as h=0. Compare each action set with the same six
integer weights w = 0, 1, 2, 4, 8, 16. At w=0 the rule takes highest load,
then oldest bin; at w=16 it exactly matches the published score and tie rule
(highest prior load, then newest), or its restricted-opening ablation.
Intermediate weights use the Sum of Squares tie rule. This comparison
tests load-aware blending and the option to open early, not a pure
global-information ablation for every intermediate policy.

For U{8,11}, U{9,12}, U{10,11}, use lengths 300 and 1,000. Derive each
1,000-item stream from SHA-256 of domain, partition, workload and seed; pair
prefixes and policy comparisons within each stream. Use 16 seeds per
workload for train, 32 separately generated seeds per workload for evaluation.
Sort train weights by pooled bin count then smaller weight, freeze one per
action set, and only then generate evaluation streams. Score Best Fit, both
chosen weights, and the two fixed weight-16 endpoints on evaluation. Save
per-family/length bin differences, wins/ties/losses and early opens. Report
all cells and both action sets. The locked practical threshold is at least
1% pooled bins saved against Best Fit with no family >5% worse. Lengths reuse
prefixes and are not independent samples. This is a public benchmark with
fresh draws, not an untouched final paper holdout. No model calls.
