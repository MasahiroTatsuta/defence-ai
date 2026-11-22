"""R1の学習データ（experiments/2026-11-22_r1-data/pack_manifest.json の無圧縮ZIP 2つ）で非公開Kaggle Datasetを一度だけ作り、
ready になったあと、Kaggle上のファイル一覧（名前・大きさ）を台帳と照合する。実装は experiments/2026-11-05_v120-cpu-impact/dataset_io.py と同じ手順
（/blobs/upload → 署名URLへPUT → /datasets/create/new）で、違いはファイルが2つあることと、PUTをファイルから流し込むこと（1.5GBを読み込まない）。
Kaggle側での中身（全memberのSHA）の照合は、一致検査のNotebook（r1_check.py）が行う。"""
import hashlib,json,sys,urllib.parse,urllib.request
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
from transport import API,get,token,open_api
from platform_api import listing
SLUG='defence-ai-r1-data'
MANIFEST=ROOT/'experiments/2026-11-22_r1-data/pack_manifest.json'


def post_once(name,payload,credential):
 folder=HERE/'dataset'/name;folder.mkdir(parents=True,exist_ok=True)
 with (folder/'post_once.lock').open('x') as f:f.write(stamp()+'\n')
 raw=json.dumps(payload,ensure_ascii=False).encode();save(folder/'request_receipt.json',dict(at=stamp(),request_sha256=hashlib.sha256(raw).hexdigest()))
 endpoint='/blobs/upload' if name.startswith('upload_') else '/datasets/create/new'
 request=urllib.request.Request(API+endpoint,data=raw,method='POST',headers={'Authorization':'Bearer '+credential,'Content-Type':'application/json'})
 with open_api(request,timeout=120) as response:result=json.loads(response.read())
 if not name.startswith('upload_'):save(folder/'response.json',result)
 return result


def create():
 verified_tls();m=read(MANIFEST);credential=token()
 rows=listing('datasets',credential,HERE/'dataset/preflight')
 assert not any(r['ref']==OWNER+'/'+SLUG for r in rows),'refuse existing Dataset'
 work=Path(m['work_dir']);tokens=[]
 for p in m['parts']:
  source=work/p['name'];assert source.stat().st_size==p['bytes'] and sha(source)==p['sha256'],source
  up=post_once('upload_'+p['name'],dict(type='dataset',name=source.name,contentLength=p['bytes'],lastModifiedEpochSeconds=int(source.stat().st_mtime),contentType='application/zip'),credential)
  url=up['createUrl'];parts=urllib.parse.urlsplit(url)
  assert parts.scheme=='https' and parts.hostname.endswith(('.googleapis.com','.googleusercontent.com'))
  with source.open('rb') as f:
   req=urllib.request.Request(url,data=f,method='PUT',headers={'Content-Type':'application/zip','Content-Length':str(p['bytes'])})
   with urllib.request.urlopen(req,timeout=3600) as response:assert response.status in (200,201);response.read()
  save(HERE/'dataset'/('upload_'+p['name'])/'completed.json',dict(status='uploaded',sha256=p['sha256'],bytes=p['bytes'],at=stamp()))
  tokens.append(up['token']);print('uploaded',p['name'],flush=True)
 metadata=dict(title='defence-ai R1 offline records',slug=SLUG,ownerSlug=OWNER,licenseName='other',isPrivate=True,convertToCsv=False,
               description='Private research records (match logs) for offline fine-tuning diagnostics. Not for redistribution.',categoryIds=[])
 save(HERE/'dataset/metadata.json',metadata)
 result=post_once('create',dict(metadata,files=[dict(token=t) for t in tokens]),credential)
 assert not result.get('error'),result
 save(HERE/'dataset_created.json',dict(ref=OWNER+'/'+SLUG,version=1,status='created_pending_ready',parts=[dict(name=p['name'],bytes=p['bytes'],sha256=p['sha256']) for p in m['parts']],
      pack_manifest_sha256=sha(MANIFEST),at=stamp()))


def verify():
 verified_tls();m=read(MANIFEST);credential=token();ref=OWNER+'/'+SLUG
 status=get(API+'/datasets/status/'+ref,credential);save(HERE/'dataset/status.json',dict(response=status,at=stamp()))
 assert (status if isinstance(status,str) else status['status'])=='ready',status
 rows=listing('datasets',credential,HERE/'dataset/verified');meta=[r for r in rows if r['ref']==ref];assert len(meta)==1 and meta[0]['isPrivate'] and meta[0]['currentVersionNumber']==1
 save(HERE/'dataset/metadata_listed.json',meta[0]);files=get(API+'/datasets/list/'+ref+'?datasetVersionNumber=1',credential);save(HERE/'dataset/files.json',files)
 save(HERE/'dataset_verified.json',dict(status='ready_private_v1_listed',ref=ref,version=1,isPrivate=True,pack_manifest_sha256=sha(MANIFEST),
      parts=[dict(name=p['name'],bytes=p['bytes'],sha256=p['sha256']) for p in m['parts']],note='member SHA check runs inside the Kaggle check notebook',at=stamp()))
 print(json.dumps(files)[:2000])


if __name__=='__main__':(create if sys.argv[1]=='create' else verify)()
