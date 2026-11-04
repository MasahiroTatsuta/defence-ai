"""人工原票で先行2群ゲート・全4群と改変/非並列の拒否を検査。"""
import hashlib,json,tempfile
from pathlib import Path
import staged_gate as g

def write(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v))
g.verify_bundle=lambda *a:None
g.validate_report=lambda report:None
g.verify_source=lambda *args:{'source_archive_sha256':'s','inventory_sha256':'source-inventory','kernel_ref':'source'}
g.audit_archive=lambda root,spec:{'inventory_sha256':spec['kernel_ref']+'-inventory'}
def episodes(roots,stage):
 return {'gpu_model':'Tesla T4','gpu_uuids':['u'+str(g.ARMS.index(a)) for a in (g.ARMS[:2] if stage=='paired' else g.ARMS)],'episodes':8 if stage=='paired' else 16}
g.audit_episodes=episodes
ref={'archive':{'sha256':'s'},'manifest_sha256':'m','files':{'reference_train.py':{'sha256':'o'},'repo/handyrl/train.py':{'sha256':'c'}}}
with tempfile.TemporaryDirectory() as d:
 jobs={};live={}
 for i,label in enumerate(g.ARMS):
  archive=Path(d)/label;out=archive/'files/out';folder=out/'smoke'/label;folder.mkdir(parents=True);weight=folder/'c.pth';weight.write_bytes(b'x')
  row={'status':'passed','completed_matches':4,'optimizer_updates':32,'strict_cpu_load':True,'checkpoint':str(weight.relative_to(out)),'checkpoint_sha256':hashlib.sha256(b'x').hexdigest()}
  write(out/'native_verification.json',{'status':'passed','mode':'smoke','arms':{label:row}});write(folder/'arm_report.json',{'gpu_uuid':'u'+str(i),'elapsed_seconds':60});write(folder/'clock.json',{'release_utc':'2026-11-02T00:00:00+00:00'})
  if label in ('Ctrain','Pmix'):write(folder/'fixed_batch_check.json',{'gpu_uuid':'u'+str(i),'source_sha256':{'original':'o','candidate':'c'}})
  spec={'kernel_ref':'test/'+label,'version':1,'source_archive_sha256':'s','source_manifest_sha256':'m','docker_image':'img','kernel_inputs':['source'],'dataset_inputs':['dataset'],'internet':True}
  jobs[label]={'archive':str(archive),'output_relative':'files/out','spec':spec};live[spec['kernel_ref']]={'status':'complete','metadata':{'ref':spec['kernel_ref'],'currentVersionNumber':1,'isPrivate':True,'enableGpu':True,'enableTpu':False,'dockerImage':'img','kernelDataSources':['source'],'datasetDataSources':['dataset'],'enableInternet':True}}
 pair=g.validate({k:jobs[k] for k in g.ARMS[:2]},'unused',ref,'paired',api_get=lambda x:live[x],source_job={'archive':'unused','spec':{}});assert pair['status']=='paired_independently_verified' and not pair['main_release']
 all_result=g.validate(jobs,'unused',ref,'all',api_get=lambda x:live[x],source_job={'archive':'unused','spec':{}},prior=pair);assert all_result['episodes']==16 and not all_result['main_release']
 changed=dict(pair,inventory_sha256={'Ctrain':'tampered','Pmix':pair['inventory_sha256']['Pmix']})
 try:g.validate(jobs,'unused',ref,'all',api_get=lambda x:live[x],source_job={'archive':'unused','spec':{}},prior=changed);raise AssertionError('tampered paired proof accepted')
 except ValueError:pass
 write(Path(jobs['Pmix']['archive'])/'files/out/smoke/Pmix/clock.json',{'release_utc':'2026-11-02T00:02:00+00:00'})
 try:g.validate({k:jobs[k] for k in g.ARMS[:2]},'unused',ref,'paired',api_get=lambda x:live[x],source_job={'archive':'unused','spec':{}});raise AssertionError('nonoverlapping jobs accepted')
 except ValueError:pass
print('staged gate: synthetic 2→4 passes, altered paired originals/nonoverlap rejected')
