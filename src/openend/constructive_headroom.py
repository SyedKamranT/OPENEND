"""Public, no-inference constructive gap calibration; see protocol-constructive-headroom-v1."""

import hashlib
import json
import random

from .artifacts import digest
from .benchmark import Instance, check_certificate, reference_pack
from .load_blend import blend
from .sum_squares_baseline import sum_squares

DOMAIN = "openend-constructive-headroom-v1"
FAMILIES = ("pairs", "triplets")
REFERENCES = ("first_fit", "best_fit", "worst_fit", "fixed_blend", "restricted_ss")


def planted(block, family, replicate):
    if family not in FAMILIES:
        raise ValueError("unexpected family")
    label = f"{DOMAIN}:{block}:{family}:{replicate}"
    rng = random.Random(int.from_bytes(hashlib.sha256(label.encode("ascii")).digest(), "big"))
    tagged = []
    for j in range(60):
        if family == "pairs":
            a = rng.randint(15, 49)
            group = (a, 100 - a)
        else:
            a, b = rng.randint(20, 40), rng.randint(20, 40)
            group = (a, b, 100 - a - b)
        tagged.extend((item, j) for item in group)
    rng.shuffle(tagged)
    labels = {}
    witness = [labels.setdefault(j, len(labels)) for _, j in tagged]
    instance = Instance(label, family, 100, tuple(item for item, _ in tagged))
    if check_certificate(instance, witness) != 60 or sum(instance.items) != 6000:
        raise ValueError("offline packing and exact volume must agree")
    return instance, witness


def checked_online(instance, path):
    bins = check_certificate(instance, path)
    loads = []
    for item, index in zip(instance.items, path, strict=True):
        if index == len(loads):
            if any(h + item <= instance.capacity for h in loads):
                raise ValueError("early opening")
            loads.append(0)
        loads[index] += item
    return bins


def scores(x):
    paths = {name: reference_pack(name, x)[1] for name in REFERENCES[:3]}
    paths["fixed_blend"] = blend(x, 4, optional_open=False)[1]
    paths["restricted_ss"] = sum_squares(x, allow_early_open=False)[1]
    return {key: checked_online(x, path) for key, path in paths.items()}


def exact_else_loose(x):
    path, loads = [], []
    for item in x.items:
        eligible = [j for j, h in enumerate(loads) if h + item <= x.capacity]
        if eligible:
            j = min(eligible, key=lambda k: (loads[k] + item != x.capacity, loads[k], k))
        else:
            j = len(loads)
            loads.append(0)
        path.append(j)
        loads[j] += item
    return checked_online(x, path)


def controls():
    cases = []
    for suffix in ((2, 4, 3), (3, 6)):
        for prefix in ((4, 7), (7, 4)):
            x = Instance("control", "outside_suite", 10, prefix + suffix)
            cases.append(
                {"items": x.items, "references": scores(x), "witness": exact_else_loose(x)}
            )
    return cases


def summary(rows, winner):
    bins = {key: sum(r["bins"][key] for r in rows) for key in REFERENCES}
    optimum = len(rows) * 60
    baseline = bins[winner]
    target = baseline * 99 // 100
    return {
        "cases": len(rows),
        "bins": bins,
        "offline_optimum": optimum,
        "offline_headroom": baseline - optimum,
        "target_max_bins": target,
        "target_status": "IMPOSSIBLE" if optimum > target else "NOT RULED OUT",
    }


def run():
    identities, streams, rows = set(), [], []
    for block in range(8):
        for family in FAMILIES:
            for rep in range(6):
                x, witness = planted(block, family, rep)
                key = tuple(sorted(x.items))
                if key in identities:
                    raise ValueError("duplicate multiset")
                identities.add(key)
                streams.append((x.instance_id, x.items, witness))
                rows.append({"block": block, "family": family, "bins": scores(x)})
    winner = min(REFERENCES, key=lambda k: sum(row["bins"][k] for row in rows))
    overall = summary(rows, winner)
    roomier = 100 * overall["offline_headroom"] >= 3 * overall["bins"][winner]
    return {
        "protocol": DOMAIN,
        "model_calls": 0,
        "scope": "public_calibration_only",
        "suite_and_witness_sha256": digest(streams),
        "reference": winner,
        "overall": overall,
        "roomier": roomier,
        "families": {f: summary([r for r in rows if r["family"] == f], winner) for f in FAMILIES},
        "blocks": [summary([r for r in rows if r["block"] == i], winner) for i in range(8)],
        "separate_positive_controls": controls(),
    }


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
