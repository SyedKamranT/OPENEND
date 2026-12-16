"""Frozen 16-attempt non-LLM comparator for the prospective histogram study."""

import argparse
import json

from .artifacts import digest
from .histogram_live import instances, pack, refs, score
from .histogram_prospective import DOMAIN, preflight
from .ss_length_sweep import rng_for

ATTEMPTS = 16
SEED = 2026121601
ARMS = {"full": True, "masked": False}


def proposals():
    rng = rng_for(DOMAIN, "uniform-control", SEED)
    return [
        tuple(rng.randint(-16, 16) for _ in range(3))
        for _ in range(ATTEMPTS)
    ]


def evaluate():
    audit = preflight()
    result = {"preflight": audit, "seed": SEED, "model_calls": 0}
    if audit["status"] == "IMPOSSIBLE":
        return {**result, "execution": "blocked", "attempts": 0}

    train = tuple(instances("train", 8, domain=DOMAIN))
    references = refs(train)
    baseline = min(references, key=lambda name: references[name]["bins"])
    attempts = proposals()
    selected = {arm: {"fallback": baseline, **references[baseline]} for arm in ARMS}
    cache = {}
    for idx, triple in enumerate(attempts):
        for arm, active in ARMS.items():
            key = (triple if active else (*triple[:2], 0), arm)
            if key not in cache:
                cache[key] = score([pack(inst, triple, active)[0] for inst in train], train)
            measured = cache[key]
            if measured["bins"] < selected[arm]["bins"]:
                selected[arm] = {"attempt": idx, "triple": triple, **measured}

    # Freeze train selections before candidate access to evaluation instances.
    frozen = digest(selected)
    suite = tuple(instances("fresh_dev", 16, domain=DOMAIN))
    if digest([x.items for x in suite]) != audit["suite_sha256"]:
        raise ValueError("evaluation suite differs from the preflight")
    outcomes = {}
    reference = audit["references"][audit["reference"]]
    for arm, active in ARMS.items():
        candidate = selected[arm]
        outcome = (audit["references"][baseline] if "fallback" in candidate
                   else score([pack(inst, candidate["triple"], active)[0]
                               for inst in suite], suite))
        outcomes[arm] = {**outcome, "screen": outcome["bins"] <= audit["target_max_bins"]
                         and all(100 * n <= 105 * reference["family"][f]
                                 for f, n in outcome["family"].items())}
    return {
        **result, "execution": "completed", "attempts": len(attempts), "proposals": attempts,
        "unique_proposals": len(set(attempts)), "unique_training_evaluations": len(cache),
        "train_suite_sha256": digest([x.items for x in train]),
        "fallback_reference": baseline, "frozen_sha256": frozen,
        "selected": selected, "outcomes": outcomes,
    }


def main():
    argparse.ArgumentParser(description=__doc__).parse_args()
    print(json.dumps(evaluate(), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
