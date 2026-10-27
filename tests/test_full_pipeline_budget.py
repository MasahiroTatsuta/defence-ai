import copy
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from kaggle_nb.full_pipeline_budget import GIB, MIB, full_budget, plan_three_arm_jobs


class BudgetTests(unittest.TestCase):
    def setUp(self):
        old = ROOT/"experiments/2026-10-26_d1-fair-comparison"
        self.old_jobs = json.loads((old/"full_design_jobs.json").read_text())
        self.bounds = json.loads((old/"pilot_resource_gate.json").read_text())["bounds"]
        self.fixed = json.loads((old/"pilot_resource_gate.json").read_text())["fixed_with_protocol_bound_bytes"]

    def test_full_three_arm_counts_limits_and_no_seed_reuse(self):
        before = copy.deepcopy((self.old_jobs, self.bounds))
        jobs = plan_three_arm_jobs(self.old_jobs, self.bounds, self.fixed)
        self.assertEqual(sum(j["matches"] for j in jobs), 780)
        self.assertEqual(sum(j["matches"] for j in jobs if j["phase"] == "exploration"), 240)
        self.assertEqual(sum(j["matches"] for j in jobs if j["phase"] == "confirmation"), 540)
        self.assertEqual(len(jobs), 69)
        self.assertEqual((self.old_jobs, self.bounds), before)
        for phase in ("exploration", "confirmation"):
            for stage in ("main", "guard"):
                first = next(j for j in jobs if (j["phase"], j["stage"]) == (phase, stage))
                self.assertEqual(first["matches"], 3)
        for job in jobs:
            self.assertLessEqual(job["matches"], 12)
            self.assertEqual(job["fixed_bytes"], self.fixed)
            self.assertTrue(all("seed" not in g for g in job["groups"]))

    def test_all_downstream_and_failures_reserved_without_cow_credit_or_cap_change(self):
        jobs = plan_three_arm_jobs(self.old_jobs, self.bounds, self.fixed)
        r = full_budget(3*GIB, jobs, free_bytes=28*GIB)
        self.assertEqual(sum(r["components"].values()), r["total_reserved_bytes"])
        self.assertEqual(r["current_cap_bytes"], 5*GIB)
        self.assertFalse(r["proposed_cap_is_approved"])
        self.assertFalse(r["cow_saving_deducted"])
        self.assertFalse(r["launch_ready"])
        self.assertEqual(r["components"]["gpu_failure_and_nonresponse_retry_pool"], GIB)
        self.assertEqual(r["components"]["cpu_failure_and_nonresponse_retry_pool"], 128*MIB)
        self.assertEqual(r["components"]["final_selected_zip_cpu_offline_seven"], 128*MIB)
        self.assertTrue(r["stage_forecasts_fit"])
        self.assertLessEqual(r["cpu_notebook_max_reserved_seconds"], 28800)
        self.assertGreaterEqual(r["proposed_cap_bytes"], r["total_reserved_bytes"])
        low = full_budget(3*GIB, jobs, free_bytes=10*GIB)
        self.assertFalse(low["local_free_and_recovery_space_fit"])

    def test_approved_cap_changes_only_scoped_budget_not_workload_or_launch_gate(self):
        jobs = plan_three_arm_jobs(self.old_jobs, self.bounds, self.fixed)
        approval = dict(schema="o1-retention-cap-approval-v1", scope="2026-10-27_o1-study",
                        approved=True, cap_bytes=10*GIB)
        old = full_budget(3241158936, jobs, free_bytes=28*GIB)
        new = full_budget(3241158936, jobs, free_bytes=28*GIB,
                          retention_cap_bytes=10*GIB, cap_approval=approval)
        self.assertEqual(new["components"], old["components"])
        self.assertEqual(new["total_reserved_bytes"], 9714641674)
        self.assertEqual(new["current_cap_excess_bytes"], 0)
        self.assertEqual(new["status"], "full_plan_fits_current_cap")
        self.assertTrue(new["proposed_cap_is_approved"])
        self.assertFalse(new["launch_ready"])
        self.assertEqual(old["current_cap_bytes"], 5*GIB)
        self.assertEqual(approval["cap_bytes"], 10*GIB)
        low = full_budget(3241158936, jobs, free_bytes=10*GIB,
                          retention_cap_bytes=10*GIB, cap_approval=approval)
        self.assertFalse(low["local_free_and_recovery_space_fit"])

    def test_missing_or_wrong_scope_approval_cannot_raise_cap(self):
        valid = dict(schema="o1-retention-cap-approval-v1", scope="2026-10-27_o1-study",
                     approved=True, cap_bytes=10*GIB)
        invalid = [None, {}, dict(valid, scope="old-d1-study"), dict(valid, approved=False),
                   dict(valid, approved=1), dict(valid, cap_bytes=11*GIB)]
        for approval in invalid:
            with self.subTest(approval=approval), self.assertRaises(ValueError):
                full_budget(3*GIB, [], free_bytes=28*GIB,
                            retention_cap_bytes=10*GIB, cap_approval=approval)
        for cap in (True, 0, -1, 10.0*GIB):
            with self.subTest(cap=cap), self.assertRaises(ValueError):
                full_budget(3*GIB, [], free_bytes=28*GIB, retention_cap_bytes=cap)


if __name__ == "__main__":
    unittest.main()
