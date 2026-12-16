# Exact-expression training score cache

The [upstream comparison](upstream-comparison-dec16.md) highlighted evaluation cost as a tractable first improvement. OPENEND now reuses a score only when the full canonical expression repeats inside one execution on the same training suite. Each suite/block gets a fresh cache. The generator still runs every attempt, and the archive still observes every valid proposal. No model calls are removed, and no approximate or probe-based equivalence is used.

In two deterministic offline runs with distinct synthetic training suites, each with 240 proposal slots, instrumented full evaluator invocations fell from **258 to 120** per suite (138 fewer, 53.5%). The result objects and event journals were identical with caching off and on, including all selected policies and bin counts. The count includes scoring the reference policies. This is measured evaluator work, not a measured wall-clock speedup or a packing-quality gain.

```sh
PYTHONPATH=src python -m pytest -q -s tests/integration/test_utility_memoization.py
```
