from pathlib import Path
import tempfile
import unittest

import numpy as np

from calibrate_funsearch_public import parse, priorities, replay

class CalibrationTests(unittest.TestCase):
    def test_blob_pin_rejects_changed_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / 'changed.ipynb'
            p.write_text('{}')
            with self.assertRaisesRegex(ValueError, 'unexpected notebook blob'):
                parse(p)

    def test_or_threshold_and_tie(self):
        np.testing.assert_array_equal(
            priorities('OR3', 'restricted', np.array([13, 20, 34, 35]), 13),
            [400, 100, 98, 99])
        self.assertEqual(replay('OR3', 'restricted', 10, [6, 7, 2, 4]),
                         {'bins': 3, 'early_opens': 0})

    def test_native_can_open_early(self):
        self.assertEqual(replay('OR3', 'native', 30, [10, 10]),
                         {'bins': 2, 'early_opens': 1})
        self.assertEqual(replay('OR3', 'restricted', 30, [10, 10]),
                         {'bins': 1, 'early_opens': 0})

    def test_weibull_uses_previous_eligible_score(self):
        np.testing.assert_allclose(priorities('Weibull 5k', 'native', np.array([4, 10, 10]), 4),
                                  [10.25, -18.0625, 0.0])

    def test_bad_item_fails_closed(self):
        for item in (0, -1, 11, True):
            with self.assertRaises(ValueError):
                replay('OR3', 'native', 10, [item])
