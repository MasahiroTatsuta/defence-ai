"""観測値の記録のみ。Simulator/Agent/native accessorへ照会しない。"""
from codec import pack,digest,rng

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
  return output
 cls.forward=forward
