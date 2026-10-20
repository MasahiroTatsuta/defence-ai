"""予算の段階ゲートと全固定カード保持の軽量回帰。stdlibのみ。"""
import json
from pathlib import Path
import unittest
import budget

class BudgetChecks(unittest.TestCase):
    def test_first_triple_recovery_is_serial_before_parallel(self):
        self.assertEqual(budget.makespan([10,5,6,7],2),22)
        self.assertEqual(budget.makespan([10,5,6,7],1),28)
        with self.assertRaises(AssertionError):budget.makespan([1],6)
    def test_rebatch_preserves_exact_cards_order_and_stage_gates(self):
        jobs=budget.read(budget.PREP/'campaign.json')['jobs'][5:]
        for size,expected_jobs in ((2,299),(4,152)):
            phases=budget.batches(jobs,size)
            self.assertEqual(sum(len(p['jobs']) for p in phases),expected_jobs)
            self.assertEqual([c for p in phases for j in p['jobs'] for g in j for c in g], [c for j in jobs for g in j['blocks'] for c in g])
            for p in phases:
                self.assertEqual(len(p['jobs'][0]),1)
                self.assertTrue(all(len(g)==3 for j in p['jobs'] for g in j))
                self.assertTrue(p['stage_prerequisites'])
    def test_individual_eight_hour_reservation_and_global_hard_scenario(self):
        report=budget.read(budget.HERE/'budget_report.json')
        for proposal in report['proposals']:
            self.assertTrue(proposal['individual_notebook_8h_reservation_fits'])
            self.assertLessEqual(proposal['max_notebook_reserved_seconds'],28800)
            self.assertGreater(proposal['outer_match_timeout_scenario_stage_hours']['exploration'],24)
            self.assertGreater(proposal['outer_match_timeout_scenario_stage_hours']['confirmation'],48)
    def test_unmeasured_benchmark_and_sensitivity_do_not_release(self):
        report=budget.read(budget.HERE/'budget_report.json')
        self.assertFalse(report['benchmark_measured']);self.assertFalse(report['performance_released'])
        proposal=budget.read(budget.HERE/'batch12_proposal.json')
        self.assertEqual(proposal['phases'],budget.batches(budget.read(budget.PREP/'campaign.json')['jobs'][5:],4))
        self.assertFalse(proposal['performance_started'])
        for p in report['proposals']:
            for s in p['scenarios']:
                self.assertEqual(sum(x['cards'] for x in s['phases']),1770)
                self.assertEqual(sum(x['unmeasured_benchmark_cards'] for x in s['phases']),90)
        current,batched,referenced=report['proposals']
        self.assertFalse(current['scenarios'][0]['output_within_cap'])
        self.assertFalse(batched['scenarios'][1]['output_within_cap'])
        self.assertTrue(referenced['scenarios'][1]['output_within_cap'])
        self.assertFalse(referenced['scenarios'][2]['output_within_cap'])

if __name__=='__main__':
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(BudgetChecks)
    r=unittest.TextTestRunner().run(suite)
    if not r.wasSuccessful():raise SystemExit(1)
    proof=dict(status='passed',tests=r.testsRun,local_model_loads=0,api_posts=0,
        sources_sha256={p.name:budget.sha(p) for p in budget.HERE.glob('*.py')},
        budget_report_sha256=budget.sha(budget.HERE/'budget_report.json'),packages_sha256=budget.sha(budget.HERE/'packages.json'),
        batch12_proposal_sha256=budget.sha(budget.HERE/'batch12_proposal.json'))
    (budget.HERE/'verification.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
