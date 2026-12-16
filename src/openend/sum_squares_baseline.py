"""Deterministic Sum of Squares reference for integral online bin packing."""

import json
from collections import Counter

from .benchmark import check_certificate, reference_pack
from .development_blocks import record, suite

MASTER = 2026121609
PER_FAMILY = 24


def placement(loads, counts, item, capacity, *, allow_early_open):
    """Minimize the change in squared counts of nonempty, nonfull load levels."""
    eligible = [(i, h) for i, h in enumerate(loads) if h + item <= capacity]
    if allow_early_open or not eligible:
        eligible.append((len(loads), 0))

    def key(choice):
        i, h = choice
        delta = 0
        if h:
            delta += 1 - 2 * counts[h]
        if h + item < capacity:
            delta += 1 + 2 * counts[h + item]
        return delta, -h, -i

    return min(eligible, key=key)[0]


def sum_squares(instance, *, allow_early_open=True):
    loads, assignments, counts = [], [], Counter()
    early = 0
    for item in instance.items:
        i = placement(loads, counts, item, instance.capacity,
                      allow_early_open=allow_early_open)
        if i == len(loads):
            early += any(load + item <= instance.capacity for load in loads)
            loads.append(0)
        old = loads[i]
        if old:
            counts[old] -= 1
        loads[i] += item
        if loads[i] < instance.capacity:
            counts[loads[i]] += 1
        assignments.append(i)
    return check_certificate(instance, assignments), assignments, early


def run():
    blocks = []
    for block in range(2):
        instances = suite(MASTER, block, "development_eval", PER_FAMILY)
        families = {}
        for item in instances:
            bf, _ = reference_pack("best_fit", item)
            full, _, early = sum_squares(item)
            restricted, _, unexpected = sum_squares(item, allow_early_open=False)
            if unexpected:
                raise ValueError("restricted baseline opened a bin early")
            row = families.setdefault(item.family, Counter())
            row.update({"best_fit": bf, "sum_squares": full,
                        "restricted_sum_squares": restricted, "early_opens": early,
                        "instances": 1, "full_wins": int(full < bf),
                        "restricted_wins": int(restricted < bf)})
        blocks.append({"block": block, "families": families,
                       "suite_sha256": record(MASTER, block, "development_eval",
                                              PER_FAMILY)["sha256"]})
    return {"model_calls": 0, "scope": "public_development_only", "blocks": blocks}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
