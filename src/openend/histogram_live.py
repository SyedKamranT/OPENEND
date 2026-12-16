"""One-feature matched local-model pilot. Generated output is bounded JSON data."""

import argparse
import hashlib
import json
import os
import urllib.request
from collections import Counter
from pathlib import Path

from .artifacts import digest, write_json
from .benchmark import Instance, check_certificate, reference_pack
from .load_blend import blend
from .ss_length_sweep import WORKLOADS, rng_for
from .sum_squares_baseline import sum_squares

MODEL = "qwen2.5-coder:1.5b"
DOMAIN = "openend-histogram-live-v1"
FIELDS = ("curve", "exact", "hist")
PROMPT = """Design an integer online bin packing bin priority rule. An item must go
in an existing feasible bin when one exists. Higher priority wins, ties go to
the oldest bin. Let g be the remaining capacity after placement / capacity.
Priority is -g + (curve/8)*g*g + (exact/8)*is_exact
- (hist/8)*normalized_histogram_delta. The last feature is the signed change in
the sum of squared counts of nonempty nonfull bins by load, divided by
2*(partially_open_bins+1). A negative delta reduces concentration. Training uses
independent uniform item sizes 1..8, 1..9, 1..10 and capacities 11, 12, 11
respectively. Propose a potentially useful triple, not prose. Each weight is an
integer between -16 and 16. JSON fields: curve, exact, hist."""
SCHEMA = {"type": "object", "properties": {
    k: {"type": "integer", "minimum": -16, "maximum": 16} for k in FIELDS},
    "required": list(FIELDS), "additionalProperties": False}


def fetch(path, body=None):
    root = os.environ.get("OPENEND_OLLAMA", "http://127.0.0.1:11434")
    payload = None if body is None else json.dumps(body).encode()
    req = urllib.request.Request(root + path, payload, {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=90) as response:
        return json.load(response)


def decode(raw):
    def unique(pairs):
        obj = dict(pairs)
        if len(obj) != len(pairs):
            raise ValueError("duplicate fields")
        return obj

    if not isinstance(raw, str) or len(raw) > 8192:
        return None
    try:
        val = json.loads(raw, object_pairs_hook=unique)
        if (isinstance(val, dict) and set(val) == set(FIELDS)
                and all(type(val[k]) is int and -16 <= val[k] <= 16 for k in FIELDS)):
            return tuple(val[k] for k in FIELDS)
    except (ValueError, RecursionError):
        pass
    return None


def pack(instance, weights, active=True):
    cap = instance.capacity
    curve, exact, hist = weights
    hist *= active
    levels, path = {}, []
    opened = partial = 0
    for item in instance.items:
        feasible = [h for h in levels if h + item <= cap]
        if not feasible:
            h, index = 0, opened
            opened += 1
        else:
            scale = 2 * (partial + 1)

            def rank(h):
                after = h + item
                gap = cap - after
                delta = (1 - 2 * len(levels[h])
                         + (1 + 2 * len(levels.get(after, ())) if gap else 0))
                score = (-8 * gap * cap * scale + curve * gap * gap * scale
                         + (exact * cap * cap * scale if not gap else 0)
                         - hist * delta * cap * cap)
                return score, -min(levels[h])

            h = max(feasible, key=rank)
            index = min(levels[h])
            levels[h].remove(index)
            if not levels[h]:
                del levels[h]
            partial -= 1
        if h + item < cap:
            levels.setdefault(h + item, set()).add(index)
            partial += 1
        path.append(index)
    return check_certificate(instance, path), path


def instances(role, n, *, domain=DOMAIN):
    for maxi, cap in WORKLOADS:
        family = f"u-{maxi}-{cap}"
        for seed in range(n):
            rng = rng_for(domain, role, family, seed)
            data = tuple(rng.randint(1, maxi) for _ in range(1000))
            for length in (300, 1000):
                yield Instance(f"{role}/{family}/{seed}/{length}", family, cap, data[:length])


def score(records, suite):
    by_family = Counter()
    for n, item in zip(records, suite, strict=True):
        by_family[item.family] += n
    return {"bins": sum(records), "family": by_family}


def refs(suite):
    return {
        key: score([f(i) for i in suite], suite)
        for key, f in {
            "best_fit": lambda x: reference_pack("best_fit", x)[0],
            "fixed_blend": lambda x: blend(x, 4, optional_open=False)[0],
            "restricted_ss": lambda x: sum_squares(x, allow_early_open=False)[0],
        }.items()
    }


def run(out, prior=None, *, domain=DOMAIN):
    out.mkdir(exist_ok=False)
    probe = tuple(instances("behavior_probe", 1, domain=domain))[0]
    if pack(probe, (0, 0, 16))[1] == pack(probe, (0, 0, 16), False)[1]:
        raise ValueError("feature-positive control did not change placement")
    if pack(probe, (0, 0, 0)) != reference_pack("best_fit", probe):
        raise ValueError("feature-disabled control does not match Best Fit")
    if prior is not None:
        saved = json.loads((prior / "responses.json").read_text())
        model = saved["model"]
        if model.get("name") != MODEL:
            raise ValueError("wrong recorded model")
    else:
        model = next(m for m in fetch("/api/tags")["models"] if m["name"] == MODEL)
    if model.get("digest") != "d7372fd828518a4d38b1eb196c673c31a85f2ed302b3d1e406c4c2d1b64a0668":
        raise ValueError("unexpected Qwen model digest")
    attempts = []
    with (out / "responses.jsonl").open("w") as journal:
        for seed in range(16):
            req = {"model": MODEL, "prompt": PROMPT, "format": SCHEMA, "stream": False,
                   "options": {"seed": seed, "temperature": 0.7, "num_predict": 110}}
            if prior is None:
                resp = fetch("/api/generate", req)
            else:
                recorded = saved["attempts"][seed]
                if recorded["request"] != req:
                    raise ValueError("request replay mismatch")
                resp = recorded["response"]
            row = {"request": req, "response": resp}
            attempts.append(row)
            journal.write(json.dumps(row) + "\n")
            journal.flush()
    write_json(out / "responses.json", {"model": model, "attempts": attempts})
    train = tuple(instances("train", 8, domain=domain))
    train_refs = refs(train)
    base = min(train_refs, key=lambda key: train_refs[key]["bins"])
    picks = {arm: {"fallback": base, **train_refs[base]} for arm in ("full", "masked")}
    rows = []
    cache = {}
    for idx, entry in enumerate(attempts):
        weights = decode(entry["response"].get("response"))
        if weights is None:
            rows.append({"attempt": idx, "valid": False})
            continue
        if weights not in cache:
            pair = {arm: [pack(item, weights, arm == "full") for item in train] for arm in picks}
            counts = {arm: score([n for n, _ in pair[arm]], train) for arm in pair}
            diff = sum(sum(a != b for a, b in zip(full[1], masked[1], strict=True))
                       for full, masked in zip(pair["full"], pair["masked"], strict=True))
            cache[weights] = (counts, diff)
        counts, diff = cache[weights]
        rows.append({"attempt": idx, "valid": True, "weights": weights, "counts": counts,
                     "different_assignments": diff})
        for arm, result in counts.items():
            if result["bins"] < picks[arm]["bins"]:
                picks[arm] = {"attempt": idx, "weights": weights, **result}
    write_json(out / "training.json", rows)
    frozen = {"picks": picks, "train_reference": base, "train_references": train_refs,
              "train_sha256": digest([i.items for i in train]), "responses_sha256": digest(attempts)}
    write_json(out / "frozen.json", frozen)
    evaluate = tuple(instances("fresh_dev", 16, domain=domain))
    controls = refs(evaluate)
    best = min(controls, key=lambda key: controls[key]["bins"])
    scores = {}
    for arm, picked in picks.items():
        if "fallback" in picked:
            result = controls[base]
        else:
            result = score([pack(i, picked["weights"], arm == "full")[0] for i in evaluate], evaluate)
        scores[arm] = {**result, "screen": 100 * result["bins"] <= 99 * controls[best]["bins"]
                       and all(100 * val <= 105 * controls[best]["family"][f]
                               for f, val in result["family"].items())}
    result = {"valid": sum(r["valid"] for r in rows), "unique": len(cache),
              "changed": sum(r.get("different_assignments", 0) > 0 for r in rows),
              "references": controls, "best_reference": best, "picked": scores,
              "fresh_dev_sha256": digest([i.items for i in evaluate]),
              "recorded_model_calls": len(attempts), "model_digest": model.get("digest")}
    write_json(out / "result.json", result)
    if prior is not None:
        for f in ("responses.json", "training.json", "frozen.json", "result.json"):
            if hashlib.sha256((out / f).read_bytes()).digest() != hashlib.sha256(
                (prior / f).read_bytes()
            ).digest():
                raise ValueError(f"replay differed: {f}")
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("output", type=Path)
    p.add_argument("--replay", type=Path)
    args = p.parse_args()
    print(json.dumps(run(args.output, args.replay), indent=2, sort_keys=True))
