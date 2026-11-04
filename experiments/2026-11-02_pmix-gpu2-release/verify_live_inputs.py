"""旧Inputの現在版と固定重みを取得照合。署名URLや認証情報は保存しない。"""
import hashlib,json,sys,time,urllib.request,zipfile
from datetime import datetime,timezone
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];LIVE=H.parent/'2026-11-02_pmix-live-backend'
sys.path.insert(0,str(LIVE));from common import verified_tls
from platform_api import query,listing
from transport import API,get,token,fetch_files
def digest(b):return hashlib.sha256(b).hexdigest()
def main():
 verified_tls();cred=token();candidate=json.loads((H/'initial_pair_candidate_v2.json').read_bytes());ref=json.loads((H/'source_input_reference.json').read_bytes())
 with zipfile.ZipFile(H/'bundles/pmix_sources_input.zip') as z:binding=json.loads(z.read('binding.json'))
 versions={}
 for slug in ('defence-ai497','defence-ai270','defence-ai401'):
  m=get(API+'/kernels/pull?'+query(slug),cred)['metadata'];s=get(API+'/kernels/status?'+query(slug),cred)
  if m.get('ref')!='masahirotatsuta/'+slug or m.get('currentVersionNumber')!=1 or m.get('isPrivate') is not True or s.get('status')!='complete':raise ValueError('Input metadata/status differs')
  versions[slug]={'ref':m['ref'],'version':1,'private':True,'status':'complete'}
 proofs=[]
 for slug,targets in (('defence-ai270',{'/repo/C0/model.pth':binding['c0_members']['model.pth'],'/main/B/training/policies/checkpoints/Learner-26.pth':ref['files']['repo/B26/model.pth']['sha256']}),('defence-ai401',{'.zip':candidate['initial_zip_sha256']})):
  files,_=fetch_files('masahirotatsuta',slug,cred)
  for suffix,want in targets.items():
   matches=[]
   for item in files:
    name=item.get('fileName') or item.get('fileNameNullable','')
    if not name.endswith(suffix):continue
    with urllib.request.urlopen(item.get('url') or item.get('urlNullable'),timeout=60) as response:data=response.read(10*1024**2+1)
    if len(data)>10*1024**2:raise ValueError('Input exceeds bound')
    if digest(data)==want:matches.append({'kernel':'masahirotatsuta/'+slug,'name':name,'bytes':len(data),'sha256':want})
   if len(matches)!=1:raise ValueError('fixed Input missing or ambiguous')
   proofs.extend(matches)
 snap=H/'bundles'/('input_preflight_'+str(time.time_ns()));snap.mkdir()
 rows=listing('datasets',cred,snap);dataset=candidate['dataset_input_candidate'];matches=[x for x in rows if x.get('ref')==dataset]
 if len(matches)!=1 or matches[0].get('currentVersionNumber')!=1 or matches[0].get('isPrivate') is not True:raise ValueError('dataset version/private differs')
 status=get(API+'/datasets/status/'+dataset,cred);status=status if isinstance(status,str) else status.get('status')
 if status!='ready':raise ValueError('dataset not ready')
 result={'status':'read_only_inputs_verified_not_launch_authorization','observed_utc':datetime.now(timezone.utc).isoformat(),'kernel_versions':versions,'fixed_files':proofs,'dataset':{'ref':dataset,'version':1,'private':True,'status':status},'source_archive_sha256':ref['archive']['sha256'],'gpu_started':False,'requires_fresh_check_before_post':True}
 path=H/('live_input_audit_'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'.json')
 with path.open('x') as f:json.dump(result,f,indent=2);f.write('\n')
 print(json.dumps({'path':str(path),'status':result['status'],'fixed_files':len(proofs),'dataset':dataset}))
 return result
if __name__=='__main__':main()
