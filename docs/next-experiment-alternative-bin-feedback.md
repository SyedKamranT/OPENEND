# Prospective diagnostic: existing-bin alternatives in Best Fit feedback

Freeze this protocol and every prompt before making a request. Keep Best Fit fixed and
use the same deterministic selected-bin training trace as the previous feedback study.
The treatment adds exactly one positional field with the next-best feasible existing bin
(excluding the selected one), chosen by minimum residual before placement then lowest
bin index. Include its bin index and before-placement residual, or null. No hindsight
search or counterfactual optimum; this changes available information and prompt length.

Use two new synthetic blocks (master 2026121605), 12 training and 12 development
streams per family, paired generation seeds 44001–44004, and alternate arm order
by seed position. Use the identical local Qwen2.5-Coder 1.5B model digest, original
bounded JSON grammar and sampling options, with 512 output tokens, 16 total calls,
and no retry. Preserve requests, responses and actual usage. Stop on terminal error.

Select the strongest strict training winner per arm and block, ties to the earliest
prespecified seed, else Best Fit. Freeze both arms' selections before scoring their
development streams. Report attempts, validity, wins, tokens and bin counts by block.
No treatment training wins means headroom was not demonstrated under this design.
A training win that vanishes on development is not a utility improvement; a winner
on both development blocks would be a replication candidate only. Two blocks cannot
establish equivalence, equal-compute efficiency, general utility, or novelty.
