# How often does weighting change the first parent?

This calibration holds the three-reference archive fixed and uses no packing scores or model calls. It is distinct from the audit of evolving archives in the live comparison. The draw count (10,000), seed (202612160330), and 1 percentage-point agreement check were fixed before execution.

```sh
PYTHONPATH=src python scripts/calibrate_reference_exposure.py
```

- In the actual archive order (Best Fit, First Fit, Worst Fit), the uniform probabilities are 33.33% each. The weighted probabilities are 36.68%, 31.66%, and 31.66%.
- With the same random draw in both conditions, the exact parent disagreement is **5.03%**. The implementation changed parents on **507 of 10,000** draws (5.07%). Across the six common orderings, disagreement ranges from 3.35% to 5.03%; this is an ordering check, not a proposed change to the algorithm.
- Under that *fixed archive* and independent shared draws, there is a **19.2%** chance of no changes in 32 positions. At this rate, 180 draws give at least a 95% chance of seeing five or more changes. Neither number generalizes to evolving archives, and neither is outcome power or a recommendation to spend 180 model calls.

The main caution for the next test: verify proposal headroom and parent exposure separately. First calibrate exposure without looking at new utility scores. Then freeze independent development blocks, matched budgets and an exposure reporting criterion. If realized exposure is weak, label the comparison uninformative about weighting rather than selecting seeds, changing ordering, or extending the run after seeing outcomes.
