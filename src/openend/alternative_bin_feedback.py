"""Prospective local paired test of existing-bin alternative information."""

import argparse
import json
from pathlib import Path

from .artifacts import file_hash
from .backends import Proposal
from .best_fit_feedback import run, trace

MASTER = 2026121605
SEEDS = (44001, 44002, 44003, 44004)
ARMS = ("chosen_bin", "alternative_bin")
PROTOCOL = "docs/next-experiment-alternative-bin-feedback.md"


def diagnostic(output, root, *, backend=None):
    return run(output, root, backend=backend, master=MASTER, seeds=SEEDS, arms=ARMS,
               trace_builder=lambda train, arm: trace(train, alternative=arm == ARMS[1]),
               protocol_path=PROTOCOL)


def replay(source, output, root):
    """Recompute and byte-compare the complete run using only its saved responses."""
    def read(name):
        return json.loads((source / name).read_text(encoding="utf-8"))

    manifest = read("manifest.json")
    expected = {"source.zip", "protocol.md", "plan.json", "events.jsonl", "frozen.json", "result.json"}
    if (manifest["status"] != "completed" or set(manifest["artifacts"]) != expected
            or any(file_hash(source / name) != value
                   for name, value in manifest["artifacts"].items())):
        raise ValueError("Expected a complete intact run")
    if (source / "protocol.md").read_bytes() != (root / PROTOCOL).read_bytes():
        raise ValueError("Current protocol differs from saved protocol")
    events = [json.loads(line) for line in (source / "events.jsonl").read_text().splitlines()]
    if len(events) != 32 or [e["phase"] for e in events] != ["started", "finished"] * 16:
        raise ValueError("Unexpected number/order of saved events")

    class Recorded:
        context = manifest["backend"]["options"]["num_ctx"]
        index = 0

        def identity(self):
            return manifest["backend"]

        def generate(self, system, prompt, schema, seed):
            started, finished = events[self.index:self.index + 2]
            request = started["request"]
            if any(request[k] != value for k, value in {"system": system, "prompt": prompt,
                                                      "schema": schema, "seed": seed}.items()):
                raise ValueError("Saved request mismatch")
            # Bad JSON and valid JSON share this provider outcome; the scorer rechecks it.
            status = "ok" if finished["status"] == "invalid" else finished["status"]
            self.index += 2
            return Proposal(finished["response"], finished["usage"], finished["metadata"], status)

    recorded = Recorded()
    diagnostic(output, root, backend=recorded)
    if recorded.index != len(events) or any(
        (source / name).read_bytes() != (output / name).read_bytes()
        for name in ("plan.json", "events.jsonl", "frozen.json", "result.json")
    ):
        raise ValueError("Saved response replay diverged")
    return {"replay": "matched", "attempts": recorded.index // 2, "model_calls": 0}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "replay"))
    parser.add_argument("output", type=Path, help="New private artifact directory")
    parser.add_argument("--source", type=Path, help="Completed run to replay")
    args = parser.parse_args()
    if args.action == "run":
        print(json.dumps(diagnostic(args.output, Path.cwd()), indent=2))
    elif args.source is None:
        parser.error("replay requires --source")
    else:
        print(json.dumps(replay(args.source, args.output, Path.cwd())))


if __name__ == "__main__":
    main()
