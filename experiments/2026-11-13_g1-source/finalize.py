"""Source CPU契約/全seed/失敗を含む全回収を成果ZIPへ固定する。"""
from datetime import datetime,timezone
import hashlib,json,zipfile
from common import HERE,ROOT,read,save,sha,stamp


def main():
 assert not (HERE/'completion.json').exists()
 check=read(HERE/'independent_check.json');assert check['status']=='passed'
 source=read(HERE/'source_completion.json');candidate=read(HERE/'candidate_manifest.json');budget=read(HERE/'budget.json')
 assert datetime.now(timezone.utc)<datetime.fromisoformat(budget['stage_deadline_utc'])
 assert source['source_SHA256']==check['source_SHA256'] and source['candidate_SHA256']==candidate['sha256']
 attempts=check['attempts'];assert len(attempts)==2 and sum(a['status']=='all_raw_independently_verified' for a in attempts)==1
 save(HERE/'execution_accounting.json',dict(status='Source_phase_closed_native_resource_reserved_but_unreleased',at=stamp(),new_Source_CPU_POST=2,
  accepted_Source=source['kernel_ref'],failed_Source='masahirotatsuta/defence-ai654',Source_retry_used=1,Source_retries_remaining=0,
  native_CPU_retry_used=0,native_CPU_retries_reserved=1,new_matches=0,new_GPU_seconds=0,learning=0,competition_submission=0,
  current_global_reserved_bytes=budget['global_reserved_bytes'],pilot_reservation_bytes=budget['new_reserved_bytes'],pilot_reservation_not_added_twice=True,
  old_CPU494_495_unresolved_and_reserved=True,normal_model_wakeups=False,Source_controller_and_SSE_finished=True))
 artifact_dir=HERE/'artifacts';artifact_dir.mkdir(exist_ok=True);target=artifact_dir/'G1_Source_20261113_review.zip'
 files={}
 # Whole current scope, including all failed/successful API raw files and frozen revision1.
 # Exclude repeated local candidate ZIP and dynamic logs; keep their originals in the study.
 for p in HERE.rglob('*'):
  if not p.is_file() or artifact_dir in p.parents or '__pycache__' in p.parts:continue
  rel=p.relative_to(HERE)
  if p.suffix in ('.lock','.saving','.pid') or rel.parts[0] in ('handoff_before',):continue
  if 'revision1_frozen' in rel.parts and p.name=='G1_candidate.zip':continue
  if p.name in ('completion.json','artifact_manifest.json','git_receipt.json'):continue
  files['study/'+str(rel)]=p
 files['selected_R0/learnerr0_v120_20261112_ready.zip']=ROOT/'submissions/learnerr0_v120_20261112_ready.zip'
 for name in ('AGENTS.md','docs/HANDOFF.md','docs/AGENT_TRANSFER.md','docs/STRATEGY_BACKLOG.md','tools/handoff_status.py'):
  files['handoff/'+name]=ROOT/name
 doc=HERE/'result.md';assert doc.exists()
 members={n:dict(bytes=p.stat().st_size,sha256=sha(p)) for n,p in files.items()}
 with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for name,p in sorted(files.items()):z.write(p,name)
  z.writestr('REVIEW_README.txt','G1実装・Source CPU契約・全seed監査のレビュー用です。外側のZIPを競技投稿しないで下さい。\nG1_candidateはlive対戦/公式制限未検証です。提出選択は同梱selected_R0の既存R0のままです。\n失敗654と確定Sourceの原票を含みます。強さの改善は未確認です。\n')
  z.writestr('members_sha256.json',json.dumps(members,ensure_ascii=False,indent=2)+'\n')
 assert target.stat().st_size<=budget['allocations_MiB']['exports']*1024**2
 with zipfile.ZipFile(target) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))
  for n,pin in members.items():assert len(z.read(n))==pin['bytes'] and hashlib.sha256(z.read(n)).hexdigest()==pin['sha256']
 save(HERE/'artifact_manifest.json',dict(path=str(target.relative_to(ROOT)),bytes=target.stat().st_size,sha256=sha(target),members=len(members)+2,all_archived_members_SHA_rechecked=True,
  candidate_included=True,selected_R0_included=True,failed_and_successful_Source_raws_included=True,failed_candidate_ZIP_original_held_in='revision1_frozen/G1_candidate.zip',competition_submission_zip=False))
 actual=sum(p.stat().st_size for p in HERE.rglob('*') if p.is_file());assert actual<budget['new_reserved_bytes']
 save(HERE/'completion.json',dict(status='G1_Agent_Source_CPU_contract_seed_audit_completed_and_exported',at=stamp(),
  source=source['kernel_ref'],source_SHA256=check['source_SHA256'],candidate_SHA256=check['candidate_SHA256'],
  local_full_deploy_cases=528,local_friend_order_color_cases=48,native_math_full_deploy_cases=528,native_math_friend_order_color_cases=48,
  exact_saved_input_replay_calls=128,strict_replay_modes=2,state_tensors=315,seed_slots_reserved=85,full_cards_bound=559,
  raw_files=check['raw_files'],raw_bytes=check['raw_bytes'],Source_POST=2,failed_Source_POST=1,Source_retry_used=1,
  native_live_matches=0,performance_samples_added=0,new_GPU_seconds=0,learning=0,competition_submission=0,selected='unchanged_R0',
  native_released=False,resource_released=False,performance_released=False,actual_phase_bytes=actual,global_reserved_bytes=budget['global_reserved_bytes'],
  stage_deadline_utc=budget['stage_deadline_utc'],original_deadline_utc=budget['original_deadline_utc'],
  independent_check_SHA256=sha(HERE/'independent_check.json'),artifact_manifest_SHA256=sha(HERE/'artifact_manifest.json'),
  verification_receipt_pins={n:sha(HERE/n) for n in ('source_completion.json','seed_binding.json','seed_audit_summary.json','seed_prePOST_closure.json','local_checks.json','execution_accounting.json','independent_check.json')}))
 print(json.dumps(read(HERE/'artifact_manifest.json'),ensure_ascii=False))

if __name__=='__main__':main()
