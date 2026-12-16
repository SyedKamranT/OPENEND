"""Paired public length sweep on the discrete uniform workloads of Csirik et al."""

import hashlib
import json
import random
from statistics import mean

from .benchmark import Instance, reference_pack
from .sum_squares_baseline import sum_squares

WORKLOADS = ((8, 11), (9, 12), (10, 11))
LENGTHS = (60, 300, 1000)
SEEDS = 96
RESAMPLES = 2000
DOMAIN = "openend-ss-length-sweep-v1"


def rng_for(*labels):
    joined = ":".join(map(str, (DOMAIN, *labels)))
    return random.Random(int.from_bytes(hashlib.sha256(joined.encode()).digest(), "big"))


def stream(max_item, capacity, seed):
    rng = rng_for("input", max_item, capacity, seed)
    return tuple(rng.randint(1, max_item) for _ in range(max(LENGTHS)))


def compare(saved, rng):
    data = sorted(
        sum(saved[rng.randrange(len(saved))] for _ in saved) / len(saved)
        for _ in range(RESAMPLES)
    )
    return {
        "mean_saved": mean(saved),
        "ci95": [data[int(q * (len(data) - 1))] for q in (0.025, 0.975)],
        "wins": sum(x > 0 for x in saved), "ties": sum(x == 0 for x in saved),
        "losses": sum(x < 0 for x in saved),
    }


def run():
    rows, cells = [], []
    for max_item, capacity in WORKLOADS:
        for seed in range(SEEDS):
            items = stream(max_item, capacity, seed)
            for length in LENGTHS:
                inst = Instance(f"u-{max_item}-{capacity}/{seed}/{length}", "discrete_uniform",
                                capacity, items[:length])
                bf = reference_pack("best_fit", inst)[0]
                full, _, early = sum_squares(inst)
                restricted, _, late = sum_squares(inst, allow_early_open=False)
                if min(bf, full, restricted) < inst.lower_bound or late:
                    raise ValueError("invalid packing or restricted opening")
                rows.append({
                    "workload": [max_item, capacity], "seed": seed, "length": length,
                    "best_fit": bf, "sum_squares": full, "restricted": restricted,
                    "volume": sum(inst.items), "lower_bound": inst.lower_bound,
                    "early_openings": early,
                })
        for length in LENGTHS:
            cell = [r for r in rows if r["workload"] == [max_item, capacity]
                    and r["length"] == length]
            keys = ("best_fit", "sum_squares", "restricted")
            # Both interval series use the same resample indices for a given cell.
            cells.append({
                "workload": [max_item, capacity], "length": length, "seeds": len(cell),
                "mean_bins": {k: mean(r[k] for r in cell) for k in keys},
                "mean_unused_bin_units": {
                    k: sum(r[k] * capacity - r["volume"] for r in cell)
                    / (capacity * len(cell)) for k in keys
                },
                "vs_best_fit": {k: compare([r["best_fit"] - r[k] for r in cell],
                                          rng_for("bootstrap", max_item, capacity, length))
                                for k in keys[1:]},
                "mean_early_openings": mean(r["early_openings"] for r in cell),
            })
    return {"scope": "public_benchmark_calibration", "model_calls": 0,
            "cells": cells, "rows": rows}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
