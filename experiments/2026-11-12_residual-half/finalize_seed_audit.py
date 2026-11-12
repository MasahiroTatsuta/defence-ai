"""Close two distribution schema-document parse errors; revalidate the full snapshot.

The first failed original is retained. No malformed runtime config is exempted.
Only the exact documentation entries with a sole `seed: int` declaration qualify.
Every changed/new source is parsed again; every archive is SHA revalidated.
"""
import gzip,hashlib,json,re,zipfile,shutil
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp
from seed_audit import SCOPES,configured,python_seeds

def main():
 old=HERE/'seed_audit_failed_001'
 assert not old.exists();old.mkdir()
 for name in ('seed_audit.json.gz','seed_audit_summary.json','seed_audit.log'):shutil.move(str(HERE/name),str(old/name))
 report=json.loads(gzip.decompress((old/'seed_audit.json.gz').read_bytes()))
 assert report['collision']==[]
 expected={f'zip_data/simulator_dist_{version}.zip!simulator/doc/src/format/SimulationManager_config.json' for version in ('v1.1.0','v1.2.0')}
 assert {r['file'] for r in report['errors']}==expected and all(r['error']=='JSONDecodeError' for r in report['errors'])
 docs=[]
 for name in sorted(expected):
  archive,member=name.split('!',1)
  assert sha(ROOT/archive)==report['source_files_sha256'][archive]
  with zipfile.ZipFile(ROOT/archive) as z:data=z.read(member)
  assert hashlib.sha256(data).hexdigest()==report['archive_members_sha256'][name]
  lines=[line.strip() for line in data.decode().splitlines() if 'seed' in line.lower()]
  assert len(lines)==1 and re.fullmatch(r'"seed": int,\s*//.*',lines[0])
  docs.append(dict(path=name,sha256=hashlib.sha256(data).hexdigest(),seed_declaration='int type placeholder; no configured numeric seed'))
 proposed={v for xs in report['proposed'].values() for v in xs};changes=[];pins={};intervals=set(map(tuple,report['known_seed_ranges']))
 def emit(a,b,where):
  assert a<=b;assert not any(a<=s<=b for s in proposed),where
  intervals.add((a,b))
 for scope in SCOPES:
  for path in sorted((ROOT/scope).rglob('*')):
   if not path.is_file() or '__pycache__' in path.parts or HERE in path.parents:continue
   if path.suffix not in ('.json','.csv','.py','.ipynb','.zip') and not path.name.endswith('.json.gz'):continue
   name=str(path.relative_to(ROOT));digest=sha(path);pins[name]=digest
   if report['source_files_sha256'].get(name)==digest:continue
   changes.append(name)
   # Only operational JSON may change during the first audit; new code/archive requires a fresh complete scan.
   assert path.name.endswith(('.json','.json.gz')),name
   data=path.read_bytes();data=gzip.decompress(data) if path.name.endswith('.gz') else data
   configured(json.loads(data),emit,'snapshot-delta/'+name)
 assert set(report['source_files_sha256'])<=set(pins),'an original source disappeared'
 report.update(status='passed',at=stamp(),errors=[],source_files_sha256=pins,known_seed_ranges=sorted(intervals),
  exact_schema_documents_classified=docs,original_failed_audit_sha256=sha(old/'seed_audit.json.gz'),
  snapshot_sources_rehashed=len(pins),changed_or_new_JSON_reparsed=changes)
 (HERE/'seed_audit.json.gz').write_bytes(gzip.compress(json.dumps(report,separators=(',',':')).encode(),mtime=0))
 save(HERE/'seed_audit_summary.json',{k:v for k,v in report.items() if k not in ('source_files_sha256','archive_members_sha256','known_seed_ranges')}|dict(files=len(pins),archive_members=len(report['archive_members_sha256']),audit_sha256=sha(HERE/'seed_audit.json.gz')))
 save(HERE/'seed_binding.json',dict(status='audited_reserved',at=stamp(),design_seed_sha256=sha(HERE/'seed_candidates.json'),audit_sha256=sha(HERE/'seed_audit.json.gz'),reserved_ranges=report['proposed'],prior_seed_ledgers_unchanged=True,reuse='same scenario across arm/color/opponent as frozen cards'))
 print(dict(status='reserved',seeds=len(proposed),files=len(pins),schema_documents=2,changed_JSON=len(changes)),flush=True)

if __name__=='__main__':main()
