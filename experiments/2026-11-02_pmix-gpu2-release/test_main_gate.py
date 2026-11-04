"""本学習独立gate候補の重み・先行gate・並列時間の拒否検査。"""
import hashlib,json,tempfile
from pathlib import Path
import main_gate as g
def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v))
g.verify_bundle=lambda *a:None;g.verify_source=lambda *a:{'source_archive_sha256':'source','kernel_ref':'owner/source'};g.audit_archive=lambda root,spec:{'inventory_sha256':'inv-'+spec['kernel_ref']}
g.audit_episodes=lambda roots:{'gpu_uuids':['gpu0','gpu1'],'gpu_model':'Tesla T4','counts':{'Ctrain':16,'Pmix':16},'common_scenarios':16}
ref={'archive':{'sha256':'source'},'manifest_sha256':'manifest'};route={'status':'all_routes_independently_verified','source_archive_sha256':'source'}
with tempfile.TemporaryDirectory() as d:
 jobs={};live={}
 for i,role in enumerate(('Ctrain','Pmix')):
  archive=Path(d)/role;out=archive/'files/out';folder=out/'main'/role;folder.mkdir(parents=True);weight=folder/'selected.pth';weight.write_bytes(b'weight')
  row={'status':'passed','completed_matches':16,'optimizer_updates':1000,'strict_cpu_load':True,'checkpoint':str(weight.relative_to(out)),'checkpoint_sha256':hashlib.sha256(b'weight').hexdigest()}
  save(out/'native_verification.json',{'status':'passed','mode':'main','main_started':True,'arms':{role:row}});save(folder/'arm_report.json',{'gpu_uuid':'gpu'+str(i),'elapsed_seconds':10800});save(folder/'clock.json',{'release_utc':'2026-11-02T00:00:00+00:00'})
  spec={'kernel_ref':'owner/'+role,'version':1,'source_archive_sha256':'source','source_manifest_sha256':'manifest','docker_image':'image','kernel_inputs':['owner/source'],'dataset_inputs':['dataset'],'internet':True};jobs[role]={'archive':str(archive),'output_relative':'files/out','spec':spec};live[spec['kernel_ref']]={'status':'complete','metadata':{'ref':spec['kernel_ref'],'currentVersionNumber':1,'isPrivate':True,'enableGpu':True,'enableTpu':False,'dockerImage':'image','kernelDataSources':['owner/source'],'datasetDataSources':['dataset'],'enableInternet':True}}
 args=(jobs,'unused',ref);kwargs={'api_get':lambda ref:live[ref],'source_job':{'archive':'unused','spec':{}},'route_gate':route}
 result=g.validate(*args,**kwargs);assert result['status']=='main_independently_verified_not_performance_selected' and result['submission_authorized'] is False
 weight=Path(jobs['Pmix']['archive'])/'files/out/main/Pmix/selected.pth';weight.write_bytes(b'changed')
 try:g.validate(*args,**kwargs);raise AssertionError('changed checkpoint accepted')
 except ValueError:pass
 weight.write_bytes(b'weight');clock=Path(jobs['Pmix']['archive'])/'files/out/main/Pmix/clock.json';save(clock,{'release_utc':'2026-11-02T04:00:00+00:00'})
 try:g.validate(*args,**kwargs);raise AssertionError('nonoverlapping training accepted')
 except ValueError:pass
print('main gate: paired 3h synthetic runs pass; checkpoint tamper and nonoverlap rejected')
