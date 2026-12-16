# Prospective residual-reservation hinge diagnostic

Freeze this protocol, source, and 27-row canonical registry before any outcome score.
For each feasible existing bin, score `-gap - λ * max(0, t-gap) + b * exact_fit`,
using the existing normalized gap and original stable tie rule. Enumerate thresholds
0.05, 0.1, 0.2, 0.3; per threshold penalties 1.5, 2, 4; per penalty bonuses 0, 1.
These are 24 bounded JSON candidates plus First Fit, Best Fit, and Worst Fit controls.
This is the existing interpreter's language, not necessarily the narrow live-output
grammar. No newly generated code or external model calls are used.

Before scoring, test all registry entries on a separate behavior-only probe suite:
master 2026121607, block 0 train, two streams per family. Compare each item’s assigned
bin number (numbered by opening order) against Best Fit. A difference may propagate
after a previous choice, so disagreement is descriptive, not an independent decision
count. Report each candidate's rate and stop before outcomes if all candidates match.
Do not prune or select policies using probe evidence.

Use master 2026121608 for blocks 0 and 1, 12 streams per family per partition.
Use training scores only: strictly beat Best Fit, breaking ties by registry order,
otherwise retain Best Fit. Freeze and hash both selected policies and training results
before loading either development partition. On development, score only the selections
and reference controls. Report totals, family results, and the locked practical screen:
at least 1% less than the strongest aggregate reference with no family above 105% of
that reference. New synthetic streams are from existing families, not new distributions.
No statistical superiority, generalization, equivalence, or novelty claim.
