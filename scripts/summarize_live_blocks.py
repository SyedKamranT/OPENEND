"""Summarize verified complete OPENEND block runs without inference."""
import argparse
from collections import Counter
import json
from pathlib import Path
from statistics import median


def summarize(path):
    get = lambda name: json.loads((path / name).read_text())
    m, blocks, evaluation = get("run_manifest.json"), get("runs.json"), get("evaluation.json")
    if m["status"] != "completed":
        raise ValueError("only finalized complete studies can be summarized")
    outcomes = []
    rollout = []
    for block, runs in enumerate(blocks):
        by = {(r["seed"], r["arm"]): r for r in runs}
        for seed in m["plan"]["search"]["seeds"]:
            un, wt = (by[(seed, arm)] for arm in ("uniform", "reference_weighted"))
            changes = 0
            for a, b in zip(un["events"], wt["events"], strict=True):
                assert a["request"]["seed"] == b["request"]["seed"]
                changed = a["selection"]["parent"] != b["selection"]["parent"]
                changes += int(changed)
                rollout.append((a,b,changed))
            row = next(r for r in evaluation["pairs"] if r["block"] == block and r["run"] == seed)
            outcomes.append({
                "block": block, "seed": seed,
                "uniform_eval_bins": row["scores"]["uniform"]["total_bins"],
                "weighted_eval_bins": row["scores"]["reference_weighted"]["total_bins"],
                "uniform_fallback": un["selected"]["used_fallback"],
                "weighted_fallback": wt["selected"]["used_fallback"],
                "changed_parent_positions": changes,
            })
    by_arm = {}
    for index, arm in enumerate(("uniform","reference_weighted")):
        es = [r[index] for r in rollout]
        timing = [e["metadata"]["wall_seconds"] for e in es if "wall_seconds" in e["metadata"]]
        by_arm[arm] = {
            "slots": len(es), "sent": sum(e["metadata"].get("request_sent") is True for e in es),
            "statuses": dict(Counter(e["status"] for e in es)),
            "input_tokens": sum(e["usage"].get("input_tokens", 0) for e in es),
            "output_tokens": sum(e["usage"].get("output_tokens", 0) for e in es),
            "median_wall_seconds": round(median(timing),3) if timing else None,
            "distinct_valid_expressions": len({json.dumps(e["policy"], sort_keys=True) for e in es if "policy" in e}),
        }
    return {"kind": m["experiment_kind"], "model": m["backend"]["model"],
            "digest": m["backend"]["model_digest"], "same_dataset_plan": m["plan"],
            "by_arm": by_arm, "parent_changes": sum(int(r[2]) for r in rollout),
            "paired_positions": len(rollout), "paired_outcomes": outcomes}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    args = p.parse_args()
    print(json.dumps(summarize(args.run), indent=2))
