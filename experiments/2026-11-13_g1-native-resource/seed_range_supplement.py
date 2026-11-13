"""rangeを辞書に入れたPython宣言も、重複ソースをSHAでまとめて再監査する。"""
import base64,gzip,hashlib,json,re,zipfile
from common import HERE,ROOT,read,save,sha,stamp
from seed_audit import python_seeds,configured,DESIGN,DECLARATIONS

def main():
 carry=read(HERE/'parent_carry_inventory.json')
 audit=json.loads(gzip.decompress((HERE/'seed_audit.json.gz').read_bytes()));proposed={v for xs in audit['proposed'].values() for v in xs};checked={};hits=[];payloads=set()
 def scan(data,name,authorized=False):
  pin=hashlib.sha256(data).hexdigest()
  if pin in checked:return
  local=[];python_seeds(data.decode('utf-8-sig'),lambda a,b,w:local.append((a,b,w)))
  collision=sorted({s for a,b,w in local for s in proposed if a<=s<=b})
  if collision and not authorized:hits.append(dict(file=name,seeds=collision))
  checked[pin]=dict(first_origin=name,recorded_ranges=len(local),authorized_design=authorized)
 def packed(data,name,authorized=False):
  for m in re.finditer(rb'H4sI[A-Za-z0-9+/=]{80,}',data):
   try:raw=gzip.decompress(base64.b64decode(m[0],validate=True))
   except (ValueError,EOFError,gzip.BadGzipFile):continue
   h=hashlib.sha256(raw).hexdigest()
   if h in payloads:continue
   payloads.add(h)
   try:v=json.loads(raw)
   except (ValueError,UnicodeError):
    try:scan(raw,name+'!payload',authorized)
    except UnicodeError:pass
   else:
    payload_hits=[]
    configured(v,lambda a,b,w:payload_hits.extend(s for s in proposed if a<=s<=b),'embedded-payload')
    if payload_hits and not authorized:hits.append(dict(file=name+'!payload-json',seeds=sorted(set(payload_hits))))
    def strings(x):
     if isinstance(x,str) and 'seed' in x.lower() and '\n' in x:scan(x.encode(),name+'!payload-python',authorized)
     elif isinstance(x,dict):
      for y in x.values():strings(y)
     elif isinstance(x,list):
      for y in x:strings(y)
    strings(v)
 for name,pin in audit['source_files_sha256'].items():
  p=ROOT/name;authorized=name in carry and sha(p)==carry[name]['sha256']
  if p.suffix=='.py':
   data=p.read_bytes();scan(data,name,authorized);packed(data,name,authorized)
  elif p.suffix=='.ipynb':
   data=p.read_bytes();nb=json.loads(data)
   for c in nb.get('cells',[]):
    if c.get('cell_type')=='code':
     s=c.get('source','');s=''.join(s) if isinstance(s,list) else s
     if 'seed' in s.lower():scan(s.encode(),name+'!cell',authorized)
   packed(data,name,authorized)
  elif p.suffix=='.zip':
   with zipfile.ZipFile(p) as z:
    for n in z.namelist():
     if n.endswith('.py'):data=z.read(n);scan(data,name+'!'+n,authorized);packed(data,name+'!'+n,authorized)
 assert not hits,hits[:10]
 save(HERE/'seed_range_supplement.json',dict(status='passed',at=stamp(),collision=hits,python_source_sha256=checked,compressed_payloads_rechecked=len(payloads),test_trigger='nested SEEDS=dict(resource=list(range(...)))',original_audit_sha256=sha(HERE/'seed_audit.json.gz')))
 old=read(HERE/'seed_binding.json');prior=HERE/'seed_binding_before_range_supplement.json';assert not prior.exists();save(prior,old)
 save(HERE/'seed_binding.json',dict(old,range_supplement_sha256=sha(HERE/'seed_range_supplement.json'),prior_binding_sha256=sha(prior)))
 print(dict(status='passed',unique_python_sources=len(checked),compressed_payloads=len(payloads)),flush=True)

if __name__=='__main__':main()
