import json
from pathlib import Path
from unittest.mock import patch

import pytest

from openend import bounded_headroom, residual_hinge
from openend.artifacts import file_hash

ROOT = Path(__file__).resolve().parents[2]


def test_exact_registry_and_behavior_evidence():
    entries = residual_hinge.registry()
    assert entries == residual_hinge.registry()
    assert len(entries) == len({row["id"] for row in entries}) == 27
    assert [sum(row[key] == value for row in entries[3:]) for key, value in
            (("threshold", 0.05), ("penalty", 1.5), ("exact_bonus", 0))] == [6, 8, 12]
    proof = residual_hinge.behavior_gate(entries)
    assert proof["any_disagreement"]
    assert proof["candidates_and_controls"][1]["differing_items"] == 0
    assert all(row["items"] == 480 for row in proof["candidates_and_controls"])


def test_no_outcomes_opened_when_behavior_gate_fails(tmp_path):
    out = tmp_path / "gated"
    with patch.object(bounded_headroom, "suite", side_effect=AssertionError("suite opened")):
        with pytest.raises(ValueError, match="no outcome suite"):
            residual_hinge.run(out, ROOT, gate=lambda _: {"any_disagreement": False})
    assert (out / "behavior.json").is_file()
    assert not (out / "training.json").exists()


def test_custody_and_exact_replay(tmp_path):
    out = tmp_path / "run"
    normal = bounded_headroom.suite
    roles = []

    def suite(master, block, role, count):
        assert master == residual_hinge.OUTCOME_MASTER
        manifest = json.loads((out / "manifest.json").read_text())
        assert manifest["frozen_inputs"]["behavior.json"] == file_hash(out / "behavior.json")
        if role == "development_eval":
            assert manifest["frozen_inputs"]["frozen.json"] == file_hash(out / "frozen.json")
        roles.append(role)
        return normal(master, block, role, 1)

    with patch.object(bounded_headroom, "suite", side_effect=suite):
        assert residual_hinge.run(out, ROOT)["candidate_count"] == 24
    assert roles == ["train", "train", "development_eval", "development_eval"]
    with patch.object(bounded_headroom, "suite", side_effect=lambda m, b, r, n: normal(m, b, r, 1)):
        assert residual_hinge.replay(out, tmp_path / "replay", ROOT)["replay"] == "matched"
