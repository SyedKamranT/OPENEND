"""Cross-check diagnostic summaries and the Sum of Squares reference."""

from collections import Counter
from random import Random

import pytest

from openend.benchmark import Instance, check_certificate
from openend.hinge_diagnostic import first_difference, run as diagnose
from openend.sum_squares_baseline import placement, run as evaluate, sum_squares


def test_first_difference_uses_identical_prefix():
    instance = Instance("fixture", "paired", 100, (60, 70, 30))
    comparison = first_difference(instance, [0, 1, 1], [0, 1, 0])
    assert comparison == {"step": 2, "item": 30, "best_fit_gap": 0,
                          "candidate_gap": 10, "kind": "forgone_exact_fit"}


def test_identical_trace_is_not_a_change():
    instance = Instance("fixture", "uniform", 100, (50, 50))
    assert first_difference(instance, [0, 0], [0, 0]) is None


@pytest.mark.parametrize("allow_early", [False, True])
def test_incremental_update_matches_full_objective(allow_early):
    rng = Random(82)
    for _ in range(200):
        cap = rng.randint(1, 100)
        loads = [rng.randint(1, cap) for _ in range(rng.randint(0, 40))]
        item = rng.randint(1, cap)
        legal = [i for i, aload in enumerate(loads) if aload + item <= cap]
        if allow_early or not legal:
            legal.append(len(loads))

        def key(i):
            before = loads[i] if i < len(loads) else 0
            after = loads.copy() + ([0] if i == len(loads) else [])
            after[i] += item
            objective = sum(n * n for n in Counter(h for h in after if 0 < h < cap).values())
            return objective, -before, -i

        real = placement(loads, Counter(h for h in loads if h < cap), item, cap,
                         allow_early_open=allow_early)
        assert real == min(legal, key=key)


def test_new_bin_option_and_capacity_certificate():
    assert placement([10, 90], Counter({10: 1, 90: 1}), 80, 100,
                     allow_early_open=True) == 2
    assert placement([10, 90], Counter({10: 1, 90: 1}), 80, 100,
                     allow_early_open=False) == 0
    fixture = Instance("cert", "paired", 100, (100, 60, 40, 1, 99))
    bins, assignments, _ = sum_squares(fixture)
    assert check_certificate(fixture, assignments) == bins == 3


def test_diagnostic_reproduces_known_training_aggregate():
    result = diagnose()
    assert len(result["rows"]) == 2304
    assert sum(row["better"] for row in result["family"]) == 8
    assert all(row["net_extra_bins"] > 0 for row in result["block_candidate"])
    assert result["model_calls"] == 0


def test_sum_squares_comparison_is_deterministic():
    baseline = evaluate()
    assert baseline == evaluate()
    assert baseline["model_calls"] == 0
    assert all(sum(row["instances"] for row in b["families"].values()) == 96
               for b in baseline["blocks"])
