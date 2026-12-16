from unittest import TestCase
from unittest.mock import MagicMock, patch

from openend import histogram_prospective as protocol


def test_no_model_call_when_blocked_or_audit_only():
    for status, live, expected in (("IMPOSSIBLE", True, "blocked"),
                                   ("NOT RULED OUT", False, "audit_only")):
        no_model_call(status, live, expected)


def no_model_call(status, live, expected):
    with (patch.object(protocol, "preflight", return_value={"status": status}),
          patch.object(protocol, "write_json") as save,
          patch.object(protocol, "run", side_effect=AssertionError("runner was called")) as run):
        result = protocol.execute(MagicMock(), live=live)
        assert result == {"preflight": {"status": status}, "model_calls": 0,
                          "execution": expected}
        assert save.call_count == 2
        run.assert_not_called()


def test_allow_path_writes_preflight_before_model_and_checks_results():
    decision = {"status": "NOT RULED OUT", "suite_sha256": "abc",
                "reference": "best_fit", "references": {"best_fit": {"bins": 101}}}
    out = MagicMock()
    with (patch.object(protocol, "preflight", return_value=decision),
          patch.object(protocol, "write_json") as save,
          patch.object(protocol, "run") as run):
        def fake_run(*_, **kwargs):
            assert kwargs["domain"] == protocol.DOMAIN
            assert save.call_count >= 1
            return {"fresh_dev_sha256": "abc", "best_reference": "best_fit",
                    "references": decision["references"], "recorded_model_calls": 16}
        run.side_effect = fake_run
        assert protocol.execute(out, live=True)["model_calls"] == 16
        run.side_effect = None
        run.return_value = {"fresh_dev_sha256": "other"}
        with TestCase().assertRaisesRegex(ValueError, "scored evaluation"):
            protocol.execute(out, live=True)
