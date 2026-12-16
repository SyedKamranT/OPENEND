"""Post-hoc residual-hinge failure analysis on the two existing training blocks."""

import json
from collections import Counter, defaultdict

from .benchmark import pack, reference_pack
from .development_blocks import record, suite
from .policy import Policy
from .residual_hinge import OUTCOME_MASTER, registry


def first_difference(instance, reference, candidate):
    """Both assignments share the same state up to the first changed placement."""
    remaining = []
    for step, (item, ref, other) in enumerate(
        zip(instance.items, reference, candidate, strict=True)
    ):
        if ref != other:
            if max(ref, other) >= len(remaining):
                raise ValueError("a changed placement must have two feasible existing bins")
            before, after = remaining[ref] - item, remaining[other] - item
            if not 0 <= before < after:
                raise ValueError("hinge must choose a strictly wider gap to diverge")
            return {
                "step": step, "item": item, "best_fit_gap": before,
                "candidate_gap": after,
                "kind": "forgone_exact_fit" if before == 0 else "wider_positive_gap",
            }
        if ref == len(remaining):
            remaining.append(instance.capacity)
        remaining[ref] -= item
    return None


def summarize(rows, keys):
    groups = defaultdict(Counter)
    for row in rows:
        group = groups[tuple(row[k] for k in keys)]
        delta = row["delta"]
        group.update({"comparisons": 1, "net_extra_bins": delta,
                      "better": int(delta < 0), "tied": int(delta == 0),
                      "worse": int(delta > 0)})
    return [{**dict(zip(keys, key, strict=True)), **counts}
            for key, counts in sorted(groups.items())]


def run():
    candidates = [entry for entry in registry() if entry["role"] == "candidate"]
    rows, suite_hashes = [], []
    for block, expected in enumerate((1466, 1465)):
        instances = suite(OUTCOME_MASTER, block, "train", 12)
        suite_hashes.append(record(OUTCOME_MASTER, block, "train", 12)["sha256"])
        baseline = [reference_pack("best_fit", instance) for instance in instances]
        if sum(bins for bins, _ in baseline) != expected:
            raise ValueError("published training Best Fit total did not reproduce")
        for entry in candidates:
            policy = Policy.from_object(entry["policy"])
            for instance, (ref_bins, ref_trace) in zip(instances, baseline, strict=True):
                bins, trace = pack(policy, instance)
                first = first_difference(instance, ref_trace, trace)
                if (first is None and bins != ref_bins) or (
                    entry["exact_bonus"] and first and first["kind"] == "forgone_exact_fit"
                ):
                    raise ValueError("inconsistent trajectory")
                rows.append({
                    "block": block, "instance": instance.instance_id, "family": instance.family,
                    "candidate": entry["id"], "bonus": entry["exact_bonus"],
                    "threshold": entry["threshold"], "penalty": entry["penalty"],
                    "ref_bins": ref_bins, "bins": bins, "delta": bins - ref_bins,
                    "kind": first["kind"] if first else "identical", "first": first,
                })
    return {
        "scope": "post_hoc_training_only", "model_calls": 0, "suite_hashes": suite_hashes,
        "family": summarize(rows, ("family",)),
        "family_bonus": summarize(rows, ("family", "bonus")),
        "first_choice": summarize(rows, ("kind",)),
        "first_choice_by_family": summarize(rows, ("family", "kind")),
        "block_candidate": summarize(rows, ("block", "candidate")),
        "rows": rows,
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
