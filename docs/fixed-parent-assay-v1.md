# Fixed-parent local development assay v1

Frozen before model calls. The paired selection study is difficult to interpret when both arms select identical parents. Isolate proposal ability by giving the generator each of First Fit, Best Fit and Worst Fit directly. No archive updates or parent selection. This is a generator diagnostic, not another test of the weighting rule.

Use only local Qwen2.5-Coder 1.5B Q4_K_M as a fast diagnostic. Pin the full model digest, original structured JSON grammar, original utility prompt, and 512 output-token limit. Use two new synthetic training-only blocks (master seed 2026121603, 12 streams per family), with four predefined generation seeds shared among parents (42101–42104). Run 24 requests total, no retries. No held-out evaluation or candidate selection for this assay. Count strict improvements over the supplied parent and over the best tested reference separately. All requests must be journaled before sending, including interrupted attempts. Replay logged responses and scores without inference.

From the repository root:
```sh
PYTHONPATH=src python scripts/fixed_parent_assay.py run /path/to/new.jsonl
PYTHONPATH=src python scripts/fixed_parent_assay.py replay /path/to/new.jsonl
```
