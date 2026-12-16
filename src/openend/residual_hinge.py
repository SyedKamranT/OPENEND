"""Bounded deterministic residual-reservation hinge diagnostic."""

import argparse
import json
from pathlib import Path

from . import bounded_headroom
from .artifacts import canonical
from .benchmark import pack
from .development_blocks import record, suite
from .policy import REFERENCES, Policy

PROBE_MASTER = 2026121607
OUTCOME_MASTER = 2026121608
THRESHOLDS = (0.05, 0.1, 0.2, 0.3)
PENALTIES = (1.5, 2, 4)
EXACT_BONUSES = (0, 1)
PROTOCOL = "docs/protocol-residual-hinge-v1.md"


def registry():
    entries = [{"role": "reference", "name": name, "policy": p.to_object(), "id": p.identity}
               for name, p in REFERENCES.items()]
    for t in THRESHOLDS:
        for penalty in PENALTIES:
            for bonus in EXACT_BONUSES:
                policy = Policy.from_object({"expression": [
                    "add", ["sub", ["neg", "gap"], ["mul", penalty,
                                                     ["max", 0, ["sub", t, "gap"]]]],
                    ["mul", bonus, "exact_fit"],
                ]})
                entries.append({"role": "candidate", "threshold": t, "penalty": penalty,
                                "exact_bonus": bonus, "policy": policy.to_object(),
                                "id": policy.identity})
    assert len(entries) == len({canonical(e["policy"]) for e in entries}) == 27
    return entries


def behavior_gate(entries):
    """Compare opened-order bin IDs per item; do not select or prune on these probes."""
    probes = suite(PROBE_MASTER, 0, "train", 2)
    original = [pack(REFERENCES["best_fit"], probe)[1] for probe in probes]
    n_items = sum(map(len, original))
    rows = []
    for e in entries:
        policy = Policy.from_object(e["policy"])
        replayed = [pack(policy, probe)[1] for probe in probes]
        differing_items = sum(
            a != b for x, y in zip(original, replayed, strict=True)
            for a, b in zip(x, y, strict=True)
        )
        rows.append({"id": e["id"], "role": e["role"], "differing_items": differing_items,
                     "items": n_items, "disagreement_rate": differing_items / n_items,
                     "differing_streams": sum(x != y for x, y in zip(original, replayed, strict=True))})
    return {"probe_suite": record(PROBE_MASTER, 0, "train", 2), "candidates_and_controls": rows,
            "any_disagreement": any(r["differing_items"] for r in rows if r["role"] == "candidate")}


def run(output, root, *, gate=behavior_gate):
    return bounded_headroom.run(output, root, entries=registry(), master=OUTCOME_MASTER,
                                protocol=PROTOCOL, behavior_gate=gate)


def replay(previous, output, root):
    return bounded_headroom.replay(previous, output, root, runner=run,
                                   expected_files=bounded_headroom.FILE_SET | {"behavior.json"})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("run", "replay"))
    p.add_argument("output", type=Path)
    p.add_argument("--source", type=Path)
    args = p.parse_args()
    if args.action == "run":
        result = run(args.output, Path.cwd())
    elif args.source is not None:
        result = replay(args.source, args.output, Path.cwd())
    else:
        p.error("replay requires --source")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
