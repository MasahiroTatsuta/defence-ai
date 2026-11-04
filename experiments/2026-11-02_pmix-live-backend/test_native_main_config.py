"""本学習のseed・時間・報酬・完走等を緩めない。GPUは使わない。"""
import copy,json,zipfile
from pathlib import Path
from native_main_single import validate_config,validate_report
ROOT=Path(__file__).resolve().parents[2]
with zipfile.ZipFile(ROOT/'experiments/2026-11-02_pmix-gpu2-release/bundles/pmix_sources_input.zip') as z:
 for role in ('Ctrain','Pmix'):
  cfg=json.loads(z.read('main/'+role+'/config.json'));validate_config(cfg,role)
  for field,value in (('seed',27812001),('max_issued',2047)):
   bad=copy.deepcopy(cfg);bad['pool'][field]=value
   try:validate_config(bad,role);raise AssertionError('changed schedule accepted')
   except ValueError:pass
  bad=copy.deepcopy(cfg);bad['train_args']['Learner']['time_limit']=10799
  try:validate_config(bad,role);raise AssertionError('shortened duration accepted')
  except ValueError:pass
report={'normal_shutdown':True,'replay':{'untrainable_records':0},'issued_matches':16,'completed_matches':16,'optimizer_updates':1000,'epoch':3,'elapsed_seconds':10800,'gpu_uuid':'synthetic'};end={'normal_shutdown':True};validate_report(report,end)
for key,value in (('completed_matches',15),('optimizer_updates',999),('epoch',2),('elapsed_seconds',10799),('elapsed_seconds',float('nan'))):
 bad=dict(report,**{key:value})
 try:validate_report(bad,end);raise AssertionError('insufficient main work accepted')
 except ValueError:pass
print('main candidate: fixed seed/3h/16 matches/1000 updates/epoch3 and drain enforced')
