"""公式Fightの入力と出力を記録。NN計測は検証済みSource531をそのまま呼ぶ。"""
import base64,json,os,pickle,random,resource,runpy,sys,time
from pathlib import Path
from codec import pack,digest,rng,save
from stage_io import Stream
from measurement_context import plain,measured,install_forward
from g1_probe import Probe
import importlib

def main():
 assert sys.platform=='linux' and sys.version_info[:2]==(3,10)
 dest=Path(sys.argv[1]);card=json.loads((dest/'card.json').read_text());sys.argv=['validate.py']+sys.argv[2:]
 os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:4])
 import numpy as np,torch
 torch.set_num_threads(1);random.seed(card['seed']);np.random.seed(card['seed']);torch.manual_seed(card['seed'])
 probe=Probe(dest,card['mode'])
 import src.fight as fight
 import src.validator as validator
 from ASRCAISim1.core import Fighter
 stream=Stream(dest/'calls.jsonl.xz',5*1024**2//2);cache={};factories=[];resets=[];times={'Red':[],'Blue':[]};creation={'Red':0.,'Blue':0.};header=False;wall=time.monotonic()
 original_info=validator.make_match_info
 def fixed(*a,**kw):
  info=original_info(*a,**kw);info['seed']=card['seed'];return info
 validator.make_match_info=fixed
 original_init=fight.Fight.__init__
 def init(self,*a,**kw):
  original_init(self,*a,**kw)
  for name,module in self.importedUserModules.items():
   if name=='SubmissionAgent' or (name=='OpponentAgent' and card['opponent']=='self'):
    probe.install(importlib.import_module(name+'.R8ContestPyAgentSample01'))
   neural=hasattr(module,'CpuPolicy')
   if neural:install_forward(module,cache)
   get=module.getUserPolicy
   def policy(args,get=get,name=name,neural=neural):
    t=time.perf_counter();p=get(args);elapsed=time.perf_counter()-t
    teams=[c for c,i in self.match_config['teams'].items() if i['userModuleID']==name and i['args']['userModelID']==args['userModelID']];assert len(teams)==1
    creation[teams[0]]+=elapsed;factories.append(dict(module=name,args=args,neural=neural))
    original_step=type(p).step;original_reset=type(p).reset
    def reset():
     before=digest(rng());original_reset(p)
     resets.append(dict(module=name,rng_unchanged=before==digest(rng()),cold=p.model is None if neural else False,hidden_empty=p.hidden=={} if neural else None))
    def step(*args):
     state=rng();before=digest(state)
     if before!=cache.get('last_rng',before):stream.write(dict(kind='external_rng',state=state,reason='RNG advanced outside recorded policy calls'))
     cold=p.model is None if neural else False;hidden_before=digest(pack(p.hidden if neural else None));cache.pop('nn',None)
     action=measured(p,original_step,args) if neural and card['mode']=='measured' else plain(p,original_step,args)
     stream.write(dict(kind='step',module=name,agent=args[4],neural=neural,input=pack(args[:5]),action=pack(action),rng_before=before,rng_after=digest(rng()),
       hidden_before=hidden_before,hidden_after=digest(pack(p.hidden if neural else None)),cold=cold,nn_sha256=digest(cache.get('nn')),mask=p._static_mask_scope.evidence() if neural else None))
     if neural:assert p._static_mask_scope.evidence()['restored']
     cache['last_rng']=digest(rng());return action
    p.reset=reset;p.step=step
    return p
   module.getUserPolicy=policy
  original_env_reset=self.env.reset
  def env_reset(*a,**kw):
   probe.manager=self.env.manager
   value=original_env_reset(*a,**kw);initial={}
   for ref in self.env.manager.getAssets(lambda a:isinstance(a,Fighter)):
    a=ref();initial[a.getFullName()]=dict(pos=list(a.motion.pos()),vel=list(a.motion.vel()))
   save(dest/'initial_physics.json',initial)
   save(dest/'initial_config.json',dict(manager=self.env.manager.getManagerConfig()(),factory=self.env.manager.getFactoryModelConfig(True)()))
   probe.register(self.env.manager)
   return value
  self.env.reset=env_reset
 fight.Fight.__init__=init
 original=fight.wrap_get_action_from_obs
 def wrapped(args,time_out):
  nonlocal header
  assert time_out==3.
  if not header:
   assert len(factories)==2 and len(resets)==2 and all(r['rng_unchanged'] for r in resets)
   assert all(r['cold'] and r['hidden_empty'] for r in resets if r['hidden_empty'] is not None)
   stream.write(dict(kind='header',factories=factories,resets=resets,initial_rng=rng(),spaces=base64.b64encode(pickle.dumps((args[5],args[6]),protocol=4)).decode(),combined_team_call_order=True,observation_encoding='full-packed-JSON-lzma-v1'));header=True
  t=time.perf_counter()
  try:return original(args,time_out)
  finally:times[args[-1]].append(time.perf_counter()-t)
 fight.wrap_get_action_from_obs=wrapped
 completed=False
 try:runpy.run_path('validate.py',run_name='__main__');completed=True
 finally:
  probe.close(dest)
  proof=stream.close();save(dest/'stream_manifest.json',dict(proof,completed=completed))
  save(dest/'metrics.json',dict(distribution_version='1.2.0',seed=card['seed'],python_version=list(sys.version_info[:3]),python_executable=sys.executable,
    peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,cpu_affinity=sorted(os.sched_getaffinity(0)),team_action_seconds=times,policy_creation_seconds=creation,
    creation_plus_first_action={c:creation[c]+v[0] if v else None for c,v in times.items()},includes_first_model_load=True,model_warmup=False,
    cpu_identity=Path('/proc/cpuinfo').read_text().split('\n\n')[0],stream_rows=proof['rows'],mode=card['mode'],case_wall_seconds=time.monotonic()-wall,
    switch_context_summary=cache.get('switch_context_summary',{})))

if __name__=='__main__':main()
