"""Audit realized and conditional parent separation in replayed block-run records."""
import argparse
from itertools import accumulate
import json
from math import isclose
from pathlib import Path


def same_draw_disagreement(left, right):
    """Probability ordered inverse-CDF selections differ for one shared uniform draw."""
    def intervals(d):
        ids, p = d["policy_ids"], d["probabilities"]
        if (not ids or len(ids) != len(p) or min(p) < 0
                or not isclose(sum(p), 1.0, abs_tol=1e-10)):
            raise ValueError("invalid parent distribution")
        cuts = [0.0, *accumulate(p)]
        cuts[-1] = 1.0
        return [(k, cuts[i], cuts[i + 1]) for i, k in enumerate(ids)]

    a, b = intervals(left), intervals(right)
    same = sum(max(0.0, min(hi, hi2) - max(lo, lo2))
               for key, lo, hi in a for key2, lo2, hi2 in b if key == key2)
    return max(0.0, min(1.0, 1.0 - same))


def audit(blocks):
    rows = []
    for index, runs in enumerate(blocks):
        if any(not r["complete"] for r in runs):
            raise ValueError("only full pairs may be compared")
        by_arm = {(r["seed"], r["arm"]): r for r in runs}
        for seed in sorted({r["seed"] for r in runs}):
            u = by_arm[(seed, "uniform")]["events"]
            w = by_arm[(seed, "reference_weighted")]["events"]
            for step, (a, b) in enumerate(zip(u, w, strict=True)):
                x, y = a["selection"]["selection"], b["selection"]["selection"]
                rows.append({
                    "block": index,
                    "seed": seed,
                    "step": step,
                    "same_ordered_archive": x["policy_ids"] == y["policy_ids"],
                    "conditional_disagreement": same_draw_disagreement(x, y),
                    "parents_differ": a["selection"]["parent"] != b["selection"]["parent"],
                })
    return rows


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    args = p.parse_args()
    rows = audit(json.loads((args.run / "runs.json").read_text()))
    print(json.dumps(rows, indent=2))


if __name__ == "__main__":
    main()
