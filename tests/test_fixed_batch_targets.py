"""凍結compute_lossの実AST分岐で2/4/6 target呼出しと役割を照合。"""
import ast,sys,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from kaggle_nb.fixed_batch_targets import target_roles,validate_trace
FROZEN=ROOT/'experiments/2026-10-20_reward-r1-main-retry2/job01/recovered/files/reward_r1_main_retry2_20261020T035154Z/repo/handyrl/train.py'

def actual_calls(args):
 tree=ast.parse(FROZEN.read_text());f=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='compute_loss')
 loop=next(n for n in f.body if isinstance(n,ast.For) and isinstance(n.target,ast.Name) and n.target.id=='idx')
 nodes=[]
 for n in loop.body:
  if isinstance(n,ast.Assign) and any(isinstance(x,ast.Call) and isinstance(x.func,ast.Name) and x.func.id=='compute_target' for x in ast.walk(n)):nodes.append(n)
  elif isinstance(n,ast.If) and "policy_target" in ast.unparse(n.test):nodes.append(n)
  elif isinstance(n,ast.If) and "prio_target" in ast.unparse(n.test):
   nodes.append(ast.If(test=n.test,body=[ast.Pass()],orelse=n.orelse[:2]))
 calls=[]
 def compute(mode,kind):
  calls.append((mode,kind));return ('target/'+mode+'/'+kind,'adv/'+mode+'/'+kind)
 ns=dict(args=args,prio_target=args['replay_buffer_config']['priority_target'],value_args=('value',),return_args=('return',),
         targets={},advantages={},compute_target=compute)
 exec(compile(ast.fix_missing_locations(ast.Module(body=nodes,type_ignores=[])),'actual_target_branches','exec'),ns)
 return calls,ns['advantages']

class Targets(unittest.TestCase):
 def test_actual_branch_variants(self):
  for v,p,r in (('TD','TD','SAME'),('TD','UPGO','SAME'),('TD','UPGO','TD'),('TD','TD','UPGO')):
   args=dict(value_target=v,policy_target=p,replay_buffer_config=dict(priority_target=r))
   calls,adv=actual_calls(args);plan=validate_trace(calls,args,[c[0] for c in calls])
   self.assertEqual(len(calls),len(plan['roles']))
   self.assertEqual(calls[plan['actor_value_index']],(p,'value'))
   self.assertEqual(calls[plan['actor_return_index']],(p,'return'))
   self.assertEqual(plan['return_indices'],[i for i,c in enumerate(calls) if c[1]=='return'])
   self.assertEqual(adv['value'],'adv/'+p+'/value')
 def test_current_native_config_four_calls(self):
  a=dict(value_target='TD',policy_target='UPGO',replay_buffer_config=dict(priority_target='SAME'))
  p=target_roles(a);self.assertEqual(len(p['roles']),4);self.assertEqual(p['return_indices'],[1,3])
  with self.assertRaises(ValueError):validate_trace([1,2],a)
  with self.assertRaises(ValueError):validate_trace([1,2,3,4],a,['TD']*4)
 def test_priority_tail_is_not_actor(self):
  a=dict(value_target='TD',policy_target='UPGO',replay_buffer_config=dict(priority_target='TD'))
  calls,_=actual_calls(a);p=target_roles(a)
  self.assertNotEqual(calls[-2],calls[p['actor_value_index']])

if __name__=='__main__':unittest.main()
