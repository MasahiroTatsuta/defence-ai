"""CPU実測前のカード・seed監査・実行コードをSHAで固定する。ML/POSTなし。"""
import gzip,json,zipfile
from common import HERE,ROOT,read,save,sha,stamp

def main():
 protocol=read(HERE/'protocol.json');audit=json.loads(gzip.decompress((HERE/'seed_audit.json.gz').read_bytes()))
 assert sha(HERE/'cards.json')==protocol['cards_sha256'] and sha(HERE/'jobs.json')==protocol['jobs_sha256'] and sha(HERE/'seed_audit.json.gz')==protocol['seed_audit_sha256']
 assert audit['collision']==[] and audit['status']=='no_known_seed_collision_before_cpu_binding'
 for name,pin in audit['source_files_sha256'].items():assert sha(ROOT/name)==pin,name
 candpath=ROOT/'experiments/2026-11-02_pmix-gpu2-release/seed_preflight_candidate.json';candidate=read(candpath);binding=read(ROOT/'experiments/2026-11-02_pmix-live-backend/seed_binding.json')
 assert binding['status']=='audited_reserved' and binding['candidate_sha256']==sha(candpath) and binding['reserved_ranges']==candidate['expected_ranges']
 for historical in candidate['historical_audits']:
  path=ROOT/historical['audit'];assert sha(path)==historical['sha256'];old=json.loads(gzip.decompress(path.read_bytes()));assert old['status']=='passed' and not old['collision'] and not old['errors']
  for name,pin in old['input_sha256'].items():assert sha(ROOT/name)==pin,name
 proposed={s for xs in audit['proposed'].values() for s in xs}
 bundles={};seen=set();ranges=[]
 def visit(v):
  if isinstance(v,dict):
   for k,x in v.items():
    if 'seed' in k.lower():
     if type(x) is int:seen.add(x)
     elif isinstance(x,list):seen.update(y for y in x if type(y) is int)
    visit(x)
   if type(v.get('seed')) is int and type(v.get('max_issued')) is int:ranges.append((v['seed'],v['seed']+v['max_issued']-1))
  elif isinstance(v,list):
   for x in v:visit(x)
 for path in sorted((ROOT/'experiments').glob('*/bundles/*.zip')):
  bundles[str(path.relative_to(ROOT))]=sha(path)
  with zipfile.ZipFile(path) as z:
   for name in z.namelist():
    if name.endswith('.json'):visit(json.loads(z.read(name)))
 collisions=sorted(s for s in proposed if s in seen or any(a<=s<=b for a,b in ranges));assert not collisions,collisions
 save(HERE/'seed_inheritance_verification.json',dict(status='passed',cpu_seed_count=len(proposed),seed_audit_sha256=sha(HERE/'seed_audit.json.gz'),prior_seed_candidate_sha256=sha(candpath),bundle_sha256=bundles,collision=collisions,historical_audits_rechecked=True,unknown_cpp_rng_history_disjoint_not_proven=True,at=stamp()))
 files=[p for p in HERE.rglob('*.py') if '__pycache__' not in p.parts]
 data=[HERE/n for n in ('cards.json','jobs.json','protocol.json','pipeline_clock.json','seed_audit.json.gz','seed_inheritance_verification.json','training_seed_supplement.json','legacy_plan.json','through_zip_authorization.json','source_lineage.json')]
 data += [p for p in (HERE/'implementation').rglob('*.json')]
 manifest=dict(status='cpu_preparation_sealed_before_cpu_scores',code_sha256={str(p.relative_to(HERE)):sha(p) for p in files},data_sha256={str(p.relative_to(HERE)):sha(p) for p in data},parent_retention_budget_sha256=sha(ROOT/'experiments/2026-11-02_pmix-live-backend/budget.json'),at=stamp(),cpu_scores_used=False)
 target=HERE/'preparation_manifest.json'
 if target.exists():raise FileExistsError('preparation already sealed')
 save(target,manifest);print(json.dumps({'status':manifest['status'],'code_files':len(files),'data_files':len(data),'cpu_seeds':len(proposed)}))
if __name__=='__main__':main()
