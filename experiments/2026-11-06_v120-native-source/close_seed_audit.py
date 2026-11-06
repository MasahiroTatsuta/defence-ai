"""初回監査の型説明2件を解決し、Notebook埋込gzip/Base64 payloadも補足照合。原本不変。"""
import base64,gzip,hashlib,json,re,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp
from seed_audit import configured,python_seeds,DESIGN,DECLARATIONS

def main():
 a=json.loads(gzip.decompress((HERE/'seed_audit.json.gz').read_bytes()));seeds=a['proposed'];proposed={n for v in seeds.values() for n in v}
 assert not a['collision']
 symbolic=[]
 for error in a['errors']:
  path,name=error['file'].split('!',1)
  assert path in ('zip_data/simulator_dist_v1.1.0.zip','zip_data/simulator_dist_v1.2.0.zip') and name=='simulator/doc/src/format/SimulationManager_config.json'
  assert sha(ROOT/path)==a['source_files_sha256'][path]
  with zipfile.ZipFile(ROOT/path) as z:b=z.read(name)
  assert hashlib.sha256(b).hexdigest()==a['archive_members_sha256'][error['file']]
  source=b.decode();assert '"seed": int,' in source and not re.search(r'["\']\w*seed\w*["\']\s*:\s*-?\d+',source,re.I)
  symbolic.append(dict(file=error['file'],sha256=hashlib.sha256(b).hexdigest(),resolution='配布APIの型説明。seedはintという記号で実値なし。JSON設定ではない。'))
 assert len(symbolic)==2
 seen={};hits=[];scanned=0
 def scan(data,name):
  nonlocal scanned
  scanned+=1
  for match in re.finditer(rb'H4sI[A-Za-z0-9+/=]{80,}',data):
   try:raw=gzip.decompress(base64.b64decode(match[0],validate=True))
   except (ValueError,EOFError,gzip.BadGzipFile):continue
   key=hashlib.sha256(raw).hexdigest()
   if key in seen:continue
   def emit(lo,hi,where):
    coll=sorted(n for n in proposed if lo<=n<=hi)
    if coll:hits.append(dict(file=name,payload_sha256=key,location=where,seeds=coll))
   try:value=json.loads(raw)
   except (ValueError,UnicodeError):
    try:python_seeds(raw.decode(),emit)
    except UnicodeError:raise ValueError('unknown binary experiment payload')
   else:
    configured(value,emit,'seed-payload')
    # 凍結helperを文字列として束ねた形式もPythonの設定値を読む。
    def strings(v):
     if isinstance(v,str) and ('seed' in v.lower()) and ('\n' in v):python_seeds(v,emit)
     elif isinstance(v,dict):
      for x in v.values():strings(x)
     elif isinstance(v,list):
      for x in v:strings(x)
    strings(value)
   seen[key]=dict(first_origin=name,decompressed_bytes=len(raw))
 for name,pin in a['source_files_sha256'].items():
  path=ROOT/name
  if path.suffix=='.zip':
   with zipfile.ZipFile(path) as z:
    for member in z.namelist():
     if name+'!'+member in a['archive_members_sha256']:scan(z.read(member),name+'!'+member)
  elif path.suffix in ('.json','.py','.ipynb'):
   # ファイルが監査後に更新されていればseedを再検査。非seedの監視状態だけ許容する。
   data=path.read_bytes()
   authorized=path.parent==DESIGN and path.name in DECLARATIONS
   if hashlib.sha256(data).hexdigest()!=pin and not authorized:
    def emit(lo,hi,where):
     coll=sorted(n for n in proposed if lo<=n<=hi)
     if coll:hits.append(dict(file=name,location=where,seeds=coll))
    if path.suffix=='.json':configured(json.loads(data),emit,'seed-record')
    elif path.suffix=='.py':python_seeds(data.decode(),emit)
    else:raise ValueError('Notebook changed during seed audit: '+name)
   scan(data,name)
 assert not hits,hits[:10]
 save(HERE/'seed_audit_closure.json',dict(status='passed',at=stamp(),original_audit_sha256=sha(HERE/'seed_audit.json.gz'),symbolic_format_resolutions=symbolic,
  encoded_payloads=seen,encoded_payloads_checked=len(seen),files_and_members_checked=scanned,collision=hits,source_seed_count=len(proposed),unknown_unrecorded_CPP_RNG_nonoverlap_not_guaranteed=True))
 assert not (HERE/'seed_binding.json').exists()
 save(HERE/'seed_binding.json',dict(status='audited_reserved',at=stamp(),reserved_ranges=seeds,design_seed_sha256=sha(DESIGN/'seed_candidates.json'),
  audit_sha256=sha(HERE/'seed_audit.json.gz'),closure_sha256=sha(HERE/'seed_audit_closure.json'),prior_seed_ledgers_unchanged=True,paired_mode_arm_color_opponent_reuse_intentional=True))
 print(dict(status='reserved',seeds=len(proposed),encoded_payloads=len(seen),scanned=scanned),flush=True)

if __name__=='__main__':main()
