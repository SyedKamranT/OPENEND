import hashlib
import json
from pathlib import Path

from openend.benchmark import check_certificate
from openend.constructive_headroom import FAMILIES, checked_online, planted, run

SHA256 = "eec45846a8661722addbb856179327cf2ede0bc502e32be4ad58a6ac54e0aca6"
NOTEBOOK = (Path(__file__).resolve().parents[1] / "data/baselines/evaluator-v1"
            / "funsearch__bin_packing__bin_packing.ipynb.txt")


def priority(gap):
    """Port of the OR3 scorer in the pinned DeepMind notebook."""
    if gap <= 2:
        return 4
    for limit, score in ((3, 3), (5, 2), (7, 1), (9, 0.9), (12, 0.95),
                         (15, 0.97), (21, 0.98)):
        if gap <= limit:
            return score
    return 0.99


def verify_notebook():
    if hashlib.sha256(NOTEBOOK.read_bytes()).hexdigest() != SHA256:
        raise ValueError("Vendored FunSearch notebook hash mismatch")


def pack(instance, allow_early_open=False):
    loads, path, early = [], [], 0
    for item in instance.items:
        eligible = [j for j, load in enumerate(loads)
                    if load + item <= instance.capacity]
        if allow_early_open or not eligible:
            eligible.append(len(loads))
        j = max(eligible, key=lambda i: priority(instance.capacity - item - (
            loads[i] if i < len(loads) else 0)))
        if j == len(loads):
            early += int(len(eligible) > 1)
            loads.append(0)
        loads[j] += item
        path.append(j)
    verify = check_certificate if allow_early_open else checked_online
    return verify(instance, path), early


def transfer():
    verify_notebook()
    calibration = run()
    rows = []
    for block in range(8):
        for family in FAMILIES:
            for rep in range(6):
                x, _ = planted(block, family, rep)
                restricted, _ = pack(x)
                native, early = pack(x, allow_early_open=True)
                rows.append((block, family, restricted, native, early))

    def summary(group, baseline):
        restricted = sum(r[2] for r in group)
        return {"cases": len(group), "best_fit": baseline, "restricted": restricted,
                "native": sum(r[3] for r in group), "native_early_opens": sum(r[4] for r in group),
                "native_restricted_count_differences": sum(r[2] != r[3] for r in group)}

    overall = summary(rows, calibration["overall"]["bins"]["best_fit"])
    by_family = {
        f: summary([r for r in rows if r[1] == f], calibration["families"][f]["bins"]["best_fit"])
        for f in FAMILIES
    }
    benchmark = calibration["overall"]
    return {"notebook_sha256": SHA256, "suite_sha256": calibration["suite_and_witness_sha256"],
            "scope": "public_calibration_transfer_only", "model_calls": 0,
            "overall": overall, "families": by_family,
            "blocks": [summary([r for r in rows if r[0] == i],
                               calibration["blocks"][i]["bins"]["best_fit"]) for i in range(8)],
            "target_max_bins": benchmark["target_max_bins"],
            "passes_locked_screen": overall["restricted"] <= benchmark["target_max_bins"] and
            all(100 * r["restricted"] <= 105 * r["best_fit"] for r in by_family.values())}


if __name__ == "__main__":
    print(json.dumps(transfer(), sort_keys=True, indent=2))
