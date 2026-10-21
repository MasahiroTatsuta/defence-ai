"""計画の封印・公平割付・集計の異常検出をstdlibだけで検証。"""
from collections import Counter
import copy
import json
import unittest
import build
from evaluate import evaluate, decision


class DesignTests(unittest.TestCase):
    def setUp(self):
        self.cards = build.cards()

    def synthetic(self, phase):
        result = []
        for c in self.cards:
            if c['phase'] != phase:
                continue
            delta = .12 + .01*((c['seed']-build.SEEDS[0]) % 3)
            result.append(dict(c, score=.5+(delta if c['variant']=='R0' else 0), verified=True, error=None))
        return result

    def test_seal(self):
        for name, pin in build.read(build.HERE/'manifest.json')['files_sha256'].items():
            self.assertEqual(build.sha(build.HERE/name), pin, name)
        binding = build.read(build.HERE/'binding.json')
        for item in binding['packages'].values():
            self.assertEqual(build.sha(build.ROOT/item['path']),item['zip_sha256'])

    def test_allocation(self):
        self.assertEqual(len(self.cards),840)
        self.assertEqual(len({c['card_id'] for c in self.cards}),840)
        self.assertEqual(Counter(c['phase'] for c in self.cards),dict(primary=400,extra=440))
        counts = Counter((c['opponent'],c['color'],c['variant'],c['position']) for c in self.cards)
        for (opponent,color,arm,pos), count in counts.items():
            self.assertEqual(count,5 if opponent=='BenchMark' else 25)
        for opponent in build.OPPONENTS:
            used = {c['seed'] for c in self.cards if c['opponent']==opponent}
            self.assertEqual(used,set(build.SEEDS[:10] if opponent=='BenchMark' else build.SEEDS))

    def test_schedule(self):
        jobs = build.jobs(self.cards)
        self.assertEqual(len(jobs),73)
        self.assertEqual([c for j in jobs for p in j['pairs'] for c in p],self.cards)
        for j in jobs:
            self.assertLessEqual(sum(map(len,j['pairs'])),12)
            if j['first_pair_full_recovery_gate']:
                self.assertEqual(len(j['pairs']),1)
            for pair in j['pairs']:
                self.assertEqual(len({c['pair_id'] for c in pair}),1)
                self.assertEqual({c['variant'] for c in pair},{'C0','R0'})

    def test_seed_audit(self):
        ledger = build.scan_seeds()
        self.assertEqual(ledger,build.read(build.HERE/'seed_ledger.json'))

    def test_primary_only_cannot_adopt(self):
        gate = evaluate(self.synthetic('primary'),self.cards,'primary')
        self.assertEqual(gate['estimates']['mixture']['n'],50)
        self.assertEqual(decision(gate),'await_extra_no_adoption')
        extra = evaluate(self.synthetic('extra'),self.cards,'extra')
        self.assertEqual(extra['estimates']['BenchMark']['n'],10)
        self.assertEqual(decision(gate,extra),'performance_confirmed_final_zip_pending')

    def test_complete_and_valid(self):
        good = self.synthetic('primary')
        bad_cases = [good[:-1],good+[good[0]]]
        for field, value in [('score',float('nan')),('score',float('inf')),('score',True),('score',1.01),
                             ('verified',False),('error','timeout'),('seed',26110110),('variant','R1')]:
            bad = copy.deepcopy(good)
            bad[0][field] = value
            bad_cases.append(bad)
        for rows in bad_cases:
            with self.assertRaises(ValueError):
                evaluate(rows,self.cards,'primary')

    def test_no_effect_and_zero_se(self):
        for delta in (0,.1,-.1):
            rows = self.synthetic('primary')
            for r in rows:
                r['score'] = .5+(delta if r['variant']=='R0' else 0)
            self.assertEqual(evaluate(rows,self.cards,'primary')['status'],'not_passed')

    def test_opponent_harm_stops(self):
        rows = self.synthetic('extra')
        for r in rows:
            if r['opponent']=='BenchMark' and r['variant']=='R0':
                r['score']=.3
        result = evaluate(rows,self.cards,'extra')
        self.assertEqual(result['status'],'not_passed')
        self.assertIn('BenchMark_nonnegative',result['failed_checks'])

    def test_failed_heldout_cannot_adopt(self):
        primary = evaluate(self.synthetic('primary'),self.cards,'primary')
        rows = self.synthetic('extra')
        for r in rows:
            if r['opponent'] in ('A25','B26') and r['variant']=='R0':
                r['score']=.4
        extra = evaluate(rows,self.cards,'extra')
        self.assertEqual(decision(primary,extra),'stop_extra_not_passed')

    def test_positive_but_below_two_se_stops(self):
        rows = self.synthetic('primary')
        for r in rows:
            if r['variant']=='R0':
                r['score']=.5+.01+(.3 if r['seed']%2 else -.3)
        gate = evaluate(rows,self.cards,'primary')
        self.assertGreater(gate['estimates']['mixture']['mean'],0)
        self.assertEqual(gate['status'],'not_passed')

    def test_color_harm_stops_even_when_mixture_improves(self):
        rows = self.synthetic('primary')
        for r in rows:
            if r['opponent']=='H4' and r['variant']=='R0':
                r['score']=.35 if r['color']=='Red' else .85+.001*(r['seed']%3)
        result = evaluate(rows,self.cards,'primary')
        self.assertTrue(result['checks']['mixture_positive_two_se'])
        self.assertIn('H4/Red_no_negative_two_se',result['failed_checks'])

    def test_budget(self):
        budget = build.read(build.HERE/'budget_report.json')
        self.assertEqual(len(budget['measured_conditions']),20)
        self.assertEqual(budget['baseline_retained_raw_and_zips_bytes'],927335767)
        for scenario in budget['scenarios']:
            self.assertTrue(scenario['fits_time'])
            self.assertTrue(scenario['fits_output'])
        self.assertLess(budget['max_notebook_reservation_seconds'],8*3600)


if __name__ == '__main__':
    result = unittest.main(exit=False)
    if result.result.wasSuccessful():
        build.save('verification.json',dict(status='passed',tests=result.result.testsRun,
            local_model_loads=0,api_posts=0,native_runs=0,manifest_sha256=build.sha(build.HERE/'manifest.json')))
    else:
        raise SystemExit(1)
