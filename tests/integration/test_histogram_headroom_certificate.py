"""Independent small-case checks for the offline headroom certificate verifier."""
from itertools import product

import pytest

from scripts.certify_histogram_headroom import patterns, verify_case


@pytest.mark.parametrize("capacity,width", [(5, 3), (6, 4), (8, 5)])
def test_pattern_domain_complete(capacity, width):
    counts = product(*(range(capacity // s + 1) for s in range(1, width + 1)))
    expected = {v for v in counts
                if 0 < sum(i * c for i, c in enumerate(v, 1)) <= capacity}
    actual = patterns(capacity, width)
    assert len(actual) == len(expected)
    assert set(actual) == expected


def test_exact_certificate():
    # 3 and 2 fit together; the third item needs its own bin.
    ps = patterns(5, 3)
    proof = {"weights": [1, 2, 3], "denominator": 5,
             "cover": [[ps.index((0, 1, 1)), 1], [ps.index((0, 0, 1)), 1]]}
    assert verify_case((2, 3, 3), 5, proof) == (2, 2)
    with pytest.raises(ValueError, match="lower-bound"):
        verify_case((2, 3, 3), 5, {**proof, "weights": [1, 2, 4]})
    with pytest.raises(ValueError, match="does not cover"):
        verify_case((2, 3, 3), 5, {**proof, "cover": proof["cover"][:1]})
    with pytest.raises(ValueError, match="upper-bound"):
        verify_case((2, 3, 3), 5, {**proof, "cover": [*proof["cover"], proof["cover"][0]]})
