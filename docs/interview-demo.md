# OPENEND interview walkthrough

**Question:** If two bin-packing policy searches use the same seed, proposer, grammar,
budget and scoring function, does weighting parent selection by behavioral distance
lead to a policy that uses fewer bins?

## Run it from the checkout

Linux/macOS:

```sh
PYTHONPATH=src python -m openend interview-demo --output results/raw/interview-demo
PYTHONPATH=src python -m openend.utility_runner replay results/raw/interview-demo
```

Windows PowerShell:

```powershell
$env:PYTHONPATH = "src"
python -m openend interview-demo --output results/raw/interview-demo
python -m openend.utility_runner replay results/raw/interview-demo
```

Use Python 3.11–3.13 and a new output path for the first command. This uses standard
library dependencies, a seeded offline mutation backend, and training data only. It
needs no model, API key, network, or container. It does not run generated Python.

## What to show

1. **Design:** The two matched arms differ in how they sample parents: uniformly or
   by distance from fixed reference behaviors. Bounded policy expressions are
   interpreted as data, and candidate selection uses total training bins.
2. **Result:** Across 3 seeds and 240 mutation attempts, selected parents differ at
   35/120 paired positions. Both arms use 1,476 training bins in every seed and both
   fall back to Best Fit. The selection change was observable; no gain was observed.
3. **Evidence:** Replay matches all 240 recorded attempts with zero model calls,
   checking input/output hashes and recomputing requests, scores, and archive
   decisions from saved responses. Point to `run_manifest.json` and
   `events.jsonl` in the output directory. Replay detects accidental alteration
   against the saved manifest; this is not a signed or tamper-proof audit log.
4. **Limits and next test:** This is a repeatable engineering demonstration on a
   reused training suite, not a holdout, equivalence or novelty test. Parent matches
   also reflect downstream archive differences. A next study would fix the comparison,
   budget and outcome before running on independent benchmark blocks. Local-model
   and native-runtime work are outside this demo.

## 60-second explanation

> I built an experiment to separate a change in search behavior from a useful
> improvement. I paired the random seeds and changed only the parent sampling rule.
> The experiment picked different parents in 35 of 120 matched positions, but neither
> arm beat Best Fit. I kept the experiment reproducible: a saved-response replay
> reconstructs the decisions and verifies the logged evidence without calling a
> model. The result tells me the weighting changed the search on these inputs,
> not that weighting never works.
