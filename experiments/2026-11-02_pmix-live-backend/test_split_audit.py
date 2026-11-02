"""人工原票で4 archiveの束縛と欠損拒否を確認。"""
import hashlib,json,tempfile
from pathlib import Path
import split_audit as a

def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v))
a.verify_bundle=lambda *args:None
a.archive_audit=lambda root,spec:{'status':'synthetic_archive_checked'}
a.episode_audit=lambda roots:{'status':'synthetic_episodes','gpu_uuids':['u0','u1','u2','u3'],'main_release':False}
a.validate_report=lambda x:None
ref={'archive':{'sha256':'s'},'manifest_sha256':'m','files':{'reference_train.py':{'sha256':'o'},'repo/handyrl/train.py':{'sha256':'c'}}}
with tempfile.TemporaryDirectory() as d:
 jobs={}
 for i,label in enumerate(a.ARMS):
  root=Path(d)/label;out=root/'files/out';folder=out/'smoke'/label;folder.mkdir(parents=True);ck=folder/'checkpoint.pth';ck.write_bytes(b'x')
  arm={'status':'passed','completed_matches':4,'optimizer_updates':32,'strict_cpu_load':True,'checkpoint':str(ck.relative_to(out)),'checkpoint_sha256':hashlib.sha256(b'x').hexdigest()}
  write(out/'native_verification.json',{'status':'passed','mode':'smoke','arms':{label:arm}});write(folder/'arm_report.json',{'gpu_uuid':'u'+str(i)})
  if label in ('Ctrain','Pmix'):write(folder/'fixed_batch_check.json',{'gpu_uuid':'u'+str(i),'source_sha256':{'original':'o','candidate':'c'}})
  jobs[label]={'archive':str(root),'output_relative':'files/out','spec':{'kernel_ref':'test/'+label,'version':1,'source_archive_sha256':'s','source_manifest_sha256':'m'}}
 assert a.audit(jobs,'unused',ref)['main_release'] is False
 jobs['Pmix']['spec']['kernel_ref']=jobs['Ctrain']['spec']['kernel_ref']
 try:a.audit(jobs,'unused',ref);raise AssertionError('duplicate kernel accepted')
 except ValueError:pass
print('split audit orchestration: 4 synthetic archives accepted; duplicate kernel rejected; release false')
