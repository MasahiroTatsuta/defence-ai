"""高額な実測・採否へ進む前の設計回帰。合成得点は実性能に加算しない。"""
from collections import Counter,defaultdict
import ast
import copy
import csv
import hashlib
import json
import math
from pathlib import Path
import sys
import unittest
from evaluate import estimate,positive,student_upper,evaluate,final_decision

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def read(name):return json.loads((HERE/name).read_bytes())


def cards():
    result=list(csv.DictReader((HERE/'cards.csv').open()))
    for row in result:
        row['seed']=int(row['seed']);row['position']=int(row['position'])
    return result


def fixture(route='R',phase='exploration',stage='main',anchor_bad=False):
    expected=[r for r in cards() if (r['route'],r['phase'],r['stage'])==(route,phase,stage)]
    all_seeds=sorted({r['seed'] for r in expected});rows=[]
    for card in expected:
        jitter=.02 if all_seeds.index(card['seed'])%2 else -.02
        score={'F':.4,'Rcap':.6+jitter,'Ctrain':.4,'Pmix':.6+jitter}[card['variant']]
        if anchor_bad and card['variant']=='F':score=.8
        rows.append(dict(card,score=score,verified=True,error=None))
    return rows


class Tests(unittest.TestCase):
    def test_fixed_counts_and_gate_stages(self):
        source=cards();self.assertEqual(len(source),1300)
        self.assertEqual(Counter(r['route'] for r in source),{'R':520,'P':780})
        self.assertEqual(Counter((r['route'],r['phase'],r['stage']) for r in source),
            {('R','exploration','main'):80,('R','exploration','guard'):80,('R','confirmation','main'):200,('R','confirmation','guard'):160,
             ('P','exploration','main'):120,('P','exploration','guard'):120,('P','confirmation','main'):300,('P','confirmation','guard'):240})

    def test_jobs_preserve_whole_blocks_and_first_gate(self):
        jobs=read('jobs.json');seen=[];stages=defaultdict(list)
        for job in jobs:
            flat=[c for group in job['groups'] for c in group];self.assertLessEqual(len(flat),12)
            for group in job['groups']:
                self.assertEqual([r['position'] for r in group],list(range(1,len(group)+1)))
                self.assertEqual(len({r['pair_id'] for r in group}),1)
                self.assertEqual(len({r['variant'] for r in group}),len(group))
            seen += [c['card_id'] for c in flat];stages[job['route'],job['phase'],job['stage']].append(job)
        self.assertEqual(Counter(seen),Counter(r['card_id'] for r in cards()))
        for stage in stages.values():
            self.assertTrue(stage[0]['first_full_recovery_gate']);self.assertEqual(len(stage[0]['groups']),1)
            self.assertFalse(any(j['first_full_recovery_gate'] for j in stage[1:]))

    def test_order_balance_per_condition(self):
        ranks=defaultdict(Counter)
        for row in cards():ranks[row['route'],row['phase'],row['stage'],row['opponent'],row['color'],row['variant']][row['position']]+=1
        for key,count in ranks.items():
            values=[count[i] for i in range(1,3 if key[0]=='R' else 4)]
            self.assertLessEqual(max(values)-min(values),1)

    def test_no_known_seed_collision_and_no_old_loss_reuse(self):
        ledger=read('seed_ledger.json');self.assertEqual(ledger['overlap'],[]);self.assertEqual(ledger['range_overlap'],[])
        groups=[set(values) for route in ledger['cpu'].values() for values in route.values()]
        for i,group in enumerate(groups):
            for other in groups[i+1:]:self.assertFalse(group&other)
        self.assertFalse(set(r['seed'] for r in cards())&set(range(26110140,26110191)))
        self.assertTrue(ledger['unknown_random_training_history_not_guaranteed'])

    def test_single_threshold_entry_and_all_other_member_hashes(self):
        binding=read('arm_bindings.json');base=binding['frozen_R0']['members'];variant=binding['Rcap']['expected_members_sha256']
        self.assertEqual({n for n in base if base[n]!=variant[n]},{'agent_config.json','config.json'})
        for patch in binding['Rcap']['changes'].values():
            self.assertEqual((patch['json_pointer'],patch['old'],patch['new']),('/shotThresholdTable/5',.5,1.))
            self.assertEqual(patch['cardinality_before'],patch['cardinality_after'])
        self.assertEqual(binding['Rcap']['weight_sha256'],base['model.pth'])

    def test_training_opponent_factor_not_reward_or_range_and_color_balanced(self):
        p=read('arm_bindings.json')['P'];self.assertEqual(p['shared_old_threshold_table'],[0.,.1,.2,.3,.4,.5])
        self.assertEqual(Counter(p['opponents_control_cycle']),{'H4':4,'C0':4})
        self.assertEqual(Counter(p['opponents_treatment_cycle']),{'H4':2,'C0':2,'A25':4})
        for key in ('opponents_control_cycle','opponents_treatment_cycle'):
            counts=defaultdict(Counter)
            for opponent,color in zip(p[key],p['color_cycle']):counts[opponent][color]+=1
            for count in counts.values():self.assertEqual(count['Red'],count['Blue'])
        self.assertEqual(p['seconds_per_arm'],10800);self.assertEqual(p['never_train_against'],['B26','BenchMark'])

    def test_student_survival_against_two_closed_forms(self):
        for t in [0.,.1,1.,2.,10.,100.]:
            self.assertAlmostEqual(student_upper(t,1),.5-math.atan(t)/math.pi,places=11)
            self.assertAlmostEqual(student_upper(t,2),.5-t/(2*math.sqrt(t*t+2)),places=11)
            self.assertAlmostEqual(student_upper(-t,7),1-student_upper(t,7),places=12)

    def test_zero_se_no_adoption_and_student_extra_threshold(self):
        self.assertFalse(positive(estimate([.1]*20)))
        self.assertFalse(positive(dict(mean=.21,se=.1,p_one_sided_student=.04)))
        self.assertTrue(positive(dict(mean=.3,se=.1,p_one_sided_student=.01)))

    def test_all_planned_gates_pass_on_synthetic_only(self):
        for route in ('R','P'):
            reports=[]
            for phase in ('exploration','confirmation'):
                for stage in ('main','guard'):
                    report=evaluate(fixture(route,phase,stage),cards(),route,phase,stage)
                    self.assertEqual(report['status'],'passed');reports.append(report)
            self.assertEqual(final_decision(reports,route),'statistical_candidate_only_native_audit_and_final_zip_pending')

    def test_missing_duplicate_nan_error_and_identity_rejected(self):
        rows=fixture()
        for changed in [rows[:-1],rows+[rows[0]]]:
            with self.assertRaises(ValueError):evaluate(changed,cards(),'R','exploration','main')
        for key,value in [('score',float('nan')),('score',True),('verified',False),('error','timeout'),('seed',-1),('position',99)]:
            changed=copy.deepcopy(rows);changed[0][key]=value
            with self.assertRaises(ValueError):evaluate(changed,cards(),'R','exploration','main')

    def test_P_cannot_win_only_against_degraded_training_control(self):
        result=evaluate(fixture('P',anchor_bad=True),cards(),'P','exploration','main')
        self.assertTrue(result['checks']['Pmix-Ctrain/primary_2SE_and_one_sided_p025'])
        self.assertFalse(result['checks']['Pmix-F/primary_2SE_and_one_sided_p025'])
        self.assertEqual(result['status'],'not_passed')

    def test_seed_is_statistic_unit_and_color_loss_is_protected(self):
        report=evaluate(fixture(),cards(),'R','exploration','main')
        self.assertEqual(report['estimates']['Rcap-F/mixture']['n'],20)
        rows=fixture(stage='guard')
        for row in rows:
            if row['variant']=='Rcap' and row['color']=='Blue':row['score']=.2
        report=evaluate(rows,cards(),'R','exploration','guard')
        self.assertEqual(report['status'],'not_passed')
        self.assertTrue(any('Blue/no_negative_2SE' in key for key in report['failed_checks']))

    def test_no_exploration_only_adoption(self):
        report=evaluate(fixture(),cards(),'R','exploration','main')
        with self.assertRaises(ValueError):final_decision([report],'R')

    def test_budget_is_forecast_and_P_or_combined_not_released(self):
        b=read('budget_report.json');self.assertEqual(b['old_match_count'],840)
        self.assertEqual(b['compression_sample_count'],20)
        self.assertTrue(b['recommended_scenarios']['R']['fits_output'])
        self.assertFalse(b['recommended_scenarios']['P']['fits_output'])
        self.assertFalse(b['combined_routes_fits']);self.assertTrue(b['compression_native_implementation_and_neutrality_not_verified'])

    def test_sources_bound_syntax_and_no_ML(self):
        manifest=read('manifest.json')['files_sha256']
        self.assertEqual(set(manifest),{p.name for p in HERE.iterdir() if p.is_file() and p.name not in ('manifest.json','verification.json')})
        for name,pin in manifest.items():self.assertEqual(hashlib.sha256((HERE/name).read_bytes()).hexdigest(),pin,name)
        for path in HERE.glob('*.py'):ast.parse(path.read_text(),feature_version=(3,10))
        self.assertFalse(any(m.split('.')[0] in ('numpy','torch','ray','ASRCAISim1') for m in sys.modules))


if __name__=='__main__':
    outcome=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(Tests))
    result=dict(status='passed' if outcome.wasSuccessful() else 'failed',tests=outcome.testsRun,errors=len(outcome.errors),failures=len(outcome.failures),
        design_manifest_sha256=hashlib.sha256((HERE/'manifest.json').read_bytes()).hexdigest(),native_matches=0,new_training_runs=0,api_posts=0,local_ml_ray_runs=0,synthetic_scores_not_performance=True)
    (HERE/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    sys.exit(0 if outcome.wasSuccessful() else 1)
