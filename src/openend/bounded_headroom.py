"""Frozen, interpretable Best Fit perturbations on synthetic development blocks."""

import argparse
import json
from pathlib import Path

from .artifacts import canonical, digest, file_hash, snapshot_source, source_manifest, write_json
from .benchmark import evaluate, successful
from .development_blocks import record, suite
from .policy import REFERENCES, Policy

MASTER = 2026121606
COEFFICIENTS = (-10, -4, -2, -1, -0.5, -0.25, 0.25, 0.5, 1, 2, 4, 10)
TERMS = ("index", "fraction", "exact_fit", ("mul", "gap", "item"))
PROTOCOL = "docs/protocol-bounded-headroom-v1.md"
FILE_SET = {"registry.json", "protocol.md", "source.zip", "training.json",
            "frozen.json", "development.json", "result.json"}


def registry():
    rows = [{"role": "reference", "name": name, "policy": p.to_object(), "id": p.identity}
            for name, p in REFERENCES.items()]
    for term in TERMS:
        term = list(term) if isinstance(term, tuple) else term
        for c in COEFFICIENTS:
            p = Policy.from_object({"expression": ["add", ["neg", "gap"], ["mul", c, term]]})
            rows.append({"role": "candidate", "term": term, "coefficient": c,
                         "policy": p.to_object(), "id": p.identity})
    if len(rows) > 128 or len({canonical(r["policy"]) for r in rows}) != len(rows):
        raise ValueError("Registry is too large or repeats a canonical expression")
    return rows


def select(rows):
    best_fit = next(r for r in rows if r.get("name") == "best_fit")
    winners = [r for r in rows if r["role"] == "candidate" and r["bins"] < best_fit["bins"]]
    # min is stable for ties: first registry entry wins.
    return min(winners, key=lambda r: r["bins"], default=best_fit)


def measure(entry, instances):
    result = evaluate(Policy.from_object(entry["policy"]), instances)
    return {**entry, "bins": result["total_bins"], "family_bins": result["family_bins"]}


def run(output, root, *, entries=None, master=MASTER, protocol=PROTOCOL, behavior_gate=None):
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    entries = registry() if entries is None else entries
    write_json(output / "registry.json", entries)
    source = source_manifest(root)
    snapshot_source(root, source, output / "source.zip")
    (output / "protocol.md").write_bytes((root / protocol).read_bytes())
    frozen_inputs = {f: file_hash(output / f) for f in ("registry.json", "source.zip", "protocol.md")}
    write_json(output / "manifest.json", {"status": "prepared", "frozen_inputs": frozen_inputs})
    artifact_names = FILE_SET
    if behavior_gate is not None:
        behavior = behavior_gate(entries)
        write_json(output / "behavior.json", behavior)
        artifact_names = artifact_names | {"behavior.json"}
        frozen_inputs["behavior.json"] = file_hash(output / "behavior.json")
        write_json(output / "manifest.json", {"status": "behavior_checked",
                                               "frozen_inputs": frozen_inputs})
        if not behavior["any_disagreement"]:
            raise ValueError("No probe disagreement; no outcome suite was loaded")
    training, frozen = [], []
    for block in range(2):
        train = suite(master, block, "train", 12)
        scores = [measure(entry, train) for entry in entries]
        training.append({"block": block, "suite": record(master, block, "train", 12), "scores": scores})
        frozen.append({"block": block, "selected": select(scores)})
    write_json(output / "training.json", training)
    write_json(output / "frozen.json", frozen)
    frozen_inputs = {**frozen_inputs, "frozen.json": file_hash(output / "frozen.json"),
                     "training.json": file_hash(output / "training.json")}
    write_json(output / "manifest.json", {"status": "selected", "frozen_inputs": frozen_inputs})
    dev_records, summaries = [], []
    for block in range(2):
        instances = suite(master, block, "development_eval", 12)
        controls = [measure(e, instances) for e in entries if e["role"] == "reference"]
        selected = measure(frozen[block]["selected"], instances)
        training_rows = training[block]["scores"]
        train_refs = {r["name"]: {"total_bins": r["bins"], "family_bins": r["family_bins"]}
                      for r in training_rows if r["role"] == "reference"}
        dev_refs = {r["name"]: {"total_bins": r["bins"], "family_bins": r["family_bins"]}
                    for r in controls}
        best_fit = train_refs["best_fit"]["total_bins"]
        picked = frozen[block]["selected"]
        summaries.append({
            "block": block, "training_best_fit": best_fit, "selected_training_bins": picked["bins"],
            "strict_training_winners": sum(r["role"] == "candidate" and r["bins"] < best_fit
                                           for r in training_rows),
            "selected_id": picked["id"], "selected_policy": picked["policy"],
            "training_references": train_refs, "development_references": dev_refs,
            "selected_development_bins": selected["bins"],
            "selected_training_family_bins": picked["family_bins"],
            "selected_development_family_bins": selected["family_bins"],
            "training_screen_pass": successful(
                {"total_bins": picked["bins"], "family_bins": picked["family_bins"]}, train_refs),
            "development_screen_pass": successful(
                {"total_bins": selected["bins"], "family_bins": selected["family_bins"]}, dev_refs),
        })
        dev_records.append({"block": block, "suite": record(master, block, "development_eval", 12),
                            "controls": controls, "selected": selected})
    write_json(output / "development.json", dev_records)
    result = {"candidate_count": sum(r["role"] == "candidate" for r in entries),
              "reference_count": len(REFERENCES), "blocks": summaries, "model_calls": 0}
    write_json(output / "result.json", result)
    write_json(output / "manifest.json",
               {"status": "completed", "frozen_inputs": frozen_inputs, "registry_digest": digest(entries),
                "artifacts": {f: file_hash(output / f) for f in sorted(artifact_names)}})
    return result


def replay(previous, output, root, *, runner=run, expected_files=FILE_SET):
    manifest = json.loads((previous / "manifest.json").read_text())
    if (manifest["status"] != "completed" or set(manifest["artifacts"]) != expected_files
            or any(file_hash(previous / k) != v for k, v in manifest["artifacts"].items())):
        raise ValueError("Saved run is not complete and intact")
    runner(output, root)
    if any((previous / name).read_bytes() != (output / name).read_bytes()
           for name in expected_files - {"source.zip"}):
        raise ValueError("Deterministic benchmark replay mismatch")
    return {"replay": "matched", "model_calls": 0}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("action", choices=("run", "replay"))
    p.add_argument("output", type=Path)
    p.add_argument("--source", type=Path)
    args = p.parse_args()
    if args.action == "run":
        result = run(args.output, Path.cwd())
    elif args.source is not None:
        result = replay(args.source, args.output, Path.cwd())
    else:
        p.error("replay requires --source")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
