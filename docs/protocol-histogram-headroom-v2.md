# Prospective histogram protocol with a model-call gate

`PYTHONPATH=src python -m openend.histogram_prospective output-dir`
recomputes the no-model preflight on fresh streams in the sealed
`openend-histogram-headroom-v2` seed domain. It records the exact same
evaluation suite and strictly action-matched deterministic references used
by the prospective runner. It writes the suite hash, all reference totals,
eligible cutoff, and conservative volume/large-item lower bound before any
model discovery or inference. At least 1% still means the same thing.

Add `--live` only to opt into inference. An IMPOSSIBLE result stops before
entering the model runner, even with that flag. NOT RULED OUT is not a
prediction of an online win. The default is audit-only. If a live run
finishes, its evaluation hash and reference totals must match the preflight.
The suite is public prospective evaluation, not an untouched final holdout.
Keep forbidden and allowed cells visible; do not tune protocols against them.
The historical `histogram_live` CLI and replay path keep their original seed
domain and format; they are not retroactively gated.
