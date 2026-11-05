"""Kaggle Python3.10専用。公式1戦を実ZIP/cold/固定seedで診断。"""
import json,os,random,resource,runpy,sys,time
from pathlib import Path

def main():
 assert sys.platform=='linux' and sys.version_info[:2]==(3,10)
 metrics=Path(sys.argv[1]);seed=int(sys.argv[2]);sys.argv=['validate.py']+sys.argv[3:]
 os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:4])
 import numpy as np
 import torch
 random.seed(seed);np.random.seed(seed);torch.manual_seed(seed);torch.set_num_threads(1)
 import src.fight as fight
 import src.validator as validator
 original_info=validator.make_match_info
 def fixed(*a,**k):
  info=original_info(*a,**k);info['seed']=seed;return info
 validator.make_match_info=fixed
 original=fight.wrap_get_action_from_obs;times={'Red':[],'Blue':[]};creation={'Red':0.,'Blue':0.}
 original_init=fight.Fight.__init__
 def init(self,*a,**k):
  original_init(self,*a,**k)
  for name,module in self.importedUserModules.items():
   get=module.getUserPolicy
   def policy(args,get=get,name=name):
    t=time.perf_counter();p=get(args)
    elapsed=time.perf_counter()-t
    matches=[team for team,info in self.match_config['teams'].items() if info['userModuleID']==name and info['args']['userModelID']==args['userModelID']]
    assert len(matches)==1;creation[matches[0]]+=elapsed;return p
   module.getUserPolicy=policy
 fight.Fight.__init__=init
 def measured(args,time_out):
  assert time_out==3.;t=time.perf_counter()
  try:return original(args,time_out)
  finally:times[args[-1]].append(time.perf_counter()-t)
 fight.wrap_get_action_from_obs=measured
 try:runpy.run_path('validate.py',run_name='__main__')
 finally:
  report=dict(distribution_version='1.2.0',seed=seed,python_version=list(sys.version_info[:3]),python_executable=sys.executable,
   peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,cpu_affinity=sorted(os.sched_getaffinity(0)),
   team_action_seconds=times,policy_creation_seconds=creation,creation_plus_first_action={c:creation[c]+v[0] if v else None for c,v in times.items()},includes_first_model_load=True,model_warmup=False)
  metrics.write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
if __name__=='__main__':main()
