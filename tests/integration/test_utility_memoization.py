"""Exact expression caching must not change experiment artifacts."""

import io
from unittest.mock import patch

from openend import utility_runner
from openend.development_blocks import suite


def test_cache_reduces_calls_with_identical_results_and_journal():
    config = {**utility_runner.CONFIG, "calls": 40, "seeds": [42, 137, 2024], "per_family": 12}
    counts = []
    for block in range(2):
        train = suite(2026121604, block, "train", 12)
        outcomes = []
        totals = []
        for cached in (False, True):
            journal = io.StringIO()
            with patch.object(utility_runner, "evaluate", wraps=utility_runner.evaluate) as evaluate:
                result = utility_runner.execute(
                    config, utility_runner.Offline(), train, journal, memoize=cached
                )
                totals.append(evaluate.call_count)
            outcomes.append((result, journal.getvalue()))
        assert outcomes[0] == outcomes[1]
        assert 0 < totals[1] < totals[0]
        counts.append(totals)
    print("Underlying evaluate() calls [uncached, cached] by suite:", counts)
