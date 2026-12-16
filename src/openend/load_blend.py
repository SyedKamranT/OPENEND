"""Matched-budget deterministic blend of Best Fit and Sum of Squares."""

import argparse
import json
from collections import Counter
from pathlib import Path

from .artifacts import digest, write_json
from .benchmark import Instance, check_certificate, reference_pack
from .ss_length_sweep import WORKLOADS, rng_for
from .sum_squares_baseline import sum_squares

WEIGHTS = (0, 1, 2, 4, 8, 16)
LENGTHS = (300, 1000)
MODES = ("existing_only", "optional_open")
DOMAIN = "openend-load-blend-v1"


def blend(instance, weight, *, optional_open):
    if weight not in WEIGHTS:
        raise ValueError("unregistered weight")
    cap = instance.capacity
    levels, assignments = {}, []
    opened = early = partial = 0
    for item in instance.items:
        eligible = [h for h in levels if h + item <= cap]
        candidates = eligible + [0] if optional_open or not eligible else eligible

        def rank(h):
            old = len(levels.get(h, ()))
            after = h + item
            new = len(levels.get(after, ()))
            delta = (1 - 2 * old if h else 0) + (1 + 2 * new if after < cap else 0)
            return (16 - weight) * (cap - h) * 2 * (partial + 1) + weight * cap * delta, -h

        h = min(candidates, key=rank)
        if h:
            ids = levels[h]
            index = (min if weight == 0 else max)(ids)
            ids.remove(index)
            if not ids:
                del levels[h]
            partial -= 1
        else:
            index = opened
            opened += 1
            early += bool(eligible)
        if h + item < cap:
            levels.setdefault(h + item, set()).add(index)
            partial += 1
        assignments.append(index)
    return check_certificate(instance, assignments), assignments, early


def instances(partition, seeds):
    if partition not in ("train", "evaluation"):
        raise ValueError("unknown partition")
    for max_item, capacity in WORKLOADS:
        family = f"u-{max_item}-{capacity}"
        for seed in range(seeds):
            rng = rng_for(DOMAIN, partition, family, seed)
            items = tuple(rng.randint(1, max_item) for _ in range(max(LENGTHS)))
            for length in LENGTHS:
                yield Instance(f"{partition}/{family}/{seed}/{length}", family, capacity,
                               items[:length])


def compare(data, modes):
    rows = []
    for inst in data:
        base, _ = reference_pack("best_fit", inst)
        for mode, weights in modes.items():
            for weight in weights:
                optional = mode == "optional_open"
                bins, trace, early = blend(inst, weight, optional_open=optional)
                if weight == 0 and (bins, trace) != reference_pack("best_fit", inst):
                    raise ValueError("weight-zero result must match Best Fit")
                if weight == 16 and (bins, trace, early) != sum_squares(
                    inst, allow_early_open=optional
                ):
                    raise ValueError("weight-16 result must match Sum of Squares")
                rows.append({
                    "instance": inst.instance_id, "family": inst.family, "length": len(inst.items),
                    "mode": mode, "weight": weight, "bins": bins, "best_fit": base, "early": early,
                })
    return rows


def select(train):
    result = {}
    for mode in MODES:
        totals = Counter()
        for row in train:
            if row["mode"] == mode:
                totals[row["weight"]] += row["bins"]
        if set(totals) != set(WEIGHTS):
            raise ValueError("incomplete train registry")
        result[mode] = min(totals, key=lambda weight: (totals[weight], weight))
    return result


def summary(rows):
    groups = {}
    for row in rows:
        key = row["mode"], row["weight"], row["family"], row["length"]
        out = groups.setdefault(key, Counter())
        delta = row["best_fit"] - row["bins"]
        out.update({"streams": 1, "best_fit_bins": row["best_fit"], "bins": row["bins"],
                    "saved": delta, "wins": int(delta > 0), "ties": int(delta == 0),
                    "losses": int(delta < 0), "early": row["early"]})
    return [{"mode": mode, "weight": weight, "family": family, "length": length, **row}
            for (mode, weight, family, length), row in sorted(groups.items())]


def run(out, *, n_train=16, n_eval=32):
    out.mkdir(parents=True, exist_ok=False)
    train_inputs = tuple(instances("train", n_train))
    train = compare(train_inputs, {mode: WEIGHTS for mode in MODES})
    write_json(out / "train.json", train)
    picked = select(train)
    frozen = {"picked": picked, "training_sha256": digest(train),
              "input_sha256": digest([inst.items for inst in train_inputs]),
              "weights": WEIGHTS, "model_calls": 0}
    write_json(out / "frozen.json", frozen)

    eval_inputs = tuple(instances("evaluation", n_eval))
    evaluation = compare(eval_inputs, {mode: sorted({0, picked[mode], 16}) for mode in MODES})
    groups = summary(evaluation)
    thresholds = {}
    for mode in MODES:
        family = {}
        for row in groups:
            if row["mode"] == mode and row["weight"] == picked[mode]:
                stat = family.setdefault(row["family"], Counter())
                stat.update({"best_fit": row["best_fit_bins"], "bins": row["bins"]})
        bins = sum(x["bins"] for x in family.values())
        bf = sum(x["best_fit"] for x in family.values())
        thresholds[mode] = {
            "bins": bins, "best_fit": bf, "saved": bf - bins, "family": family,
            "pass": 100 * bins <= 99 * bf
            and all(100 * s["bins"] <= 105 * s["best_fit"] for s in family.values()),
        }
    report = {"scope": "public_fresh_deterministic_comparison", "frozen": frozen,
              "evaluation_input_sha256": digest([inst.items for inst in eval_inputs]),
              "selected": thresholds, "evaluation": groups, "model_calls": 0}
    write_json(out / "evaluation.json", evaluation)
    write_json(out / "result.json", report)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    print(json.dumps(run(parser.parse_args().out), indent=2, sort_keys=True))
