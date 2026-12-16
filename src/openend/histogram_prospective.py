"""Prospective local histogram experiment with a mandatory no-model preflight."""

import argparse
import json
from pathlib import Path

from .artifacts import digest, write_json
from .headroom_gate import gate
from .histogram_live import instances, refs, run

DOMAIN = "openend-histogram-headroom-v2"
IMPROVEMENT_BPS = 100


def preflight():
    suite = tuple(instances("fresh_dev", 16, domain=DOMAIN))
    references = refs(suite)
    strongest = min(references, key=lambda key: references[key]["bins"])
    return {
        **gate(references[strongest]["bins"], sum(i.lower_bound for i in suite),
               IMPROVEMENT_BPS),
        "protocol": DOMAIN,
        "suite_sha256": digest([i.items for i in suite]),
        "cases": len(suite),
        "reference": strongest,
        "references": references,
        "lower_bound_method": "sum per-case max(volume ceiling, large-item count)",
        "scope": "public prospective evaluation; not an untouched holdout",
    }


def execute(out, *, live=False):
    out.mkdir(parents=True, exist_ok=False)
    decision = preflight()
    write_json(out / "preflight.json", decision)
    if decision["status"] == "IMPOSSIBLE" or not live:
        result = {"preflight": decision, "model_calls": 0,
                  "execution": "blocked" if decision["status"] == "IMPOSSIBLE" else "audit_only"}
    else:
        study = run(out / "pilot", domain=DOMAIN)
        if study["fresh_dev_sha256"] != decision["suite_sha256"]:
            raise ValueError("scored evaluation differs from preflight")
        if (study["best_reference"] != decision["reference"]
                or study["references"] != decision["references"]):
            raise ValueError("best scored reference differs from preflight")
        result = {"preflight": decision, "model_calls": study["recorded_model_calls"],
                  "execution": "completed", "study": study}
    write_json(out / "result.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--live", action="store_true", help="run only if not ruled out")
    args = parser.parse_args()
    print(json.dumps(execute(args.output, live=args.live), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
