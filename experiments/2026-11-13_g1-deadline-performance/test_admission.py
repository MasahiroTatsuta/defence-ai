"""予算超過・期限境界・採否短縮・誤った解放を拒否するstdlib検査。"""
from datetime import datetime, timedelta
import json
from pathlib import Path
import unittest
from admission import assess

BUDGET = json.loads((Path(__file__).resolve().parent / 'full_pipeline_budget.json').read_bytes())
LATEST = datetime.fromisoformat(BUDGET['latest_workflow_start_utc'])


class AdmissionTests(unittest.TestCase):
    def test_exact_latest_start_fits_but_does_not_authorize(self):
        result = assess(BUDGET, LATEST)
        self.assertTrue(result['budget_fits_now'])
        self.assertFalse(result['launch_ready'])
        self.assertFalse(result['G1_adoption_released'])

    def test_one_microsecond_late_rejected(self):
        self.assertFalse(assess(BUDGET, LATEST + timedelta(microseconds=1))['budget_fits_now'])

    def test_full_retention_at_cap(self):
        self.assertTrue(assess(BUDGET, LATEST, extra_reserved_bytes=BUDGET['proposed_retention_margin_bytes'])['budget_fits_now'])

    def test_one_byte_over_cap_rejected(self):
        self.assertFalse(assess(BUDGET, LATEST, extra_reserved_bytes=BUDGET['proposed_retention_margin_bytes'] + 1)['budget_fits_now'])

    def test_reduced_N_rejected(self):
        self.assertFalse(assess(BUDGET, LATEST, proposed_matches=80)['budget_fits_now'])

    def test_extra_retry_rejected(self):
        self.assertFalse(assess(BUDGET, LATEST, requested_retries=1)['budget_fits_now'])

    def test_four_new_CPU_rejected(self):
        self.assertFalse(assess(BUDGET, LATEST, new_concurrency=4)['budget_fits_now'])

    def test_two_CPU_needs_new_schedule(self):
        self.assertFalse(assess(BUDGET, LATEST, new_concurrency=2)['budget_fits_now'])

    def test_external_true_is_not_release(self):
        self.assertFalse(assess(BUDGET, LATEST, external_ready=True)['launch_ready'])

    def test_ambiguous_timezone_rejected(self):
        with self.assertRaises(ValueError):
            assess(BUDGET, LATEST.replace(tzinfo=None))


if __name__ == '__main__':
    unittest.main()
