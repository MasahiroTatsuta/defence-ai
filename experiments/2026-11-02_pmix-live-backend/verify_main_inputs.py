"""先行4群のAPI出力から、本学習へ渡すnative/Source票を再取得照合。"""
import hashlib,json,sys,tempfile,urllib.request
from pathlib import Path
from common import ROOT,OWNER
from transport import fetch_files
SRC=ROOT/'experiments/2026-11-02_pmix-gpu2-release'
def verify(binding,credential):
 sys.path.insert(0,str(SRC));from main_route_binding import verify as check
 with tempfile.TemporaryDirectory() as tmp:
  root=Path(tmp)
  for role,pin in binding['roles'].items():
   owner,slug=pin['kernel_ref'].split('/')
   if owner!=OWNER or pin['version']!=1:raise ValueError('main Input identity differs')
   files,_=fetch_files(owner,slug,credential);folder=root/role;folder.mkdir()
   for name,field in (('native_verification.json','native_verification_sha256'),('source_receipt.json','source_receipt_sha256')):
    matches=[x for x in files if (x.get('fileName') or x.get('fileNameNullable','')).endswith('/'+name)]
    if len(matches)!=1:raise ValueError('main Input report missing or ambiguous')
    item=matches[0]
    with urllib.request.urlopen(item.get('url') or item.get('urlNullable'),timeout=60) as response:data=response.read(1024**2+1)
    if len(data)>1024**2 or hashlib.sha256(data).hexdigest()!=pin[field]:raise ValueError('main Input report SHA differs')
    (folder/name).write_bytes(data)
  return check(root,binding,binding['source_archive_sha256'])
