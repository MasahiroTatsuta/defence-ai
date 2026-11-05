"""設計の採否・欠損拒否・独立追試・多重候補選抜を合成原票で確認。実対戦なし。"""
import copy,hashlib,json,math,unittest
from pathlib import Path
from selection_gate import evaluate_phase,holm
from student_math import student_upper
from verify_design import verify
HERE=Path(__file__).resolve().parent
CARDS=json.loads((HERE/'cards.json').read_bytes())

def rows(phase,best='Ctrain',equal=False,harm=False):
 selected=[c for c in CARDS if c['phase']==phase];seeds=sorted({c['seed'] for c in selected});out=[]
 base={'R0':.4,'Ctrain':.55,'Pmix':.55};base[best]=.9
 scale={'R0':.02,'Ctrain':.03,'Pmix':.04}
 for c in selected:
  t=math.sin((seeds.index(c['seed'])+1)*.71)+(0 if c['color']=='Red' else .12)
  score=.5 if equal else base[c['variant']]+scale[c['variant']]*t
  if harm and c['variant']==best:score+=-.6 if c['color']=='Red' else .6
  out.append(dict(c,score=score,verified=True,error=None,score_contract='official_v120_raw_S_no_clipping',raw_result_sha256=hashlib.sha256(c['card_id'].encode()).hexdigest()))
 return out

class DesignTests(unittest.TestCase):
 def test_whole_budget_and_schedule(self):
  result=verify();self.assertEqual(result['cards'],829);self.assertLessEqual(result['with_retry_and_extra_buffer_hours'],192)
 def test_Student_known_Cauchy_and_symmetry(self):
  for t in [-2.,0.,1.,5.]:self.assertAlmostEqual(student_upper(t,1),.5-math.atan(t)/math.pi,places=12)
 def test_two_candidates_002_do_not_pass_family_gate(self):
  decision,path=holm({'Ctrain':.02,'Pmix':.02});self.assertFalse(any(decision.values()));self.assertEqual(path[0]['threshold'],.0125)
 def test_Ctrain_can_be_preselected(self):
  r=evaluate_phase(rows('exploration','Ctrain'),CARDS,'exploration');self.assertEqual(r['selected_for_independent_confirmation'],'Ctrain')
 def test_Pmix_can_be_preselected(self):
  r=evaluate_phase(rows('exploration','Pmix'),CARDS,'exploration');self.assertEqual(r['selected_for_independent_confirmation'],'Pmix')
 def test_equal_or_zero_SE_keeps_R0(self):
  r=evaluate_phase(rows('exploration',equal=True),CARDS,'exploration');self.assertEqual(r['decision'],'keep_R0')
 def test_color_harm_stops_positive_average(self):
  r=evaluate_phase(rows('exploration',harm=True),CARDS,'exploration');self.assertEqual(r['decision'],'keep_R0');self.assertTrue(any(x['negative_2SE'] for x in r['route_reports']['Ctrain']['color_safety'].values()))
 def test_missing_duplicate_and_error_rejected(self):
  r=rows('exploration')
  for bad in [r[:-1],r+[r[0]], [dict(r[0],score=float('nan'))]+r[1:], [dict(r[0],error='failed')]+r[1:]]:
   with self.assertRaises(ValueError):evaluate_phase(bad,CARDS,'exploration')
 def test_confirmation_needs_locked_candidate_and_never_switches(self):
  r=rows('confirmation','Pmix')
  with self.assertRaises(ValueError):evaluate_phase(r,CARDS,'confirmation')
  self.assertEqual(evaluate_phase(r,CARDS,'confirmation',selected='Ctrain')['decision'],'keep_R0')
  self.assertEqual(evaluate_phase(r,CARDS,'confirmation',selected='Pmix')['decision'],'candidate_pending_actual_ZIP7')
 def test_disjoint_phase_rows_cannot_be_pooled(self):
  with self.assertRaises(ValueError):evaluate_phase(rows('exploration')+rows('confirmation'),CARDS,'confirmation',selected='Ctrain')

if __name__=='__main__':unittest.main()
