"""Offline checks for the frozen Best Fit feedback protocol."""
import json
from pathlib import Path

from openend.backends import Proposal
from openend.best_fit_feedback import DIGEST, run

ROOT = Path(__file__).resolve().parents[2]


class RecordedBestFit:
    context = 8192

    def __init__(self):
        self.requests = []

    def identity(self):
        return {"model_digest": DIGEST}

    def generate(self, system, prompt, schema, seed):
        self.requests.append((prompt, seed))
        return Proposal('{"expression":["neg","gap"]}', {"input_tokens": 1, "output_tokens": 1},
                        {"request_sent": False})


def test_frozen_pairs_and_pure_training_prompts(tmp_path):
    output = tmp_path / "run"
    backend = RecordedBestFit()
    rows = run(output, ROOT, backend=backend)
    plan = json.loads((output / "plan.json").read_text())
    assert len(plan) == len(backend.requests) == 16
    for pos, (left, right) in enumerate(zip(plan[::2], plan[1::2], strict=True)):
        assert left["seed"] == right["seed"] == 43001 + pos % 4
        assert left["block"] == right["block"] == pos // 4
        assert left["arm"] == ("original" if pos % 2 == 0 else "feedback")
        original, feedback = (left, right) if pos % 2 == 0 else (right, left)
        base, extra = feedback["prompt"].split("\n", 1)
        assert original["prompt"] == base
        assert "development_eval/" not in extra
        trace = json.loads(extra[extra.index("{"):])
        assert trace["stream_id"].startswith("train/")
        points = trace["decisions"]
        assert 1 <= len(points) <= 20
        assert points[-1][-1] is True
        assert [p[0] for p in points] == list(range(points[0][0], points[-1][0] + 1))
    assert all(r["attempts"] == r["valid"] == 4 and r["selected_seed"] is None for r in rows)
    assert all(r["selected_development_bins"] == r["development_reference"] for r in rows)
