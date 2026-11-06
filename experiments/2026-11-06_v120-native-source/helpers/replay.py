"""新processで同じ入力・全RNG・両チーム呼出順を通常/計測で再生し原票と厳密比較。"""
import base64,hashlib,importlib,json,os,pickle,sys
from pathlib import Path
from codec import pack,unpack,digest,rng,restore_rng,rows
from measurement import plain,measured,install_forward

def replay(path):
 assert sys.platform=='linux' and sys.version_info[:2]==(3,10)
 os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:4])
 import torch
 torch.set_num_threads(1)
 header=next(rows(path));assert header['kind']=='header' and header['combined_team_call_order']
 observation_space,action_space=pickle.loads(base64.b64decode(header['spaces'],validate=True))
 cache={};modules={v['module']:importlib.import_module(v['module']) for v in header['factories']}
 for module in modules.values():install_forward(module,cache)
 proofs=[]
 for mode in ('normal','measured'):
  policies={v['module']:modules[v['module']].getUserPolicy(v['args']) for v in header['factories']}
  for p in policies.values():
   assert p.model is None
   before=digest(rng());p.reset();assert p.hidden=={} and p.model is None and digest(rng())==before and p._static_mask_scope.evidence()['restored']
  restore_rng(header['initial_rng']);count=0;cold={name:0 for name in policies};all_output=hashlib.sha256()
  it=iter(rows(path));next(it)
  for row in it:
   if row['kind']=='external_rng':restore_rng(row['state']);continue
   assert row['kind']=='step';p=policies[row['module']];args=unpack(row['input']);agent=args[4]
   assert row['rng_before']==digest(rng()) and row['hidden_before']==digest(pack(p.hidden)) and row['cold']==(p.model is None)
   cache.pop('nn',None)
   action=(measured if mode=='measured' else plain)(p,type(p).step,tuple(args)+(observation_space[agent],action_space[agent]))
   assert pack(action)==row['action'],'action changed'
   assert digest(rng())==row['rng_after'],'RNG changed'
   assert digest(pack(p.hidden))==row['hidden_after'],'hidden changed'
   assert cache.get('nn')==row['nn'],'NN outputs changed'
   assert p._static_mask_scope.evidence()==row['mask'],'StaticMask scope/counters changed'
   all_output.update(digest(dict(action=pack(action),nn=cache.get('nn'),hidden=pack(p.hidden),rng=rng())).encode())
   cold[row['module']]+=row['cold'];count+=1
  assert count>0 and all(n==1 for n in cold.values())
  # warmモデルのresetも両方式で同じ：hiddenを消去し、モデルとRNGを保存する。
  for p in policies.values():
   model=p.model;before=digest(rng());p.reset()
   assert p.hidden=={} and p.model is model and digest(rng())==before and p._static_mask_scope.evidence()['restored']
  proofs.append(dict(mode=mode,calls=count,cold_calls=cold,output_sha256=all_output.hexdigest(),warm_reset_checked=True))
 assert proofs[0]['output_sha256']==proofs[1]['output_sha256']
 return dict(status='passed',input_sha256=hashlib.sha256(Path(path).read_bytes()).hexdigest(),proofs=proofs,exact_actions_NN_hidden_RNG=True,combined_both_teams_order=True,lazy_model_and_reset_checked=True,performance_samples_added=0)

if __name__=='__main__':
 from runtime import save
 save(Path(sys.argv[2]),replay(sys.argv[1]))
