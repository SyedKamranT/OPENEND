import copy
import json
from pathlib import Path

from openend.alternative_bin_feedback import MASTER, diagnostic, replay
from openend.backends import Proposal
from openend.best_fit_feedback import DIGEST, PARENT, trace
from openend.development_blocks import suite

ROOT = Path(__file__).resolve().parents[2]


class Stub:
    context = 8192

    def identity(self):
        return {"model_digest": DIGEST, "options": {"num_ctx": 8192}}

    def generate(self, system, prompt, schema, seed):
        text = "{}" if seed == 44001 else '{"expression":["neg","gap"]}'
        return Proposal(text, {"input_tokens": 1, "output_tokens": 2}, {"request_sent": False})


def test_trace_only_adds_correct_online_alternatives():
    for block in range(2):
        train = suite(MASTER, block, "train", 12)
        before, after = trace(train), copy.deepcopy(trace(train, alternative=True))
        alternatives = after.pop("next_best_feasible_existing_bin")
        assert before == after
        assert len(alternatives) == len(before["decisions"]) <= 20
        instance = next(i for i in train if i.instance_id == before["stream_id"])
        remaining = []
        expected = {}
        for pos, item in enumerate(instance.items):
            selected = PARENT.choose(item, remaining, instance.capacity)
            options = [(cap, index) for index, cap in enumerate(remaining)
                       if index != selected and cap >= item]
            if options:
                cap, index = sorted(options)[0]
                expected[pos] = {"bin": index, "residual_before": cap}
            else:
                expected[pos] = None
            if selected == len(remaining):
                remaining.append(instance.capacity)
            remaining[selected] -= item
        assert alternatives == [expected[row[0]] for row in before["decisions"]]


def test_complete_plan_and_exact_offline_replay(tmp_path):
    src, dst = tmp_path / "saved", tmp_path / "replayed"
    results = diagnostic(src, ROOT, backend=Stub())
    assert all(r["valid"] == 3 and r["attempts"] == 4 and not r["strict_training_wins"]
               for r in results)
    assert replay(src, dst, ROOT) == {"replay": "matched", "attempts": 16, "model_calls": 0}
    plan = json.loads((src / "plan.json").read_text())
    for i, (left, right) in enumerate(zip(plan[::2], plan[1::2], strict=True)):
        assert left["seed"] == right["seed"] == 44001 + i % 4
        assert left["arm"] == ("chosen_bin" if i % 2 == 0 else "alternative_bin")
        baseline, treatment = (left, right) if i % 2 == 0 else (right, left)
        b_prefix, b_trace = baseline["prompt"].split(". {", 1)
        t_prefix, t_trace = treatment["prompt"].split(". {", 1)
        assert b_prefix == t_prefix
        a = json.loads("{" + t_trace)
        a.pop("next_best_feasible_existing_bin")
        assert a == json.loads("{" + b_trace)
