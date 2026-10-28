"""正常なmasked -infと、厳密に拒否すべき数値異常の区別。stdlibのみ。"""
import copy,math,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from kaggle_nb.fixed_batch_numeric import inspect_fixed_result

def inspect(v,allow_negative_inf=False):
 out=[]
 def walk(x,path):
  if isinstance(x,dict):
   for k,t in x.items():walk(t,path+'/'+str(k))
  elif isinstance(x,(tuple,list)):
   for k,t in enumerate(x):walk(t,path+'/'+str(k))
  elif isinstance(x,float) and not math.isfinite(x) and not (allow_negative_inf and x==-math.inf):
   out.append(dict(path=path,nan=int(math.isnan(x)),positive_inf=int(x==math.inf),negative_inf=int(x==-math.inf)))
 walk(v,'');return out

def result():return dict(predictions=[dict(policy=[0.,-math.inf],value=[.2],hidden=[.1])],losses=[1.],gradients=[.5],model_after=[.2])

class NumericTests(unittest.TestCase):
 def test_old_whole_result_rejects_legitimate_mask(self):self.assertTrue(inspect(result()))
 def test_policy_mask_allowed_only_in_its_scope(self):self.assertEqual(inspect_fixed_result(result(),inspect),[])
 def test_nan_and_positive_inf_policy_rejected(self):
  for value in (math.nan,math.inf):
   r=result();r['predictions'][0]['policy'][0]=value
   self.assertTrue(inspect_fixed_result(r,inspect))
 def test_prediction_other_heads_strict(self):
  for key in ('value','hidden'):
   r=result();r['predictions'][0][key]=[-math.inf]
   self.assertEqual(inspect_fixed_result(r,inspect)[0]['component'],'predictions/0/other')
 def test_all_other_results_strict(self):
  for key in ('losses','gradients','model_after','targets','parts','optimizer_after','rng_after','priorities'):
   for value in (math.nan,math.inf,-math.inf):
    r=result();r[key]=[value]
    self.assertEqual(inspect_fixed_result(r,inspect)[0]['component'],'nonpolicy_result')
 def test_no_mutation(self):
  r=result();before=copy.deepcopy(r);inspect_fixed_result(r,inspect);self.assertEqual(r,before)
 def test_missing_policy_or_prediction_rejected(self):
  for predictions in (None,[],[{}],[dict(policy=None)]):
   r=result();r['predictions']=predictions
   with self.assertRaises(ValueError):inspect_fixed_result(r,inspect)
 def test_budget_v2_preserves_training_and_checks(self):
  from kaggle_nb.o1_gpu_budget_v2 import plan,MAIN_COMPONENTS,MAIN_LEASE
  p=plan(1903.045);self.assertTrue(p['fits']);self.assertEqual(p['total_upper_bound_seconds'],28703.045)
  self.assertEqual(MAIN_COMPONENTS['setup'],900);self.assertEqual(MAIN_LEASE,24400)
  self.assertEqual(MAIN_LEASE-60-1300,2*11220+600)
  self.assertEqual(p['main_training_per_arm_seconds'],10800)

if __name__=='__main__':unittest.main()
