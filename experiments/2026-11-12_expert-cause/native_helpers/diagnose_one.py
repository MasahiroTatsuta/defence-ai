"""Kaggle CPU: exact archived Policy replay plus bounded, RNG-neutral mechanism probes."""
import hashlib,json,lzma,math,os,sys
from pathlib import Path

def main():
 assert sys.platform=='linux' and sys.version_info[:2]==(3,10)
 import torch
 import torch.nn.functional as F
 import stage_replay
 from codec import digest,rng
 torch.set_num_threads(1);assert torch.__version__.split('+')[0]=='2.7.0' and not torch.cuda.is_available()
 path,config_path,dest=map(Path,sys.argv[1:]);cfg=json.loads(config_path.read_text());dest.mkdir(parents=True)
 states={}
 for item in cfg['weights']:
  p=Path(item['input_path']);assert hashlib.sha256(p.read_bytes()).hexdigest()==item['sha256']
  state=torch.load(p,map_location='cpu',weights_only=True);assert len(state)==339
  assert all(bool(torch.isfinite(v).all()) for v in state.values());states[item['label']]=state
 final=states['epoch_19'];initial=states['initial']
 assert all(torch.equal(s[k],initial[k]) for s in states.values() for k in initial if k.startswith('base.'))
 assert sum(k.startswith('base.') for k in initial)==315
 groups={};samples={'zero':0,'positive':0};first_model=[];probes=[]
 original_install=stage_replay.install_forward
 def adapter(state,x):
  h=F.linear(x,state['gate.0.weight'],state['gate.0.bias']).tanh()
  z=F.linear(h,state['gate.2.weight'],state['gate.2.bias']);g=z.softmax(-1)
  e=torch.stack([F.linear(F.linear(x,state[f'experts.{j}.0.weight'],state[f'experts.{j}.0.bias']).tanh(),state[f'experts.{j}.2.weight'],state[f'experts.{j}.2.bias']) for j in range(3)],dim=1)
  return h,z,g,e,.5*(e*g.unsqueeze(-1)).sum(1).tanh()
 def gate(state,x):return F.linear(F.linear(x,state['gate.0.weight'],state['gate.0.bias']).tanh(),state['gate.2.weight'],state['gate.2.bias']).softmax(-1)
 def install(module,cache):
  original_install(module,cache)
  if module.__name__!='SubmissionAgent':return
  from importlib import import_module
  model_module=import_module(module.__name__+'.residual_model');cls=model_module.SwitchResidualModel
  original_context=cls.context;original_forward=cls.forward
  def context(self,obs,base):
   x=original_context(self,obs,base);self._cause_data=(obs,base,x);return x
  cls.context=context
  def forward(self,*args,**kwargs):
   out=original_forward(self,*args,**kwargs)
   if not first_model:
    assert all(torch.equal(v,final[k]) for k,v in self.state_dict().items());first_model.append(self)
   if self is not first_model[0]:return out
   if not bool(self.last_diagnostics['alive'].all()):return out
   before=digest(rng());obs,base,x=self._cause_data;assert x.shape[0]==1
   track_count=int(obs['observation_mask']['enemy'].eq(1).sum());key='zero' if track_count==0 else 'positive'
   g=self.last_diagnostics['gate'].reshape(-1).tolist()
   total=groups.setdefault(key,dict(calls=0,gate_sum=[0.,0.,0.],entropy_sum=0.,gate3_over_99=0,RNG_checks=0))
   total['calls']+=1;total['RNG_checks']+=1
   for i,v in enumerate(g):total['gate_sum'][i]+=v
   total['entropy_sum']+=-sum(v*math.log(v) for v in g if v>0);total['gate3_over_99']+=g[2]>.99
   if total['calls'] in cfg['sample_positions'][key]:
    samples[key]+=1
    with torch.no_grad():
     blocks=[];parent=obs['parent'][:,0]
     blocks.append(('parent',torch.cat((parent[:,:4],parent[:,4:9].sum(-1,keepdim=True),parent[:,9:]),-1)))
     blocks.append(('common',obs['common'].reshape(1,-1)))
     for name in self.entity_names:blocks.append((name,model_module.pooled(obs[name],obs['observation_mask'][name])))
     if self.has_relative:
      v,m=obs['friend_enemy_relative'],obs['observation_mask']['friend_enemy_relative']
      blocks += [('self_enemy_relative',model_module.pooled(v[:,:1],m[:,:1])),('friend_enemy_relative',model_module.pooled(v[:,1:],m[:,1:]))]
     logits=base['policy'];a,b=self.slices['target'];canonical=torch.cat((logits[:,:a+1],torch.sort(logits[:,a+1:b],dim=-1).values,logits[:,b:]),-1)
     blocks.append(('frozen_policy',torch.where(torch.isfinite(canonical),canonical,0.)))
     blocks += [('frozen_'+name,base[name].detach()) for name in self.critic_keys]
     raw=torch.cat([v for _,v in blocks],-1);assert torch.equal(raw.tanh(),x)
     checkpoint={}
     for label,state in states.items():
      h,z,gates,experts,delta=adapter(state,x)
      checkpoint[label]=dict(gate=gates[0].tolist(),logits=z[0].tolist(),hidden_saturation=float((h.abs()>.99).float().mean()),mixture_saturation=float(((experts*gates.unsqueeze(-1)).sum(1).tanh().abs()>.99).float().mean()))
      if label=='epoch_19':
       assert torch.equal(gates,self.last_diagnostics['gate']) and torch.equal(delta,self.last_diagnostics['delta'])
       final_h,final_z,final_g,final_e,final_delta=h,z,gates,experts,delta
     interventions={};offset=0;saturation={}
     for name,v in blocks:
      width=v.shape[-1];ablate=x.clone();ablate[:,offset:offset+width]=0;offset+=width
      interventions[name]=gate(final,ablate)[0].tolist()
      saturation[name]=dict(dimensions=width,abs_raw_over_2=float((v.abs()>2).float().mean()),abs_tanh_over_99=float((v.tanh().abs()>.99).float().mean()),max_abs_raw=float(v.abs().max()))
     head_tv={};expert_difference={};offset=0
     variants={'uniform_gate':.5*final_e.mean(1).tanh(),'expert_1':.5*final_e[:,0].tanh(),'expert_2':.5*final_e[:,1].tanh(),'expert_3':.5*final_e[:,2].tanh()}
     for name in ('turn','pitch','shotInterval','shotThreshold'):
      a,b=self.slices[name];width=b-a;old=base['policy'][:,a:b];actual=out['policy'][:,a:b].softmax(-1);valid=torch.isfinite(old)
      head_tv[name]={}
      for mode,delta in variants.items():
       changed=torch.where(valid,old+delta[:,offset:offset+width],old).softmax(-1)
       head_tv[name][mode]=float((changed-actual).abs().sum()/2)
      pair={}
      for i,j in ((0,1),(0,2),(1,2)):
       difference=(variants[f'expert_{i+1}'][:,offset:offset+width]-variants[f'expert_{j+1}'][:,offset:offset+width])[valid]
       pair[f'{i+1}-{j+1}']=float((difference-difference.mean()).abs().mean())
      expert_difference[name]=pair;offset+=width
     # d delta_k / d E_jk = .5*(1-tanh(m_k)^2)*g_j.
     # This is the network Jacobian, not the unavailable historical RL gradient.
    with torch.inference_mode(False),torch.enable_grad():
     e=final_e.detach().clone().requires_grad_(True)
     z=final_z.detach().clone().requires_grad_(True);mix=(e*z.softmax(-1).unsqueeze(-1)).sum(1);delta=.5*mix.tanh()
     direction=torch.linspace(-1.,1.,delta.shape[-1]).reshape(1,-1)
     ge,gz=torch.autograd.grad((delta*direction).sum(),(e,z))
     q=.5*(1-mix.detach().tanh().square())*direction
     expected_e=q.unsqueeze(1)*final_g.unsqueeze(-1)
     expected_z=(q.unsqueeze(1)*final_g.unsqueeze(-1)*(final_e-mix.detach().unsqueeze(1))).sum(-1)
     assert torch.allclose(ge,expected_e,atol=1e-7,rtol=1e-5) and torch.allclose(gz,expected_z,atol=1e-7,rtol=1e-5)
    probes.append(dict(stratum=key,enemy_tracks=track_count,checkpoint=checkpoint,feature_saturation=saturation,gate_after_zeroing_context_group=interventions,
      gate_zero_context=gate(final,torch.zeros_like(x))[0].tolist(),gate_initial_output_bias=F.linear(final_h,final['gate.2.weight'],initial['gate.2.bias']).softmax(-1)[0].tolist(),
      gate_initial_output_layer=F.linear(final_h,initial['gate.2.weight'],initial['gate.2.bias']).softmax(-1)[0].tolist(),
      action_distribution_TV=head_tv,expert_centered_correction_difference=expert_difference,expert_directional_gradient_norm=ge.norm(dim=-1)[0].tolist(),gate_directional_gradient_norm=float(gz.norm()),analytic_Jacobian_verified=True))
   assert digest(rng())==before,'diagnostics changed policy RNG'
   return out
  cls.forward=forward
 stage_replay.install_forward=install
 replay=stage_replay.replay(path)
 assert replay['status']=='passed' and replay['proofs'][0]['output_sha256']==cfg['expected_output_sha256']
 assert all(groups.get(k,{'calls':0})['calls']==n and samples[k]==len(cfg['sample_positions'][k]) for k,n in cfg['expected_context_counts'].items())
 weight_stats={label:dict(output_bias=s['gate.2.bias'].tolist(),output_weight_row_norm=s['gate.2.weight'].norm(dim=1).tolist(),input_bias_norm=float(s['gate.0.bias'].norm()),initial_output_zero=all(bool((s[f'experts.{j}.2.weight']==0).all()) and bool((s[f'experts.{j}.2.bias']==0).all()) for j in range(3))) for label,s in states.items()}
 report=dict(status='exact_replay_and_mechanism_probes_passed',card=cfg['card'],groups=groups,sample_counts=samples,weight_stats=weight_stats,replay=replay,
  probes=len(probes),new_matches=0,new_training=0,historical_training_gradients_available=False,interventions_are_on_archived_inputs_not_outcome_estimates=True)
 (dest/'report.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
 with lzma.open(dest/'probes.jsonl.xz','wt') as f:
  for probe in probes:f.write(json.dumps(probe,allow_nan=False,separators=(',',':'))+'\n')

if __name__=='__main__':main()
