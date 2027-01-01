import io
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import review_inputs08 as inputs
import offline_worker08 as worker


class Collection(unittest.TestCase):
    def test_numeric_policy_only(self):
        rows = [b'  recently_closed_max_age_hours: 1 # omitted',
                b'  active_charger_power_threshold_w: 2',
                b'  signal_correlation_window_seconds: 3']
        def project(values):
            return inputs.review_config(b'other: private\nlive_processing:\n' +
                                        b'\n'.join(values) + b'\nother: private\n')
        self.assertEqual(project(rows), b'live_processing:\n' +
                         b'\n'.join(row.split(b' #')[0] for row in rows) + b'\n')
        for bad in (rows[:-1], rows + rows, rows + [b'  extra: 4'],
                    [*rows[:2], rows[2] + b' !unsafe']):
            self.assertRaises(worker.b.Hold, project, bad)

    def test_collection_error_is_counted_and_redacted(self):
        counter = worker.Totals()
        crash = SimpleNamespace(message='FileNotFoundError: private',
                                path='/private/sync_home_charging_sessions_from_allocation.py', lineno=85)
        report = SimpleNamespace(nodeid='tests/'+worker.CASES[12], failed=True,
                                 longrepr=SimpleNamespace(reprcrash=crash))
        with patch.object(sys, '__stdout__', io.StringIO()) as log:
            for _ in range(7):
                counter.pytest_collectreport(report)
        self.assertEqual(counter.errors, 7)
        self.assertEqual(len(log.getvalue().splitlines()), 4)
        self.assertNotIn('private', log.getvalue())
        self.assertIn('FileNotFoundError', log.getvalue())
