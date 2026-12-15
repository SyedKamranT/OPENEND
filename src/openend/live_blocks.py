"""Fixed-budget Qwen pilot. Results are descriptive development evidence."""
import argparse
import json
from pathlib import Path

from .block_runner import replay, run
from .local import LocalBackend
from .utility_runner import CONFIG

PLAN = {
    "master_seed": 2026121602,
    "blocks": 2,
    "search": {**CONFIG, "seeds": [42, 137], "calls": 8, "tokens": 40000},
}
DIGEST_PREFIX = {
    "qwen2.5-coder:1.5b": "d7372fd82851",
    "qwen3.5:9b-q4_K_M": "56671c2ab938",
}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("model", choices=DIGEST_PREFIX)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    backend = LocalBackend(args.model, PLAN["search"]["max_output_tokens"], structured=True)
    if not backend.identity()["model_digest"].startswith(DIGEST_PREFIX[args.model]):
        p.error("installed tag differs from the planned model digest")
    root = Path.cwd()
    result = run(
        args.output, root, PLAN, backend=backend,
        protocol=root / "docs/live-development-blocks-v1.md",
    )
    print(json.dumps({"result": result, "replay": replay(args.output)}, indent=2))


if __name__ == "__main__":
    main()
