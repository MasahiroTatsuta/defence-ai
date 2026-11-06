"""全Source/native版・失敗・独立検査を集約。性能段階は解放しない。"""
import json,subprocess,sys
from common import HERE,ROOT,read,save,sha,stamp
import launch,ledger

def finalize():
 accepted=[]
 for j in [read(HERE/'plan.json')['source_job']]+read(HERE/'plan.json')['jobs']:
  completed=read(HERE/(j['id']+'_completion.json'))
  attempts=[p for p in (HERE/'runs').glob('*_'+j['id']) if (p/'completion.json').exists() and read(p/'completion.json')['kernel_ref']==completed['kernel_ref']];assert len(attempts)==1
  r=launch.verify(attempts[0]);assert r['verified_matches']==len(j['cards']);accepted.append(r)
 all_versions=[]
 for a in sorted((HERE/'runs').glob('*')):
  if not (a/'job01/post_once.lock').exists():continue
  inv=read(a/'job01/recovered/inventory.json')
  for n,p in inv.items():assert sha(a/'job01/recovered'/n)==p['sha256']
  assert (a/'completion.json').exists() or (a/'failure.json').exists()
  all_versions.append(dict(attempt=a.name,raw_files=len(inv),raw_bytes=sum(p['bytes'] for p in inv.values()),inventory_sha256=sha(a/'job01/recovered/inventory.json')))
 state=ledger.snapshot();m=[x for r in accepted for x in r.get('checks',[])]
 assert len(m)==12
 result=dict(status='all_native12_recovered_verified',verified_matches=12,error_matches_accepted=0,strict_replays=24,at=stamp(),source_sha256=read(HERE/'source_manifest.json')['source_sha256'],
  seed_binding_sha256=sha(HERE/'seed_binding.json'),accepted_jobs=accepted,all_versions=all_versions,retention_state=state,
  performance_samples_added=0,new_GPU_seconds=0,performance_launch_ready=False,next='resource30 runner and measured max1.5 reforecast still required; native qualification is not a performance comparison')
 save(HERE/'completion.json',result);return result
