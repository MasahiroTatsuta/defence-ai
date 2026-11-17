"""観測値の記録のみ。Simulator/Agent/native accessorへ照会しない。"""
from codec import pack,digest,rng
import math

def record_switch(cache,module,gate,delta,enemy_count,missile_count,previous_fire,head_widths=None,head_valid=None):
 assert len(gate)==3 and all(math.isfinite(x) and 0<=x<=1 for x in gate) and abs(sum(gate)-1)<1e-5
 assert delta and all(math.isfinite(x) and abs(x)<=.25+1e-7 for x in delta)
 missile_state='unavailable' if missile_count is None else str(missile_count>0)
 key=f'{module}|enemy_tracks={enemy_count}|enemy_missile_observed={missile_state}|previous_fire_command={bool(previous_fire)}'
 rows=cache.setdefault('switch_context_summary',{})
 row=rows.setdefault(key,dict(calls=0,gate_sum=[0.,0.,0.],gate_argmax_counts=[0,0,0],mean_absolute_delta_sum=0.,max_absolute_delta=0.,observer_RNG_checks=0))
 row['calls']+=1;row['observer_RNG_checks']+=1
 for i,x in enumerate(gate):row['gate_sum'][i]+=x
 row['gate_argmax_counts'][max(range(3),key=gate.__getitem__)]+=1
 row['mean_absolute_delta_sum']+=sum(abs(x) for x in delta)/len(delta)
 row['max_absolute_delta']=max(row['max_absolute_delta'],max(abs(x) for x in delta))
 if head_widths is not None:
  assert sum(head_widths.values())==len(delta)
  offset=0
  for name,width in head_widths.items():
   values=delta[offset:offset+width];offset+=width
   heads=row.setdefault('head_absolute_delta_sum',{});heads[name]=heads.get(name,0.)+sum(abs(x) for x in values)/width
   valid=[x for x,allowed in zip(values,head_valid[name]) if allowed] if head_valid is not None else values
   assert valid
   center=sum(valid)/len(valid)
   centered=row.setdefault('head_centered_absolute_delta_sum',{});centered[name]=centered.get(name,0.)+sum(abs(x-center) for x in valid)/len(valid)
   ranges=row.setdefault('head_delta_range_max',{});ranges[name]=max(ranges.get(name,0.),max(valid)-min(valid))

def plain(policy,original,args):return original(policy,*args)

def measured(policy,original,args):
 action=plain(policy,original,args)
 # step後の既存Python状態の読み取りだけ。追加NN forward・samplingはしない。
 observe(policy,action)
 return action

def observe(policy,action):
 before=digest(rng())
 evidence=dict(action=pack(action),hidden=pack(policy.hidden),model_is_none=policy.model is None,
               mask=policy._static_mask_scope.evidence())
 assert evidence['mask']['restored'] and digest(rng())==before
 return evidence

def install_forward(module,cache):
 from importlib import import_module
 cls=(import_module(module.__name__+'.residual_model').SwitchResidualModel if getattr(module,'RESIDUAL_MODEL',False) else import_module(module.__name__+'.R8ContestTorchNNSampleForHandyRL').R8ContestTorchNNSampleForHandyRL)
 original=cls.forward
 def forward(self,*args,**kwargs):
  output=original(self,*args,**kwargs)
  import torch
  logits=output['policy'];assert not bool(torch.isnan(logits).any()) and bool(torch.isfinite(logits).any())
  def health(v):
   if isinstance(v,dict):
    for x in v.values():health(x)
   elif isinstance(v,(tuple,list)):
    for x in v:health(x)
   elif hasattr(v,'detach'):assert bool(torch.isfinite(v).all())
  health(output.get('hidden'));cache['nn']=pack(output)
  diagnostic=getattr(self,'last_diagnostics',None)
  if diagnostic is not None and bool(diagnostic['alive'].all()):
   before=digest(rng());obs=args[0] if args else kwargs['obs'];masks=obs['observation_mask']
   record_switch(cache,module.__name__,diagnostic['gate'].reshape(-1).tolist(),diagnostic['delta'].reshape(-1).tolist(),
                 int(masks['enemy'].eq(1).sum()),int(masks['enemy_missile'].eq(1).sum()) if 'enemy_missile' in masks else None,bool(obs['parent'][:,0,4:9].sum()>0),
                 {key:self.slices[key][1]-self.slices[key][0] for key in ('turn','pitch','shotInterval','shotThreshold')},
                 {key:torch.isfinite(logits[:,self.slices[key][0]:self.slices[key][1]]).reshape(-1).tolist() for key in ('turn','pitch','shotInterval','shotThreshold')})
   assert digest(rng())==before,'switch diagnostics changed RNG'
  return output
 cls.forward=forward
