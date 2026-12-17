import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "funsearch_transfer", ROOT / "scripts/calibrate_funsearch_transfer.py"
)
module = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(module)


def test_priority_boundaries():
    assert [module.priority(gap) for gap in (2, 3, 5, 7, 9, 12, 15, 21, 22)] == [
        4, 3, 2, 1, 0.9, 0.95, 0.97, 0.98, 0.99
    ]


def test_locked_public_transfer_replays():
    actual = module.transfer()
    reference = json.loads((ROOT / "data/benchmark/funsearch-transfer-v1.json").read_text())
    assert actual == reference
    assert actual["overall"]["native_early_opens"] > 0
    assert not actual["passes_locked_screen"]
