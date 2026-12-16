from itertools import chain

from unittest import TestCase

from openend.benchmark import Instance, reference_pack
from openend.headroom_gate import audit_sweep, gate


def test_integer_edges_and_invalid_arguments():
    assert gate(101, 99)["target_max_bins"] == 99
    assert gate(101, 99)["status"] == "NOT RULED OUT"
    assert gate(101, 100)["status"] == "IMPOSSIBLE"
    assert gate(1, 1, 0)["status"] == "NOT RULED OUT"
    assert gate(1, 1)["max_potential_savings_bins"] == 0
    for args in ((0, 0), (1, 2), (True, 1), (1, 1, -1), (1, 1, 10001)):
        with TestCase().assertRaises(ValueError):
            gate(*args)


def test_proven_impossible_historical_strata():
    for reference, lower, target in ((39479, 39274, 39084), (40227, 40012, 39824)):
        result = gate(reference, lower)
        assert result["status"] == "IMPOSSIBLE"
        assert result["target_max_bins"] == target


def test_report_keeps_cells_and_does_not_choose_reference_per_seed():
    rows = [
        dict(workload=[8, 11], length=60, seed=0, lower_bound=8,
             best_fit=8, restricted=10, sum_squares=9),
        dict(workload=[8, 11], length=60, seed=1, lower_bound=8,
             best_fit=10, restricted=8, sum_squares=9),
        dict(workload=[9, 12], length=60, seed=0, lower_bound=9,
             best_fit=9, restricted=9, sum_squares=9),
    ]
    report = audit_sweep(rows)
    assert len(report["cells"]) == 2
    assert len(report["rows_sha256"]) == 64
    assert [r["status"] for r in report["cells"]] == ["NOT RULED OUT", "IMPOSSIBLE"]
    assert report["cells"][0]["baseline_bins"] == 18


def legal_states(prefix, items):
    states = [tuple(prefix)]
    for item in items:
        states = list(chain.from_iterable(
            [loads + (item,)] + [
                loads[:i] + (v + item,) + loads[i + 1:]
                for i, v in enumerate(loads) if v + item <= 10
            ] for loads in states
        ))
    return states


def min_bins(prefix, items):
    return min(map(len, legal_states(prefix, items)))


def test_shared_prefix_separates_offline_bound_from_online_achievability():
    prefix, a, b = (4, 7, 2), (4, 3), (1, 6)
    assert (min_bins((), prefix + a), min_bins((), prefix + b)) == (2, 2)
    outcomes = {s: (min_bins(s, a), min_bins(s, b)) for s in legal_states((), prefix)}
    assert outcomes == {(6, 7): (2, 3), (4, 9): (3, 2), (4, 7, 2): (3, 3)}
    assert min(map(sum, outcomes.values())) == 5
    assert min_bins((6, 7), a) == 2  # open new only if necessary: 4,2,4 and 7,3
    assert gate(5, 4, 2000)["status"] == "NOT RULED OUT"  # not achievable online

def test_constructed_positive_control():
    instance = Instance("known-gain", "synthetic", 10, (4, 7, 2, 4, 3))
    baseline = reference_pack("best_fit", instance)[0]
    winner = reference_pack("worst_fit", instance)[0]
    report = gate(baseline, 2)
    assert (baseline, winner) == (3, 2)
    assert report["status"] == "NOT RULED OUT"
    assert winner <= report["target_max_bins"]
