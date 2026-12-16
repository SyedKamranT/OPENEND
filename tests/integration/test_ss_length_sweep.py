"""Checks for public length-sweep pairing and reporting."""

from openend import ss_length_sweep as sweep


def test_seed_domain_and_prefixes():
    items = sweep.stream(8, 11, 0)
    assert len(items) == max(sweep.LENGTHS)
    assert items == sweep.stream(8, 11, 0)
    assert items != sweep.stream(8, 11, 1)
    assert items != sweep.stream(8, 12, 0)
    assert min(items) == 1 and max(items) == 8


def test_bootstrap_sign_and_degenerate_intervals():
    assert sweep.compare([2] * 5, sweep.rng_for("fixture")) == {
        "mean_saved": 2, "ci95": [2, 2], "wins": 5, "ties": 0, "losses": 0,
    }
    mixed = sweep.compare([-1, 0, 1], sweep.rng_for("fixture"))
    assert mixed["wins"] == mixed["ties"] == mixed["losses"] == 1


def test_reduced_sweep_uses_every_paired_seed_and_reports_valid_counts(monkeypatch):
    monkeypatch.setattr(sweep, "LENGTHS", (10, 20))
    monkeypatch.setattr(sweep, "SEEDS", 4)
    monkeypatch.setattr(sweep, "RESAMPLES", 16)
    result = sweep.run()
    assert result == sweep.run()
    assert len(result["cells"]) == 6 and len(result["rows"]) == 24
    assert result["model_calls"] == 0
    for row in result["rows"]:
        max_item, capacity = row["workload"]
        assert row["volume"] == sum(sweep.stream(max_item, capacity, row["seed"])[:row["length"]])
        assert min(row[k] for k in ("best_fit", "sum_squares", "restricted")) >= row["lower_bound"]
    for cell in result["cells"]:
        assert cell["seeds"] == 4
        for metrics in cell["vs_best_fit"].values():
            assert sum(metrics[k] for k in ("wins", "ties", "losses")) == 4
