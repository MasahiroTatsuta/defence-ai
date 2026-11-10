"""Quota scheduling boundary tests; no account request or model inference."""
import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('eco', Path(__file__).resolve().parents[1] / 'tools/codex_eco.py')
eco = importlib.util.module_from_spec(spec)
spec.loader.exec_module(eco)


class EcoTests(unittest.TestCase):
    def bucket(self, used=3, reset=2000, minutes=300):
        return {'primary': {'usedPercent': used, 'resetsAt': reset, 'windowDurationMins': minutes}}

    def test_healthy(self):
        self.assertTrue(eco.classify(self.bucket(), 1000)['allow_model_work'])

    def test_exact_twenty_stops(self):
        self.assertFalse(eco.classify(self.bucket(80), 1000)['allow_model_work'])

    def test_fifteen_urgent(self):
        self.assertTrue(eco.classify(self.bucket(85), 1000)['urgent_checkpoint'])

    def test_not_a_five_hour_window(self):
        self.assertEqual(eco.classify(self.bucket(minutes=60), 1000)['mode'], 'quota_unknown')

    def test_stale_reset_is_not_permission(self):
        self.assertFalse(eco.classify(self.bucket(reset=999), 1000)['allow_model_work'])

    def test_invalid_used(self):
        for used in (None, True, -1, 101, float('nan')):
            self.assertFalse(eco.classify(self.bucket(used), 1000)['allow_model_work'])

    def test_secondary_exhaustion(self):
        b = self.bucket()
        b['secondary'] = {'usedPercent': 100}
        self.assertFalse(eco.classify(b, 1000)['allow_model_work'])

    def test_timer_cannot_resume_without_new_window(self):
        cp = {'status': 'waiting_for_quota_reset', 'paused_window_reset': 2000, 'created_at': 1000}
        state = {'allow_model_work': True, 'remaining_percent': 97, 'resets_at': 2000}
        self.assertFalse(eco.ready(cp, state, 2300, 9000))
        state['resets_at'] = 3800
        self.assertTrue(eco.ready(cp, state, 2300, 9000))

    def test_handoff_and_capacity_and_deadline(self):
        cp = {'status': 'waiting_for_quota_reset', 'paused_window_reset': 2000, 'created_at': 1000}
        state = {'allow_model_work': True, 'remaining_percent': 97, 'resets_at': 3800}
        self.assertFalse(eco.ready(cp, state, 1050, 9000))
        self.assertFalse(eco.ready(cp, state, 9000, 9000))
        self.assertFalse(eco.ready({}, state, 2300, 9000))
        state['remaining_percent'] = 21
        self.assertFalse(eco.ready(cp, state, 2300, 9000))


if __name__ == '__main__':
    unittest.main()
