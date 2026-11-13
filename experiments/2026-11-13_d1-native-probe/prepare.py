from datetime import datetime,timezone,timedelta
import hashlib,json
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp

def main():
 assert not (HERE/'budget.json').exists()
 previous=ROOT/'experiments/2026-11-12_next-strategy-budget/carry_inventory.json'
 inv=read(previous);deltas=[]
 for name,pin in inv.items():
  p=Path(name) if name.startswith('/') else ROOT/name
  assert p.is_file(),name
  if p.stat().st_size!=pin['bytes'] or sha(p)!=pin['sha256']:deltas.append(name)
 # Changed operational cache/bytecode is kept and freshly inventoried; immutable raw must match.
 assert all('/__pycache__/' in n or n.endswith(('terminal_cache.json','api_rate.json')) for n in deltas),deltas
 study=ROOT/'experiments/2026-11-12_half-performance';pins={str(p.relative_to(ROOT)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in study.rglob('*') if p.is_file()}
 extra=ROOT/'submissions/learnerr0_v120_20261112_ready.zip';pins[str(extra.relative_to(ROOT))]=dict(bytes=extra.stat().st_size,sha256=sha(extra))
 extra=Path.home()/'Desktop/learnerr0_v120_20261112_ready.zip';pins[str(extra)]=dict(bytes=extra.stat().st_size,sha256=sha(extra))
 assert sum(v['bytes'] for v in pins.values())<256*1024**2
 save(HERE/'settled_inventory.json',pins)
 release=1873805312-256*1024**2;now=datetime.now(timezone.utc)
 overall=datetime.fromisoformat(read(ROOT/'experiments/2026-11-13_mission-trace-diagnostic/budget.json')['original_deadline_utc'])
 deadline=min(now+timedelta(hours=18),overall)
 save(HERE/'clock.json',dict(started_utc=now.isoformat(),deadline_utc=deadline.isoformat(),original_deadline_utc=overall.isoformat(),clock_reset=False))
 save(HERE/'retention_settlement.json',dict(status='activated_completed_half_performance_only',prior_global_reserved_bytes=17166275313,old_study_reserved_bytes=1873805312,kept_study_reserved_bytes=256*1024**2,released_bytes=release,actual_files=len(pins),actual_bytes=sum(v['bytes'] for v in pins.values()),prior_carry_inventory_sha256=sha(previous),snapshot_operational_deltas=deltas,inventory_sha256=sha(HERE/'settled_inventory.json'),original_files_deleted=False,old_ledgers_rewritten=False,unused_seeds_released=False))
 components=dict(source_and_retry=32,native4jobs=4*64,native_retry1=64,seed_audit_and_metadata=48,artifacts_and_review=96,margin=16)
 assert sum(components.values())==512
 save(HERE/'budget.json',dict(status='D1_full_route_allocated',stage_deadline_utc=deadline.isoformat(),original_deadline_utc=overall.isoformat(),GPU_new_seconds=0,GPU_prior_seconds='73986.009',CPU_normal_matches=8,CPU_retry_matches_max=2,CPU_normal_jobs=5,CPU_source_retry_jobs_max=1,CPU_native_retry_jobs_max=1,CPU_service_cap=5,legacy_CPU_reservations=2,new_CPU_concurrency_max=3,phase_cap_bytes=512*1024**2,total_reserved_bytes=17166275313-release+512*1024**2,cap_bytes=16*1024**3,components_MiB=components,source_session_seconds=600,native_job_session_seconds=14400,official_process_seconds=1800,replay_seconds=600,case_cap_bytes=16*1024**2,first_pair_full_recovery_and_neutrality_required=True,rest_requires_first_pair_resource_1_5_reforecast=True))
 save(HERE/'seed_candidates.json',dict(ranges=dict(native=[27961000,27961001,27961002,27961003])))
 save(HERE/'protocol.json',dict(scope='D1 R0 legal shared sensor entrance and shot gates; external events isolated',base_commit='02110139e05860998115e19b3dc70681f12cff90',source_publication_authorized=True,user_request='護衛MWS共有入口と射撃ゲートのnative検証接続',R0_unchanged=True,new_GPU=0,competition_submission=False,normal_modes=['normal','measured'],new_seed_audit_required=True,first_pair_gate=True,performance_samples_added=0))
 print(dict(status='allocated',reserved=read(HERE/'budget.json')['total_reserved_bytes'],deadline=deadline.isoformat(),retained_originals=len(pins)))
if __name__=='__main__':main()
