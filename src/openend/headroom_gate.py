"""Prove when an offline lower bound rules out a requested online improvement."""

import argparse
import json
from collections import defaultdict

from .artifacts import digest
from .ss_length_sweep import run

REFERENCES = ("best_fit", "restricted", "sum_squares")


def gate(baseline, lower, improvement_bps=100):
    """Use integer arithmetic; not ruled out is not an achievability claim."""
    if any(type(x) is not int for x in (baseline, lower, improvement_bps)):
        raise ValueError("bin counts and basis points must be integers")
    if not 0 < lower <= baseline or not 0 <= improvement_bps <= 10000:
        raise ValueError("invalid counts or threshold")
    target = baseline * (10000 - improvement_bps) // 10000
    return {
        "status": "IMPOSSIBLE" if lower > target else "NOT RULED OUT",
        "baseline_bins": baseline,
        "offline_lower_bound": lower,
        "target_max_bins": target,
        "max_potential_savings_bins": baseline - lower,
        "required_savings_bins": baseline - target,
        "improvement_bps": improvement_bps,
    }


def audit_sweep(rows, improvement_bps=100):
    groups = defaultdict(list)
    for row in rows:
        groups[(*row["workload"], row["length"])].append(row)
    if not groups:
        raise ValueError("no benchmark rows")
    cells = []
    for (max_item, capacity, length), cases in sorted(groups.items()):
        if len({row["seed"] for row in cases}) != len(cases):
            raise ValueError("duplicate seed in benchmark cell")
        refs = {name: sum(c[name] for c in cases) for name in REFERENCES}
        reference = min(refs, key=refs.get)
        # The in-process length sweep independently validates each reference packing.
        lower = sum(c["lower_bound"] for c in cases)
        cells.append({
            "workload": [max_item, capacity],
            "length": length,
            "cases": len(cases),
            "reference": reference,
            "reference_totals": refs,
            **gate(refs[reference], lower, improvement_bps),
        })
    return {
        "source": "openend.ss_length_sweep.run",
        "rows_sha256": digest(rows),
        "lower_bound_method": "sum per-stream max(volume ceiling, count of large items)",
        "reference_selection": "strongest fixed observed reference per cell, never per-stream oracle",
        "scope": "public calibration, not an online achievability certificate",
        "model_calls": 0,
        "cells": cells,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--improvement-bps", type=int, default=100)
    args = parser.parse_args()
    # Recompute the public sweep; never accept an unchecked external lower bound.
    print(json.dumps(audit_sweep(run()["rows"], args.improvement_bps), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
