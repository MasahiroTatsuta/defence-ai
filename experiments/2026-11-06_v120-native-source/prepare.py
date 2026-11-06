"""旧予算原本を変更せず、全将来予約とnative限定の実行権限を固定。"""
from datetime import datetime,timezone,timedelta
from common import HERE,ROOT,read,save,sha,stamp
from build import DESIGN

def main():
 assert read(HERE/'seed_binding.json')['status']=='audited_reserved'
 b=read(DESIGN/'full_pipeline_budget.json');c=read(DESIGN/'closure_reaudit.json')
 assert sha(ROOT/'experiments/2026-11-04_pmix-cpu-plan/full_future_budget.json')==b['parent_budget_sha256']
 assert b['total_reserved_bytes']==sum(b['retained_components'].values())+sum(b['new_components'].values()) and b['total_reserved_bytes']<=b['cap_bytes']
 # 設計が監査済みの原票を再照合。保管済み全予約は削らない。
 for name,pin in read(DESIGN/'design_manifest.json')['files_sha256'].items():assert sha(DESIGN/name)==pin,name
 if not (HERE/'clock.json').exists():
  started=datetime.fromtimestamp((HERE/'common.py').stat().st_mtime,timezone.utc)
  save(HERE/'clock.json',dict(started_utc=started.isoformat(),deadline_utc=(started+timedelta(hours=192)).isoformat(),hours=192,start_basis='earliest execution-preparation file mtime; never reset on retry/restart'))
 save(HERE/'authorization.json',dict(status='authorized_native_connection',user_request='完全seed監査・Source固定とnative検証接続',scope=['private immutable native Source','first R0 normal/measured pair','remaining native10 only after full recovery/independent first-pair gate'],
  performance240_and_confirmation540_launch=False,resource30_launch=False,new_GPU_seconds=0,at=stamp()))
 save(HERE/'budget_activation.json',dict(status='activated_within_existing_16GiB_cap',at=stamp(),design_budget_sha256=sha(DESIGN/'full_pipeline_budget.json'),closure_proof_sha256=sha(DESIGN/'closure_reaudit.json'),
  reserved_bytes=b['total_reserved_bytes'],cap_bytes=b['cap_bytes'],all_future_stages_reserved=True,old_budget_and_STOP_unchanged=True,new_GPU_seconds=0,
  current_launch_scope='private Source and native12',failure_shared_bytes=b['new_components']['shared_failure_and_nonresponse_retry']))
 cards={c['card_id']:c for c in read(DESIGN/'cards.json')}
 jobs=[]
 for j in read(DESIGN/'jobs.json')[:3]:
  assert j['phase']=='neutrality'
  # 再生専用の600秒×caseも時間上界へ加える。1800秒の公式対戦制限は維持。
  jobs.append(dict(j,cards=[cards[n] for n in j['cards']],session_seconds=j['notebook_session_seconds'],output_cap_bytes=j['all_raw_cap_bytes']-256*1024,
     replay_seconds_each=600,execution_upper_seconds=j['normal_execution_seconds']+len(j['cards'])*600))
 save(HERE/'plan.json',dict(scope='native12_only',jobs=jobs,source_job=dict(id='source',cards=[],session_seconds=3600,output_cap_bytes=8*1024**2,all_raw_cap_bytes=16*1024**2-128*1024),performance_samples_added=0))
 # 正常native上界6h20m（先頭後に残2job並行）、旧予定5hから80分増。
 # 全体の未配分4hから80分を拘束し、stage hard12h/global192hは不変。
 native_upper=jobs[0]['execution_upper_seconds']+max(j['execution_upper_seconds'] for j in jobs[1:])
 save(HERE/'replay_time_allocation.json',dict(native_upper_seconds=native_upper,old_normal_native_seconds=18000,
  unassigned_four_hours_debit_seconds=max(0,native_upper-18000),unassigned_remaining_seconds=14400-max(0,native_upper-18000),global_192h_unchanged=True,
  stage_hard_12h_unchanged=True,replay_timeout_not_official_match_timeout=True))
 print(dict(status='native_scope_prepared',jobs=len(jobs),matches=sum(len(j['cards']) for j in jobs),reserved=b['total_reserved_bytes']))

if __name__=='__main__':main()
