"""Statistical acceptance, phase identity and canonical ZIP guards; no ML/network."""
import copy,hashlib,io,json,tempfile
from contextlib import ExitStack
from pathlib import Path
import sys,unittest,zipfile
from unittest.mock import patch

SCOPE=Path(__file__).resolve().parents[1]/'experiments/2026-11-11_context-residual'
sys.path.insert(0,str(SCOPE))
import comparison_statistics as stats
import comparison_control as controller
from canonical_package import make
from feature_contract import training_export_config,actual_recipe_pristine

class ComparisonTests(unittest.TestCase):
    def test_equal_JSON_values_still_preserve_actual_feature_order(self):
        pristine=dict(critic=dict(value={'width':32},**{'return':{'width':32}}))
        training=dict(critic={'return':{'width':32},'value':{'width':32}})
        self.assertEqual(pristine,training)
        self.assertNotEqual(list(pristine['critic']),list(training['critic']))
        self.assertEqual(list(training_export_config(pristine,training)['critic']),['return','value'])
        self.assertEqual(list(actual_recipe_pristine(pristine,training)['critic']),['return','value'])
        with self.assertRaises(ValueError):training_export_config(pristine,dict(critic={'return':{'width':64},'value':{'width':32}}))
    def rows(self):
        plan=json.loads((SCOPE/'comparison_plan.json').read_text());rows=[]
        for j in plan['jobs']:
            if j['phase']!='exploration':continue
            for c in j['cards']:
                delta=.2+(.02 if c['seed']%2 else -.02)
                rows.append(dict(c,score=.5+(delta if c['variant']=='SwitchResidual' else 0),verified=True,error=None,
                                 score_contract='official_v120_raw_S_no_clipping',raw_result_sha256='a'*64))
        return plan,rows
    def evaluate(self,rows):
        old=stats.read
        with patch.object(stats,'read',side_effect=lambda p:dict(zip_sha256='test-candidate') if Path(p).name=='candidate_binding.json' else old(p)):
            return stats.evaluate(rows,'exploration')
    def test_positive_paired_seed_improvement_passes(self):
        _,rows=self.rows();r=self.evaluate(rows)
        self.assertTrue(r['passed']);self.assertEqual(r['seed_units'],20);self.assertEqual(r['rows'],160)
    def test_one_opponent_degradation_fails(self):
        _,rows=self.rows()
        for r in rows:
            if r['opponent']=='A25' and r['variant']=='SwitchResidual':r['score']=1-r['score']
        self.assertFalse(self.evaluate(rows)['passed'])
    def test_color_regression_fails_despite_positive_color_mean(self):
        _,rows=self.rows()
        for r in rows:
            if r['variant']=='SwitchResidual':r['score']=(.98 if r['color']=='Red' else .18)+(.01 if r['seed']%2 else -.01)
        r=self.evaluate(rows);self.assertFalse(r['passed']);self.assertTrue(r['color_safety']['B26/Blue']['negative_2SE'])
    def test_missing_duplicate_or_wrong_phase_rejected(self):
        _,rows=self.rows()
        for bad in (rows[:-1],rows[:-1]+[rows[0]], [dict(r,phase='confirmation') for r in rows]):
            with self.assertRaises(AssertionError):self.evaluate(bad)
    def test_failed_or_old_version_rows_rejected(self):
        _,rows=self.rows()
        for field,value in [('error','failed'),('verified',False),('score_contract','old_v110')]:
            bad=copy.deepcopy(rows);bad[0][field]=value
            with self.assertRaises(AssertionError):self.evaluate(bad)
    def test_package_canonical_and_flat(self):
        members={f'f{i}.py':bytes([i])*3 for i in range(14)}
        a=make(members);b=make(dict(reversed(list(members.items()))));self.assertEqual(a,b)
        with zipfile.ZipFile(io.BytesIO(a)) as z:self.assertEqual({n:z.read(n) for n in z.namelist()},members)
        unsafe=dict(members);unsafe['../escape']=unsafe.pop('f0.py')
        with self.assertRaises(AssertionError):make(unsafe)
    def test_scheduler_first_gate_three_slots_and_persistent_attempt_selection(self):
        with tempfile.TemporaryDirectory() as directory,ExitStack() as stack:
            root=Path(directory);runs=root/'comparison_runs';runs.mkdir()
            real_plan=json.loads((SCOPE/'comparison_plan.json').read_text())
            jobs=[j for j in real_plan['jobs'] if j['phase']=='resource'];completed=set();inflight=set();polls={}
            controller.save(root/'comparison_plan.json',dict(jobs=jobs))
            stack.enter_context(patch.object(controller,'HERE',root));stack.enter_context(patch.object(controller,'RUNS',runs))
            def post(job,serial):
                if job['requires']:self.assertIn('resource_001',completed)
                self.assertLess(len(inflight),3);inflight.add(job['id'])
                a=runs/(job['id']+f'_{serial:02d}')
                controller.save(a/'job.json',dict(job,serial=serial));controller.save(a/'job01/execution.json',dict(slug=job['id']))
                (a/'job01/post_once.lock').write_text('test')
                return a
            def get(url,*args):
                from urllib.parse import urlparse,parse_qs
                name=parse_qs(urlparse(url).query)['kernelSlug'][0];polls[name]=polls.get(name,0)+1
                return dict(status='complete' if polls[name]>=2 else 'running')
            def verify(a):
                j=controller.read(a/'job.json');inflight.remove(j['id']);completed.add(j['id'])
                return dict(status='all_raw_independently_verified',job_id=j['id'],inventory_sha256='a'*64,
                            verified_rows=[dict(card_id=c['card_id']) for c in j['cards']])
            for name,value in [('post',post),('get',get),('verify',verify),('fetch',lambda *a:None),('token',lambda:'TEST'),
                               ('follower',lambda *a:0),('stop_follower',lambda *a:None),('wants_retry',lambda *a:False)]:
                stack.enter_context(patch.object(controller,name,side_effect=value))
            stack.enter_context(patch.object(controller.time,'sleep'))
            reports,rows=controller.phase('resource');self.assertEqual(len(rows),20);self.assertFalse(inflight)
            # A completed duplicate is selected explicitly, then survives a restart
            # even though lexicographic traversal visits the original first.
            duplicate=runs/'resource_001_02';job=jobs[0]
            controller.save(duplicate/'job.json',dict(job,serial=2));controller.save(duplicate/'job01/execution.json',dict(slug='duplicate'))
            (duplicate/'job01/post_once.lock').write_text('test')
            controller.save(duplicate/'recovery_done.json',dict(reports[0],inventory_sha256='b'*64))
            controller.save(root/'comparison_accepted/resource_001.json',dict(attempt=str(duplicate),inventory_sha256='b'*64))
            replayed,_=controller.phase('resource');self.assertEqual(replayed[0]['inventory_sha256'],'b'*64)

if __name__=='__main__':unittest.main()
