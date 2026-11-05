"""専用Private Datasetを一度作り、保存版の全11ファイルをGETでSHA照合。"""
import json,time,urllib.parse,urllib.request,zipfile
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
from transport import API,get,token,open_api
from platform_api import listing

def post_once(name,payload,credential):
 folder=HERE/name;folder.mkdir(parents=True,exist_ok=True)
 with (folder/'post_once.lock').open('x') as f:f.write(stamp()+'\n')
 raw=json.dumps(payload,ensure_ascii=False).encode();save(folder/'request_receipt.json',dict(at=stamp(),request_sha256=__import__('hashlib').sha256(raw).hexdigest()))
 endpoint='/blobs/upload' if name=='dataset_upload' else '/datasets/create/new'
 request=urllib.request.Request(API+endpoint,data=raw,method='POST',headers={'Authorization':'Bearer '+credential,'Content-Type':'application/json'})
 with open_api(request,timeout=120) as response:result=json.loads(response.read())
 if name!='dataset_upload':save(folder/'response.json',result)
 return result

def create():
 verified_tls();pin=read(HERE/'input_manifest.json');credential=token();slug=pin['dataset_slug']
 rows=listing('datasets',credential,HERE/'dataset_preflight')
 assert not any(r['ref']==OWNER+'/'+slug for r in rows),'refuse existing Dataset'
 source=ROOT/pin['path'];assert sha(source)==pin['sha256'] and source.stat().st_size==pin['bytes']
 uploaded=post_once('dataset_upload',dict(type='dataset',name=source.name,contentLength=source.stat().st_size,lastModifiedEpochSeconds=int(source.stat().st_mtime),contentType='application/zip'),credential)
 url=uploaded['createUrl'];parts=urllib.parse.urlsplit(url)
 assert parts.scheme=='https' and parts.hostname.endswith(('.googleapis.com','.googleusercontent.com'))
 with urllib.request.urlopen(urllib.request.Request(url,data=source.read_bytes(),method='PUT',headers={'Content-Type':'application/zip'}),timeout=180) as response:assert response.status in (200,201);response.read()
 save(HERE/'dataset_upload/completed.json',dict(status='uploaded',sha256=pin['sha256'],bytes=pin['bytes'],at=stamp()))
 metadata=dict(title='ASRC simulator v1.2.0 private CPU input',slug=slug,ownerSlug=OWNER,licenseName='other',isPrivate=True,convertToCsv=False,description='Organizer v1.2.0 Linux wheels; private compatibility diagnostics. Distribution terms apply.',categoryIds=[])
 save(HERE/'dataset_create/metadata.json',metadata)
 result=post_once('dataset_create',dict(metadata,files=[dict(token=uploaded['token'])]),credential)
 assert not result.get('error');save(HERE/'dataset_created.json',dict(ref=OWNER+'/'+slug,version=1,status='created_pending_ready',at=stamp()))

def verify():
 verified_tls();pin=read(HERE/'input_manifest.json');credential=token();ref=OWNER+'/'+pin['dataset_slug']
 status=get(API+'/datasets/status/'+ref,credential);save(HERE/'dataset_status.json',dict(response=status,at=stamp()))
 assert (status if isinstance(status,str) else status['status'])=='ready'
 rows=listing('datasets',credential,HERE/'dataset_verified');meta=[r for r in rows if r['ref']==ref];assert len(meta)==1 and meta[0]['isPrivate'] and meta[0]['currentVersionNumber']==1
 save(HERE/'dataset_metadata.json',meta[0]);files=get(API+'/datasets/list/'+ref+'?datasetVersionNumber=1',credential);save(HERE/'dataset_files.json',files)
 dest=ROOT/'zip_data/simulator_v120_kaggle_roundtrip.zip'
 if not dest.exists():
  request=urllib.request.Request(API+'/datasets/download/'+ref+'?datasetVersionNumber=1',headers={'Authorization':'Bearer '+credential})
  with open_api(request,timeout=120) as response,dest.open('xb') as out:
   size=0
   for block in iter(lambda:response.read(1024**2),b''):
    size+=len(block);assert size<64*1024**2;out.write(block)
 with zipfile.ZipFile(dest) as z:
  assert set(z.namelist())==set(pin['files'])
  for name,digest in pin['files'].items():assert __import__('hashlib').sha256(z.read(name)).hexdigest()==digest
 save(HERE/'dataset_verified.json',dict(status='all_11_files_sha_verified',ref=ref,version=1,isPrivate=True,roundtrip_sha256=sha(dest),input_manifest_sha256=sha(HERE/'input_manifest.json'),files=pin['files'],at=stamp()))

if __name__=='__main__':
 import sys
 (create if sys.argv[1]=='create' else verify)()
