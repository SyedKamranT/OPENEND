"""Tests for the public constructive headroom audit."""

import pytest

from openend.benchmark import Instance
from openend.constructive_headroom import (
    FAMILIES,
    REFERENCES,
    checked_online,
    controls,
    planted,
    run,
    summary,
)


def test_certificates_and_independent_roster():
    seen = set()
    for block in range(8):
        for family in FAMILIES:
            for rep in range(6):
                x, proof = planted(block, family, rep)
                assert len(x.items) == (120 if family == "pairs" else 180)
                assert x.lower_bound == 60
                loads = [0] * 60
                for item, label in zip(x.items, proof, strict=True):
                    loads[label] += item
                assert loads == [100] * 60
                seen.add(tuple(sorted(x.items)))
    assert len(seen) == 96


def test_early_opening_rejected_even_when_capacity_valid():
    x = Instance("toy", "toy", 10, (4, 3))
    assert checked_online(x, [0, 0]) == 1
    with pytest.raises(ValueError, match="early opening"):
        checked_online(x, [0, 1])


def test_controls_are_separate_and_detect_online_improvement():
    cases = controls()
    assert len(cases) == 4
    assert sum(row["witness"] for row in cases) == 8
    for name in REFERENCES:
        assert sum(row["references"][name] for row in cases) == 10


def test_integer_target_and_reference_fixed_across_strata():
    bins = dict.fromkeys(REFERENCES, 60)
    bins["first_fit"] = 61
    stats = summary([{"bins": bins}], "first_fit")
    assert stats["target_max_bins"] == 60
    assert stats["target_status"] == "NOT RULED OUT"
    assert summary([{"bins": bins}], "best_fit")["target_status"] == "IMPOSSIBLE"


def test_locked_totals():
    report = run()
    assert report["suite_and_witness_sha256"] == (
        "66f49a7150cbc902d30fafc86b85a40d228ee808be86797d3e21a55c81fc3ca9"
    )
    assert report["model_calls"] == 0
    assert report["reference"] == "best_fit"
    assert report["roomier"]
    assert report["overall"]["target_max_bins"] == 6173
    assert report["overall"]["offline_optimum"] == 5760
    assert report["overall"]["offline_headroom"] == 476
    for key in REFERENCES:
        total = report["overall"]["bins"][key]
        assert sum(b["bins"][key] for b in report["blocks"]) == total
        assert sum(f["bins"][key] for f in report["families"].values()) == total
