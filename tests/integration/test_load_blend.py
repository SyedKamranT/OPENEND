"""Reference, brute-force, and protocol checks for the load-aware selector."""

from collections import Counter
from random import Random

import pytest

from openend import load_blend as experiment
from openend.benchmark import Instance, reference_pack
from openend.sum_squares_baseline import sum_squares


def brute(instance, weight, optional):
    cap = instance.capacity
    loads, trace = [], []
    for item in instance.items:
        existing = [i for i, load in enumerate(loads) if load + item <= cap]
        legal = existing + [len(loads)] if optional or not existing else existing

        def objective(after):
            return sum(c * c for c in Counter(h for h in after if 0 < h < cap).values())

        def key(i):
            old = loads[i] if i < len(loads) else 0
            after = loads.copy() + ([0] if i == len(loads) else [])
            after[i] += item
            m = sum(0 < h < cap for h in loads)
            return ((16 - weight) * (cap - old) * 2 * (m + 1)
                    + weight * cap * (objective(after) - objective(loads)),
                    -old, i if not weight else -i)

        chosen = min(legal, key=key)
        if chosen == len(loads):
            loads.append(0)
        loads[chosen] += item
        trace.append(chosen)
    return len(loads), trace


@pytest.mark.parametrize("optional", [False, True])
@pytest.mark.parametrize("weight", experiment.WEIGHTS)
def test_load_buckets_match_brute_public_objective(optional, weight):
    rng = Random(81)
    for seed in range(15):
        capacity = rng.randrange(2, 13)
        instance = Instance(str(seed), "test", capacity,
                            tuple(rng.randint(1, capacity) for _ in range(45)))
        bins, trace, early = experiment.blend(instance, weight, optional_open=optional)
        assert (bins, trace) == brute(instance, weight, optional)
        if weight == 0:
            assert (bins, trace) == reference_pack("best_fit", instance)
            assert early == 0
        if weight == 16:
            assert (bins, trace, early) == sum_squares(instance, allow_early_open=optional)


def test_eval_is_not_generated_until_selection_is_saved(monkeypatch, tmp_path):
    out = tmp_path / "first"
    original = experiment.instances
    seen = []

    def audit(partition, seeds):
        seen.append(partition)
        if partition == "evaluation":
            assert (out / "frozen.json").exists()
        return original(partition, seeds)

    monkeypatch.setattr(experiment, "LENGTHS", (40, 80))
    monkeypatch.setattr(experiment, "instances", audit)
    result = experiment.run(out, n_train=2, n_eval=2)
    assert seen == ["train", "evaluation"]
    assert result["frozen"]["input_sha256"] != result["evaluation_input_sha256"]
    assert result["model_calls"] == 0
    assert all(row["streams"] == 2 for row in result["evaluation"])
