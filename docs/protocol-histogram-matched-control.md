# Matched no-model histogram control

Predeclared control seed: 2026121601, domain separated from all benchmark seeds.
Draw 16 triples uniformly, with replacement, with each coefficient an integer
from -16 to +16. Do not redraw duplicates. The proposed local Ollama arm also
gets exactly 16 attempts in the same coefficient grammar. Invalid or duplicate
model outputs consume attempts. This matches candidate-attempt ceilings, not
wall time or unique evaluator work; report both. No model is used by the control.

Use the prospective protocol's exact training/evaluation suites, action set,
fixed references, full and masked arms, first strict training-win selector,
and 1%/5% practical screen. Preserve candidate/eval separation. If the gate
proves an impossible target, neither arm should search. If it does not, run the
control with `PYTHONPATH=src python -m openend.histogram_control`. For an
approved exploratory local comparison, only use `histogram_prospective --live`
after saving the decision conditions. Compare evaluator hashes and score
both arms, not only a favorable result; never call it a clean final holdout.
The deterministic control is one seeded baseline, not evidence of universal
non-LLM performance. A confirmatory run needs new preregistered streams and
more paired seeds; repeat inference on the old prompt alone is not a priority.
