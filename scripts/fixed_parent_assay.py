"""Training-only bounded local Qwen proposal assay; never executes model-written code."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

from openend.artifacts import canonical, digest
from openend.benchmark import evaluate
from openend.development_blocks import suite
from openend.grammar import policy_schema
from openend.local import LocalBackend
from openend.policy import REFERENCES
from openend.utility_runner import SYSTEM, parse

MODEL = "qwen2.5-coder:1.5b"
DIGEST = "d7372fd828518a4d38b1eb196c673c31a85f2ed302b3d1e406c4c2d1b64a0668"
DATA_SEED = 2026121603
SEEDS = (42101, 42102, 42103, 42104)


def plan():
    for index in range(2):
        train = suite(DATA_SEED, index, "train", 12)
        refs = {name: evaluate(policy, train)["total_bins"] for name, policy in REFERENCES.items()}
        for seed in SEEDS:
            for name, policy in REFERENCES.items():
                prompt = canonical({
                    "parent": policy.to_object(),
                    "training_total_bins": refs[name],
                    "objective": "minimize_total_training_bins",
                })
                yield {"block": index, "parent": name, "seed": seed, "prompt": prompt,
                       "parent_bins": refs[name], "reference_bins": min(refs.values())}, train


def score(response, status, train):
    if status != "ok":
        return None
    try:
        policy = parse(response)
    except (ValueError, TypeError, RecursionError):
        return None
    return {"policy": policy.to_object(), "bins": evaluate(policy, train)["total_bins"]}


def replay(path):
    lines = [json.loads(s) for s in path.read_text().splitlines()]
    if not lines or lines[0]["kind"] != "protocol" or lines[0]["identity"]["model_digest"] != DIGEST:
        raise ValueError("mismatching protocol header")
    if lines[0]["system_sha256"] != digest(SYSTEM) or lines[0]["schema_sha256"] != digest(policy_schema()):
        raise ValueError("prompt or schema mismatch")
    pairs = list(plan())
    if len(lines) != 1 + 2 * len(pairs):
        raise ValueError("incomplete attempt log")
    c = {name: Counter() for name in REFERENCES}
    for i, (expected, train) in enumerate(pairs):
        start, result = lines[1+i*2:3+i*2]
        if start != {"kind": "started", **expected} or result["kind"] != "processed":
            raise ValueError("request mismatch")
        computed = score(result["response"], result["status"], train)
        if computed != result["score"]:
            raise ValueError("score mismatch")
        out = c[expected["parent"]]
        out["attempts"] += 1
        out["sent"] += int(result["metadata"].get("request_sent") is True)
        if computed is None:
            out["invalid_or_incomplete"] += 1
        else:
            out["strict_parent_improvements"] += int(computed["bins"] < expected["parent_bins"])
            out["strict_best_reference_improvements"] += int(computed["bins"] < expected["reference_bins"])
    return {"replayed_attempts": len(pairs), "replay_model_calls": 0, "by_parent": c}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("run", "replay"))
    p.add_argument("journal", type=Path)
    a = p.parse_args()
    if a.action == "run":
        backend = LocalBackend(MODEL, 512, structured=True)
        identity = backend.identity()
        if identity["model_digest"] != DIGEST:
            p.error("unexpected model digest")
        with a.journal.open("x", encoding="utf-8") as out:
            def write(value):
                print(canonical(value), file=out, flush=True)
            write({"kind": "protocol", "identity": identity, "system_sha256": digest(SYSTEM),
                   "schema_sha256": digest(policy_schema())})
            for request, train in plan():
                write({"kind": "started", **request})
                r = backend.generate(SYSTEM, request["prompt"], policy_schema(), request["seed"])
                write({"kind": "processed", "response": r.text, "status": r.status,
                       "usage": r.usage, "metadata": r.metadata,
                       "score": score(r.text, r.status, train)})
                if r.status in {"api_error", "model_changed", "missing_usage"}:
                    sys.exit("Incomplete: saved request/response before terminal failure; no retry")
    print(json.dumps(replay(a.journal), indent=2))


if __name__ == "__main__":
    main()
