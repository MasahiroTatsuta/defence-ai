"""Statistical acceptance, phase identity and canonical ZIP guards; no ML/network."""
import copy,hashlib,io,json
from pathlib import Path
import sys,unittest,zipfile
from unittest.mock import patch

SCOPE=Path(__file__).resolve().parents[1]/'experiments/2026-11-11_context-residual'
sys.path.insert(0,str(SCOPE))
import comparison_statistics as stats
from canonical_package import make

class ComparisonTests(unittest.TestCase):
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

if __name__=='__main__':unittest.main()
