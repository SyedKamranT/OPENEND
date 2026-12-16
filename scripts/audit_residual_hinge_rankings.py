"""Separate true score reversals from tie-order effects for fixed unit capacity gaps."""
import json
from itertools import combinations

from openend.policy import Policy
from openend.residual_hinge import registry

CAPACITY = 100


def rank_audit(policy):
    strict = exact_fit_strict = ties = 0
    # gap features depend only on post-placement residual/capacity, and an item
    # of size 1 makes every integer residual from 0 to 99 feasible.
    for low, high in combinations(range(CAPACITY), 2):
        prefer_high_forward = policy.choose(1, (low + 1, high + 1), CAPACITY) == 1
        prefer_high_reversed = policy.choose(1, (high + 1, low + 1), CAPACITY) == 0
        if prefer_high_forward and prefer_high_reversed:
            strict += 1
            exact_fit_strict += low == 0
        elif prefer_high_forward != prefer_high_reversed:
            ties += 1
    return {"strict_reversals": strict, "exact_fit_strict_reversals": exact_fit_strict,
            "tie_pairs": ties}


def main():
    assert rank_audit(Policy.from_object({"expression": ["neg", "gap"]})) == {
        "strict_reversals": 0, "exact_fit_strict_reversals": 0, "tie_pairs": 0}
    rows = [{k: row[k] for k in ("threshold", "penalty", "exact_bonus")} |
            rank_audit(Policy.from_object(row["policy"]))
            for row in registry() if row["role"] == "candidate"]
    print(json.dumps({"gap_pairs_per_policy": 4950, "rows": rows}, indent=2))


if __name__ == "__main__":
    main()
