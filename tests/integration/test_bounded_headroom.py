import json
from pathlib import Path
from unittest.mock import patch

import pytest

from openend import bounded_headroom as headroom
from openend.artifacts import file_hash

ROOT = Path(__file__).resolve().parents[2]


def test_registry_is_exact_and_deterministic():
    one, two = headroom.registry(), headroom.registry()
    assert one == two
    assert len(one) == len({r["id"] for r in one}) == 51
    assert [r["name"] for r in one[:3]] == ["first_fit", "best_fit", "worst_fit"]
    assert len([r for r in one if r["role"] == "candidate"]) == 48


def test_strict_selection_and_registry_order():
    reference = {"role": "reference", "name": "best_fit", "bins": 20}
    a, b = {"role": "candidate", "bins": 19, "id": "a"}, {"role": "candidate", "bins": 19, "id": "b"}
    assert headroom.select([reference, a, b]) == a
    assert headroom.select([reference, {**a, "bins": 20}]) == reference


def test_custody_before_development_and_exact_replay(tmp_path):
    out = tmp_path / "run"
    calls = []
    normal_suite = headroom.suite

    def suite(master, block, role, _size):
        evidence = json.loads((out / "manifest.json").read_text())
        assert evidence["frozen_inputs"]["registry.json"] == file_hash(out / "registry.json")
        assert evidence["frozen_inputs"]["source.zip"] == file_hash(out / "source.zip")
        if role == "development_eval":
            assert evidence["status"] == "selected"
            assert evidence["frozen_inputs"]["frozen.json"] == file_hash(out / "frozen.json")
            assert evidence["frozen_inputs"]["training.json"] == file_hash(out / "training.json")
            assert len(json.loads((out / "frozen.json").read_text())) == 2
        calls.append(role)
        return normal_suite(master, block, role, 1)

    with patch.object(headroom, "suite", side_effect=suite):
        assert headroom.run(out, ROOT)["candidate_count"] == 48
    with patch.object(headroom, "suite", side_effect=lambda seed, b, role, n:
                      normal_suite(seed, b, role, 1)):
        assert headroom.replay(out, tmp_path / "replayed", ROOT)["replay"] == "matched"
    assert calls == ["train", "train", "development_eval", "development_eval"]
    (out / "frozen.json").write_text("[]")
    with pytest.raises(ValueError, match="not complete and intact"):
        headroom.replay(out, tmp_path / "tampered", ROOT)
