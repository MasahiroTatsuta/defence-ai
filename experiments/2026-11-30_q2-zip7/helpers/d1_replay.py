"""Source531のNN通常/計測を、全保存入力・両チーム順序から別processで再生。"""
import base64,hashlib,importlib,os,pickle,sys,time
from pathlib import Path
from codec import pack,unpack,digest,rng,restore_rng,save
from stage_io import rows
from measurement_context import plain,measured,install_forward

def replay(path):
 assert sys.platform=='linux' and sys.version_info[:2]==(3,10)
 os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:4])
 import torch
 torch.set_num_threads(1);started=time.monotonic()
 header=next(rows(path));assert header['kind']=='header' and header['combined_team_call_order']
 observation_space,action_space=pickle.loads(base64.b64decode(header['spaces'],validate=True))
 cache={};modules={v['module']:importlib.import_module(v['module']) for v in header['factories']}
 kinds={v['module']:v['neural'] for v in header['factories']}
 for name,module in modules.items():
  if kinds[name]:install_forward(module,cache)
 proofs=[]
 for mode in ('normal','measured'):
  cache['switch_context_summary']={}
  policies={v['module']:modules[v['module']].getUserPolicy(v['args']) for v in header['factories']}
  for name,p in policies.items():
   before=digest(rng());p.reset();assert digest(rng())==before
   if kinds[name]:assert p.model is None and p.hidden=={} and p._static_mask_scope.evidence()['restored']
  restore_rng(header['initial_rng']);count=0;cold={n:0 for n in policies};all_output=hashlib.sha256()
  it=iter(rows(path));next(it)
  for row in it:
   if row['kind']=='external_rng':restore_rng(row['state']);continue
   assert row['kind']=='step';name=row['module'];p=policies[name];neural=kinds[name];args=unpack(row['input']);agent=args[4]
   assert row['neural']==neural and row['rng_before']==digest(rng()) and row['hidden_before']==digest(pack(p.hidden if neural else None))
   assert row['cold']==(p.model is None if neural else False)
   cache.pop('nn',None);fn=measured if neural and mode=='measured' else plain
   action=fn(p,type(p).step,tuple(args)+(observation_space[agent],action_space[agent]))
   assert pack(action)==row['action'] and digest(rng())==row['rng_after']
   assert digest(pack(p.hidden if neural else None))==row['hidden_after'] and digest(cache.get('nn'))==row['nn_sha256']
   assert (p._static_mask_scope.evidence() if neural else None)==row['mask']
   all_output.update(digest(dict(action=pack(action),nn=cache.get('nn'),hidden=pack(p.hidden if neural else None),rng=rng())).encode())
   cold[name]+=row['cold'];count+=1
  assert count>0 and all(cold[n]==(1 if kinds[n] else 0) for n in policies)
  for name,p in policies.items():
   if kinds[name]:
    model=p.model;before=digest(rng());p.reset();assert p.hidden=={} and p.model is model and digest(rng())==before and p._static_mask_scope.evidence()['restored']
  proofs.append(dict(mode=mode,calls=count,cold_calls=cold,output_sha256=all_output.hexdigest(),switch_context_summary=cache['switch_context_summary']))
 assert proofs[0]['output_sha256']==proofs[1]['output_sha256']
 assert proofs[0]['switch_context_summary']==proofs[1]['switch_context_summary']
 return dict(status='passed',input_sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(),proofs=proofs,wall_seconds=time.monotonic()-started,
  exact_policy_actions_NN_hidden_RNG=True,combined_both_teams_order=True,lazy_model_and_reset_checked=True,
  rule_policy_replayed=True,rule_native_internal_Agent_not_replayed=True,performance_samples_added=0)

if __name__=='__main__':save(Path(sys.argv[2]),replay(sys.argv[1]))
