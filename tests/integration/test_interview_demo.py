"""End-to-end checks for a clean checkout's offline interview command."""

import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def command(*args):
    return subprocess.run(
        [sys.executable, "-m", *map(str, args)],
        cwd=ROOT,
        env={**os.environ, "PYTHONPATH": str(ROOT / "src")},
        text=True,
        capture_output=True,
        check=False,
        timeout=60,
    )


def test_demo_reproduces_frozen_result_and_preserves_evidence(tmp_path):
    output = tmp_path / "demo"
    result = command("openend", "interview-demo", "--output", output)
    assert result.returncode == 0, result.stderr
    summary = json.loads(result.stdout)
    assert summary["status"] == "completed"
    assert (summary["different_parent_positions"], summary["paired_positions"]) == (35, 120)
    assert summary["replay"] == {"replay": "matched", "attempts": 240, "model_calls": 0}
    assert [r["different_parent_positions"] for r in summary["paired_seeds"]] == [16, 7, 12]
    for row in summary["paired_seeds"]:
        assert row["uniform_training_bins"] == row["weighted_training_bins"] == 1476
        assert row["weighted_minus_uniform_bins"] == 0
        assert row["uniform_used_fallback"] and row["weighted_used_fallback"]
    assert "not fresh validation" in summary["claim_boundary"]

    manifest = (output / "run_manifest.json").read_bytes()
    duplicate = command("openend", "interview-demo", "--output", output)
    assert duplicate.returncode == 2
    assert (output / "run_manifest.json").read_bytes() == manifest

    journal = output / "events.jsonl"
    with journal.open("a", encoding="utf-8") as f:
        f.write("{}\n")
    rejected = command("openend.utility_runner", "replay", output)
    assert rejected.returncode != 0
    assert "hash mismatch" in rejected.stderr.lower()


def test_demo_rejects_wrong_checkout_before_creating_output(tmp_path):
    output = tmp_path / "demo"
    result = command("openend", "interview-demo", "--output", output, "--root", tmp_path)
    assert result.returncode == 2
    assert "repository root" in result.stderr
    assert not output.exists()
