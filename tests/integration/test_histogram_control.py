from unittest.mock import patch

from openend import histogram_control as control


def test_fixed_seed_uses_sixteen_valid_attempts():
    gold = control.proposals()
    assert gold == control.proposals()
    assert len(gold) == 16
    assert all(len(v) == 3 and all(-16 <= n <= 16 for n in v) for v in gold)


def test_impossible_blocks_before_generating_or_scoring_candidates():
    with (patch.object(control, "preflight", return_value={"status": "IMPOSSIBLE"}),
          patch.object(control, "proposals", side_effect=AssertionError),
          patch.object(control, "pack", side_effect=AssertionError)):
        r = control.evaluate()
    assert r["execution"] == "blocked" and r["attempts"] == r["model_calls"] == 0
