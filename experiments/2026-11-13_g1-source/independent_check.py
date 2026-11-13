"""最終Sourceの別経路検査。stdlib、ローカルでML/native/pickleを起動しない。"""
import ast,gzip,hashlib,json,zipfile
from common import HERE,ROOT,read,save,sha,stamp


def normalized(source,patched=False):
 tree=ast.parse(source)
 if patched:
  tree.body=[n for n in tree.body if not (isinstance(n,ast.ImportFrom) and n.module=='g1_adapter')]
  for c in tree.body:
   if not isinstance(c,ast.ClassDef):continue
   for f in c.body:
    if not isinstance(f,ast.FunctionDef):continue
    if f.name=='validate':
     assert ast.unparse(f.body[0])=='_g1_reset_agent(self)';f.body.pop(0)
    if f.name=='deploy':
     loop=next(n for n in f.body if isinstance(n,ast.For) and ast.unparse(n.target)=='(pIdx, parent)')
     hooks=[n for n in loop.body if isinstance(n,ast.Assign) and isinstance(n.value,ast.Call) and isinstance(n.value.func,ast.Name) and n.value.func.id=='_g1_apply_turn']
     assert len(hooks)==1;assert ast.unparse(hooks[0])=='myAction = _g1_apply_turn(self, pIdx, parentFullName, myMotion, myObs, myMWS, myAction)';loop.body.remove(hooks[0])
 return ast.dump(tree,include_attributes=False)


def main():
 completion=read(HERE/'source_all_completion.json');assert completion['status']=='G1_Source_CPU_contract_all_recovered_independently_verified'
 report=read(HERE/'source_completion.json');source=read(HERE/'source_manifest.json');candidate=read(HERE/'candidate_manifest.json')
 assert source['sha256']==report['source_SHA256'] and sha(HERE/'g1_source.zip')==source['sha256']
 if (HERE/'revision1_block.json').exists():assert read(HERE/'revision1_block.json')['source_SHA256']!=source['sha256']
 for name,h in read(HERE/'release.json')['files_sha256'].items():assert sha(HERE/name)==h,name
 with zipfile.ZipFile(ROOT/'submissions/learnerr0_v120_20261112_ready.zip') as a,zipfile.ZipFile(HERE/'G1_candidate.zip') as b:
  before={n:hashlib.sha256(a.read(n)).hexdigest() for n in a.namelist()};after={n:hashlib.sha256(b.read(n)).hexdigest() for n in b.namelist()}
  assert before==candidate['base_members_sha256'] and after==candidate['members_sha256']
  assert {n for n in before if before[n]!=after[n]}=={'R8ContestPyAgentSample01.py'}
  assert set(after)-set(before)=={'g1_adapter.py','g1_reference.py'}
  assert normalized(a.read('R8ContestPyAgentSample01.py').decode())==normalized(b.read('R8ContestPyAgentSample01.py').decode(),True)
  assert b.read('g1_reference.py')==(ROOT/'experiments/2026-11-13_mission-switch-design/reference.py').read_bytes()
 binding=read(HERE/'seed_binding.json');ranges=binding['reserved_ranges'];values=[s for group in ranges.values() for s in group]
 assert len(values)==len(set(values))==85
 assert {k:len(v) for k,v in ranges.items()}==dict(native=3,resource=10,exploration=20,confirmation=45,actual_zip=7)
 cards=read(HERE/'cards.json');slots=read(HERE/'prepared_jobs.json')['slot_to_seed'];assert len(cards)==559 and all(c['seed']==slots[c['seed_slot']] for c in cards)
 audit=json.loads(gzip.decompress((HERE/'seed_audit.json.gz').read_bytes()));assert audit['status']=='passed' and not audit['collision'] and not audit['errors']
 assert binding['audit_sha256']==sha(HERE/'seed_audit.json.gz') and binding['range_supplement_sha256']==sha(HERE/'seed_range_supplement.json') and binding['prePOST_closure_sha256']==sha(HERE/'seed_prePOST_closure.json')
 rawfiles=0;rawbytes=0;attempts=[]
 for done in sorted((HERE/'runs').glob('*/recovery_done.json')):
  arc=done.parent/'job01/recovered';inventory=read(arc/'inventory.json')
  for n,pin in inventory.items():assert sha(arc/n)==pin['sha256'] and (arc/n).stat().st_size==pin['bytes']
  rawfiles+=len(inventory);rawbytes+=sum(p['bytes'] for p in inventory.values());attempts.append(dict(attempt=done.parent.name,status=read(done)['status'],inventory_SHA256=sha(arc/'inventory.json')))
 b=read(HERE/'budget.json');assert b['global_reserved_bytes']==16131330801+320*1024**2<=b['retention_cap_bytes']
 assert not b['native_released'] and not b['resource_released'] and not b['performance_released']
 save(HERE/'independent_check.json',dict(status='passed',at=stamp(),candidate_AST_undo_matches_original=True,all12_other_base_members_exact=True,
  design_reference_byte_exact=True,seeds_audited_reserved=85,full_cards_bound=559,audit_source_files=len(audit['source_files_sha256']),archive_members=len(audit['archive_members_sha256']),
  all_attempts_raw_SHA_rechecked=True,raw_files=rawfiles,raw_bytes=rawbytes,attempts=attempts,native_live_matches=0,performance_samples_added=0,
  source_SHA256=source['sha256'],candidate_SHA256=candidate['sha256'],local_ML_or_ASRC_or_pickle_used=False))
 print(dict(status='passed',all_attempts=len(attempts),raw_files=rawfiles,raw_bytes=rawbytes))

if __name__=='__main__':main()
