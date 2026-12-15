"""Reproduce the frozen offline utility experiment and explain the result."""

import json
from pathlib import Path

from .utility_runner import CONFIG, Offline, replay, run


def interview_demo(output: Path, root: Path) -> dict:
    """Run the frozen fixture; verify it and return an interpretation-friendly summary."""
    if not (root / "docs/utility-runner-v1-protocol.md").is_file():
        raise ValueError("run from the OPENEND repository root or pass --root")
    outcome = run(CONFIG, Offline(), output, root)
    verification = replay(output)
    if outcome["status"] != "completed":
        raise ValueError("offline interview run did not complete")

    runs = json.loads((output / "runs.json").read_text(encoding="utf-8"))
    by_key = {(r["seed"], r["arm"]): r for r in runs}
    rows = []
    for seed in CONFIG["seeds"]:
        uniform = by_key[(seed, "uniform")]
        weighted = by_key[(seed, "reference_weighted")]
        changes = sum(
            left["selection"]["parent"] != right["selection"]["parent"]
            for left, right in zip(uniform["events"], weighted["events"], strict=True)
        )
        uniform_selected = uniform["selected"]
        weighted_selected = weighted["selected"]
        rows.append(
            {
                "seed": seed,
                "paired_positions": len(uniform["events"]),
                "different_parent_positions": changes,
                "uniform_training_bins": uniform_selected["total_bins"],
                "weighted_training_bins": weighted_selected["total_bins"],
                "weighted_minus_uniform_bins": (
                    weighted_selected["total_bins"] - uniform_selected["total_bins"]
                ),
                "uniform_used_fallback": uniform_selected["used_fallback"],
                "weighted_used_fallback": weighted_selected["used_fallback"],
            }
        )

    return {
        "status": outcome["status"],
        "scope": "Offline seeded mutations on a reused training suite",
        "paired_seeds": rows,
        "different_parent_positions": sum(r["different_parent_positions"] for r in rows),
        "paired_positions": sum(r["paired_positions"] for r in rows),
        "replay": verification,
        "claim_boundary": (
            "Descriptive engineering reproduction only. Parent differences at paired positions "
            "include downstream archive differences. This is not fresh validation, an equivalence "
            "test, or a novelty claim."
        ),
    }
