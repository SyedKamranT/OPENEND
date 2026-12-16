"""Prospective paired 16-slot diagnostic, using only local bounded JSON proposals."""
import argparse
from pathlib import Path

from .artifacts import canonical, file_hash, snapshot_source, source_manifest, write_json
from .benchmark import evaluate, pack
from .development_blocks import suite
from .grammar import policy_schema
from .local import LocalBackend
from .policy import REFERENCES
from .utility_runner import SYSTEM, parse

MASTER = 2026121604
SEEDS = (43001, 43002, 43003, 43004)
MODEL = "qwen2.5-coder:1.5b"
DIGEST = "d7372fd828518a4d38b1eb196c673c31a85f2ed302b3d1e406c4c2d1b64a0668"
PARENT = REFERENCES["best_fit"]


def trace(train, *, alternative=False):
    """Choose by descending gap, then ascending stable ID; show chosen-bin residuals."""
    candidates = []
    for instance in train:
        bins, assignments = pack(PARENT, instance)
        candidates.append((bins - instance.lower_bound,
                           instance.instance_id, instance, assignments))
    gap, _, instance, assignments = min(candidates, key=lambda x: (-x[0], x[1]))
    remaining, decisions, alternatives, last_new = [], [], [], 0
    for i, (item, bin_id) in enumerate(zip(instance.items, assignments, strict=True)):
        if alternative:
            next_bin = min(
                ((residual, index) for index, residual in enumerate(remaining)
                 if index != bin_id and residual >= item),
                default=None,
            )
            alternatives.append(
                None if next_bin is None else {"bin": next_bin[1], "residual_before": next_bin[0]}
            )
        opened = bin_id == len(remaining)
        if opened:
            remaining.append(instance.capacity)
            last_new = i
        before = remaining[bin_id]
        remaining[bin_id] -= item
        decisions.append([i, item, bin_id, before, remaining[bin_id], opened])
    record = {"stream_id": instance.instance_id, "lower_bound": instance.lower_bound,
            "bins_used": len(remaining), "gap": gap,
            "columns": ["position", "item", "bin", "chosen_residual_before",
                        "chosen_residual_after", "new_bin"],
            "decisions": decisions[max(0, last_new - 19):last_new + 1]}
    if alternative:
        record["next_best_feasible_existing_bin"] = alternatives[max(0, last_new - 19):last_new + 1]
    return record


def schedule(seeds=SEEDS, arms=('original', 'feedback')):
    for block in range(2):
        for i, seed in enumerate(seeds):
            for arm in (arms if i % 2 == 0 else arms[::-1]):
                yield block, seed, arm


def run(output, root, *, backend=None, master=MASTER, seeds=SEEDS,
        arms=("original", "feedback"), trace_builder=None,
        protocol_path="docs/next-experiment-best-fit-feedback.md"):
    if trace_builder is None:
        trace_builder = lambda train, arm: trace(train) if arm == "feedback" else None
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    identity = None
    manifest = {"status": "initializing", "requested_model": MODEL, "digest": DIGEST}
    write_json(output / "manifest.json", manifest)
    try:
        backend = backend or LocalBackend(MODEL, 512, structured=True)
        identity = backend.identity()
        if identity["model_digest"] != DIGEST:
            raise ValueError("planned local model digest mismatch")
        source = source_manifest(root)
        snapshot_source(root, source, output / "source.zip")
        protocol = root / protocol_path
        (output / "protocol.md").write_bytes(protocol.read_bytes())
        train = {b: suite(master, b, "train", 12) for b in range(2)}
        baselines = {b: evaluate(PARENT, s)["total_bins"] for b, s in train.items()}
        schema = policy_schema()
        plan = []
        for block, seed, arm in schedule(seeds, arms):
            base = canonical({"parent": PARENT.to_object(), "objective": "minimize_total_training_bins",
                              "training_total_bins": baselines[block]})
            prompt = base
            supplied_trace = trace_builder(train[block], arm)
            if supplied_trace is not None:
                prompt += ("\nTraining-only Best Fit trace. The lower bound is not "
                           "necessarily attainable. " + canonical(supplied_trace))
            if len((SYSTEM + prompt).encode()) + 1024 > backend.context:
                raise ValueError("frozen prompt exceeds conservative context reservation")
            plan.append({"block": block, "seed": seed, "arm": arm, "system": SYSTEM,
                         "prompt": prompt, "schema": schema})
        write_json(output / "plan.json", plan)
        wins, rows = {}, []
        with (output / "events.jsonl").open("x", encoding="utf-8") as journal:
            for req in plan:
                journal.write(canonical({"phase": "started", "request": req}) + "\n")
                journal.flush()
                response = backend.generate(req["system"], req["prompt"], req["schema"], req["seed"])
                row = {"block": req["block"], "arm": req["arm"], "seed": req["seed"],
                       "status": response.status, "usage": response.usage,
                       "metadata": response.metadata, "response": response.text}
                key = (req["block"], req["arm"])
                if response.status == "ok":
                    try:
                        policy = parse(response.text)
                    except (TypeError, ValueError, RecursionError):
                        row["status"] = "invalid"
                    else:
                        score = evaluate(policy, train[key[0]])["total_bins"]
                        row["training_bins"] = score
                        if score < (wins[key][0] if key in wins else baselines[key[0]]):
                            wins[key] = (score, policy, req["seed"])
                rows.append(row)
                journal.write(canonical({"phase": "finished", **row}) + "\n")
                journal.flush()
                if response.status not in {"ok", "incomplete_response", "truncated"}:
                    break
        if len(rows) != len(plan) or rows[-1]["status"] not in {
            "ok", "invalid", "incomplete_response", "truncated"
        }:
            raise RuntimeError("terminal failure; raw evidence retained and no development scoring")
        write_json(output / "frozen.json", [
            {"block": b, "arm": arm, "policy": wins.get((b, arm), (None, PARENT))[1].to_object()}
            for b in range(2) for arm in arms
        ])
        result = []
        for b in range(2):
            development = suite(master, b, "development_eval", 12)
            for arm in arms:
                score, policy, seed = wins.get((b, arm), (baselines[b], PARENT, None))
                selected = [r for r in rows if (r["block"], r["arm"]) == (b, arm)]
                result.append({"block": b, "arm": arm, "attempts": len(selected),
                               "valid": sum("training_bins" in r for r in selected),
                               "strict_training_wins": sum(r.get("training_bins", baselines[b]) < baselines[b]
                                                           for r in selected),
                               "training_reference": baselines[b], "selected_training_bins": score,
                               "selected_seed": seed,
                               "development_reference": evaluate(PARENT, development)["total_bins"],
                               "selected_development_bins": evaluate(policy, development)["total_bins"],
                               "input_tokens": sum(r["usage"].get("input_tokens", 0) for r in selected),
                               "output_tokens": sum(r["usage"].get("output_tokens", 0) for r in selected)})
        write_json(output / "result.json", result)
        manifest["status"] = "completed"
        return result
    finally:
        if manifest["status"] != "completed":
            manifest["status"] = "failed"
        manifest["backend"] = identity
        manifest["artifacts"] = {p.name: file_hash(p) for p in output.iterdir() if p.name != "manifest.json"}
        write_json(output / "manifest.json", manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(canonical(run(args.output, Path.cwd())))


if __name__ == "__main__":
    main()

