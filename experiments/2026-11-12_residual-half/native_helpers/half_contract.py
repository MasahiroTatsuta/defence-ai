"""Kaggle-only fixed-weight proof: half delta, same base/hidden/RNG/masks/critics."""
import base64,copy,gzip,hashlib,importlib,json,pickle,sys
from pathlib import Path

def main(fixture_path,binding_path,output_path):
 assert sys.platform=='linux' and sys.version_info[:2]==(3,10)
 import numpy as np
 import torch
 from codec import unpack,digest,rng,save
 from ASRCAISim1.plugins.HandyRLUtility.util import map_r
 from ASRCAISim1.plugins.HandyRLUtility.distribution import getActionDistributionClass
 assert torch.__version__.split('+')[0]=='2.7.0' and not torch.cuda.is_available()
 torch.set_num_threads(1)
 binding=json.loads(Path(binding_path).read_text());fixture=json.loads(gzip.decompress(Path(fixture_path).read_bytes()))
 spaces,actions=pickle.loads(base64.b64decode(fixture['header']['spaces']));first=unpack(fixture['steps'][0]['input']);name=first[4]
 old_module=importlib.import_module('OriginalTrained.residual_model');new_module=importlib.import_module('SubmissionAgent.residual_model')
 assert old_module.LOGIT_BOUND==.5 and new_module.LOGIT_BOUND==.25
 config=json.loads(Path('SubmissionAgent/model_config.json').read_text())
 weights=torch.load('SubmissionAgent/model.pth',map_location='cpu',weights_only=True)
 original_weights=torch.load('OriginalTrained/model.pth',map_location='cpu',weights_only=True)
 base_weights=torch.load('BaseR0/model.pth',map_location='cpu',weights_only=True)
 assert len(weights)==339 and len(base_weights)==315
 assert all(bool(torch.isfinite(v).all()) and torch.equal(v,original_weights[k]) for k,v in weights.items())
 assert all(torch.equal(weights['base.'+k],v) for k,v in base_weights.items())
 assert hashlib.sha256(Path('SubmissionAgent/model.pth').read_bytes()).hexdigest()==binding['model_sha256']
 constructors=[]
 for cls in (old_module.SwitchResidualModel,new_module.SwitchResidualModel):
  torch.manual_seed(20261112);before=torch.get_rng_state().clone()
  model=cls(spaces[name],actions[name],getActionDistributionClass(actions[name]),copy.deepcopy(config))
  constructors.append((model,torch.get_rng_state().clone()))
 assert torch.equal(constructors[0][1],constructors[1][1])
 old,new=[x[0] for x in constructors]
 for model in (old,new):model.load_state_dict(weights,strict=True);model.eval()
 def equal(a,b):
  if isinstance(a,dict):
   assert set(a)==set(b)
   for k in a:equal(a[k],b[k])
  elif isinstance(a,(list,tuple)):
   assert type(a) is type(b) and len(a)==len(b)
   for x,y in zip(a,b):equal(x,y)
  elif a is None:assert b is None
  else:assert a.dtype==b.dtype and a.shape==b.shape and torch.equal(a,b)
 def batch(x):return map_r(x,lambda v:torch.as_tensor(np.array(v)).contiguous().unsqueeze(0) if v is not None else None)
 memories={};count=changed=0;largest=0.
 with torch.no_grad():
  for row in fixture['steps']:
   args=unpack(row['input'])
   if args[2]:continue
   obs=batch(args[0]);hidden=memories.get(args[4],batch(old.init_hidden()));before=digest(rng())
   reference=old.base(obs,hidden);a=old(obs,hidden);b=new(obs,hidden)
   assert digest(rng())==before
   equal(old.context(obs,reference),new.context(obs,reference))
   equal(b['hidden'],reference['hidden']);equal(a['hidden'],b['hidden'])
   for key in old.critic_keys:equal(a[key],b[key])
   equal(old.last_diagnostics['gate'],new.last_diagnostics['gate'])
   equal(old.last_diagnostics['delta']*.5,new.last_diagnostics['delta'])
   expected=reference['policy'].clone();offset=0
   for key in ('turn','pitch','shotInterval','shotThreshold'):
    lo,hi=new.slices[key];width=hi-lo;raw=reference['policy'][:,lo:hi]
    expected[:,lo:hi]=torch.where(torch.isfinite(raw),raw+new.last_diagnostics['delta'][:,offset:offset+width],raw);offset+=width
   equal(expected,b['policy']);lo,hi=new.slices['target'];equal(b['policy'][:,lo:hi],reference['policy'][:,lo:hi])
   assert torch.equal(torch.isneginf(b['policy']),torch.isneginf(reference['policy']))
   largest=max(largest,float(new.last_diagnostics['delta'].abs().max()));assert largest<=.25
   changed+=int(not torch.equal(a['policy'],b['policy']));count+=1;memories[args[4]]=b['hidden']
 assert count and changed
 for model in (old,new):
  equal(model.state_dict(),weights);assert all(p.grad is None for p in model.parameters())
 out=Path(output_path);out.parent.mkdir(parents=True,exist_ok=True)
 save(out,dict(status='passed',observations=count,observations_with_changed_logits=changed,max_absolute_delta=largest,
  tensor_count=339,base_tensor_count=315,weight_sha256=binding['model_sha256'],fixture_sha256=hashlib.sha256(Path(fixture_path).read_bytes()).hexdigest(),
  exact_delta_half=True,gate_and_context_identical=True,base315_unchanged=True,all339_unchanged=True,
  hidden_target_masks_critics_identical=True,constructor_RNG_identical=True,inference_RNG_unchanged=True,strict_CPU_load=True,
  new_training=0,new_matches=0,performance_samples_added=0))
 print('OUT fixed339 half-residual CPU contract passed',flush=True)

if __name__=='__main__':main(*sys.argv[1:])
