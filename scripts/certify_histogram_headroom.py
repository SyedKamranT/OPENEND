"""Build SciPy-assisted offline certificates; verify with integer arithmetic only.

From repository root:
  PYTHONPATH=src python scripts/certify_histogram_headroom.py build cert.json
  PYTHONPATH=src python scripts/certify_histogram_headroom.py verify cert.json

For the published synthetic prospective suite only. Never runs a model.
"""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
import json
from pathlib import Path

from openend.artifacts import digest
from openend.histogram_live import instances
from openend.histogram_prospective import DOMAIN, preflight

SCALE = 10**6


@lru_cache
def patterns(capacity, width):
    """Enumerate every nonempty vector of counts that fits in one bin."""
    def visit(size, remaining, prefix):
        if size > width:
            if any(prefix):
                yield prefix
            return
        for n in range(remaining // size + 1):
            yield from visit(size + 1, remaining - size * n, (*prefix, n))

    return tuple(visit(1, capacity, ()))


def dot(left, right):
    return sum(a * b for a, b in zip(left, right, strict=True))


def demand(items):
    counts = Counter(items)
    return tuple(counts[k] for k in range(1, max(items) + 1))


def certify(items, capacity):
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, linprog, milp

    d = demand(items)
    ps = patterns(capacity, len(d))
    a = np.array(ps, dtype=int)
    dual = linprog(-np.array(d), A_ub=a, b_ub=np.ones(len(ps)), bounds=(0, None))
    if not dual.success:
        raise RuntimeError("dual solver failed")
    weights = [max(0, int(w * SCALE)) for w in dual.x]
    den = max(SCALE, max(dot(p, weights) for p in ps))
    cover = milp(np.ones(len(ps)), integrality=np.ones(len(ps)),
                 bounds=Bounds(0, np.inf), constraints=LinearConstraint(a.T, d, np.inf))
    if not cover.success:
        raise RuntimeError("cover solver failed")
    return dict(weights=weights, denominator=den,
                cover=[[j, round(n)] for j, n in enumerate(cover.x) if round(n)])


def verify_case(items, capacity, proof):
    d = demand(items)
    ps = patterns(capacity, len(d))
    weights, den = proof["weights"], proof["denominator"]
    if (type(den) is not int or den <= 0 or len(weights) != len(d)
            or any(type(w) is not int or w < 0 for w in weights)
            or any(dot(p, weights) > den for p in ps)):
        raise ValueError("invalid lower-bound certificate")
    lower = (dot(weights, d) + den - 1) // den
    packed, used, seen = [0] * len(d), 0, set()
    for j, n in proof["cover"]:
        if (type(j) is not int or type(n) is not int or n <= 0
                or not 0 <= j < len(ps) or j in seen):
            raise ValueError("invalid upper-bound certificate")
        seen.add(j)
        used += n
        for i, copies in enumerate(ps[j]):
            packed[i] += copies * n
    if any(a < b for a, b in zip(packed, d, strict=True)):
        raise ValueError("upper witness does not cover demand")
    # A surplus place can be deleted; a non-tight bracket is still valid.
    if lower > used:
        raise ValueError("contradictory certificates")
    return lower, used


def suite():
    return tuple(instances("fresh_dev", 16, domain=DOMAIN))


def verify(proof):
    xs = suite()
    audit = preflight()
    h = digest([x.items for x in xs])
    if (proof["suite_sha256"] != h or h != audit["suite_sha256"]
            or len(proof["cases"]) != len(xs)):
        raise ValueError("unexpected suite")
    bounds = defaultdict(lambda: [0, 0])
    exact = 0
    for x, row in zip(xs, proof["cases"], strict=True):
        if row["id"] != x.instance_id:
            raise ValueError("case order or identity mismatch")
        lo, hi = verify_case(x.items, x.capacity, row)
        exact += lo == hi
        bounds[x.family][0] += lo
        bounds[x.family][1] += hi
    lo = sum(pair[0] for pair in bounds.values())
    hi = sum(pair[1] for pair in bounds.values())
    reference = audit["baseline_bins"]
    target = audit["target_max_bins"]
    return dict(cases=len(xs), exact_cases=exact, suite_sha256=h, offline_bounds=[lo, hi],
                family_bounds=dict(bounds), reference_bins=reference, target_max_bins=target,
                max_potential_savings_bins=reference - lo,
                decision="IMPOSSIBLE" if lo > target else "NOT RULED OUT")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("command", choices=["build", "verify"])
    ap.add_argument("path", type=Path)
    args = ap.parse_args()
    if args.command == "build":
        xs = suite()
        proof = dict(suite_sha256=digest([x.items for x in xs]),
                     cases=[dict(id=x.instance_id, **certify(x.items, x.capacity)) for x in xs])
        result = verify(proof)
        with args.path.open("x") as f:
            json.dump(proof, f, sort_keys=True, separators=(",", ":"))
            f.write("\n")
    else:
        result = verify(json.loads(args.path.read_text()))
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
