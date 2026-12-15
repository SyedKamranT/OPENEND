"""Calibrate shared-draw disagreement on the unchanged, reference-only archive.

Fixed design: seed 202612160330, 10,000 paired draws; no scores or model calls.
Order sensitivity is descriptive only. Do not change production ordering.
"""
import itertools
import json
from math import comb
import random

from audit_parent_exposure import same_draw_disagreement
from openend.policy import REFERENCES
from openend.search import Archive

SEED = 202612160330
DRAWS = 10_000


def at_least(n, k, p):
    return 1 - sum(comb(n, i) * p**i * (1 - p)**(n-i) for i in range(k))


def run():
    archive = Archive()
    for policy in REFERENCES.values():
        archive.insert(policy, 0)  # No scores. Assert all references survive insertion.
    left, right = [archive.selection_diagnostics(sparse=x) for x in (False, True)]
    assert len(left["policy_ids"]) == len(REFERENCES)
    ids = {p.identity: name for name, p in REFERENCES.items()}
    p = same_draw_disagreement(left, right)
    a, b = random.Random(SEED), random.Random(SEED)
    observed = sum(archive.select(a, False)[0].identity != archive.select(b, True)[0].identity
                   for _ in range(DRAWS))
    assert abs(observed / DRAWS - p) < .01, "sampler and predicted disagreement differ"
    n = next(n for n in range(5, 1000) if at_least(n, 5, p) >= .95)
    sensitivity = []
    for order in itertools.permutations(range(len(ids))):
        def reorder(d):
            return {x: [d[x][i] for i in order] for x in ("policy_ids", "probabilities")}
        sensitivity.append(same_draw_disagreement(reorder(left), reorder(right)))
    return {
        "scope": "fixed reference archive; no utility scores and zero model calls",
        "seed": SEED, "draws": DRAWS,
        "ordered_references": [ids[i] for i in left["policy_ids"]],
        "uniform_probabilities": left["probabilities"],
        "weighted_probabilities": right["probabilities"],
        "exact_disagreement": p,
        "observed_disagreements": observed,
        "zero_in_32_probability": (1 - p)**32,
        "fixed_archive_draws_for_95pct_chance_of_at_least_five": n,
        "permutation_sensitivity_range": [min(sensitivity), max(sensitivity)],
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2))
