"""承認・seed予約を取り込むレビュー票。起動releaseとは別。"""
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
H=Path(__file__).resolve().parent;LIVE=H.parent/'2026-11-02_pmix-live-backend'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
approval=LIVE/'approval.json';budget=LIVE/'budget.json';seed=LIVE/'seed_binding.json';base=H/'release_candidate.json'
a,b,s,c=map(read,(approval,budget,seed,base))
if a.get('approved') is not True or a.get('cap_seconds')!=79200 or b.get('approved') is not True or b.get('approval_sha256')!=sha(approval) or s.get('status')!='audited_reserved' or s.get('source_archive_sha256')!=c.get('source_archive_sha256'):raise ValueError('approval/budget/seed binding mismatch')
unresolved=[]
for slug in ('defence-ai494','defence-ai495'):
 state=read(LIVE/f'runs/source_{slug}/watch_state.json')
 if state.get('remote_status') not in ('complete','error','cancelAcknowledged') or state.get('all_api_recovered') is not True:unresolved.append(slug)
out={'schema':'pmix-release-candidate-v2','status':'approved_budget_and_seed_review_only','prior_candidate_sha256':sha(base),'source_ref':c['source_ref'],'source_version':c['source_version'],'source_archive_sha256':c['source_archive_sha256'],'source_gate_sha256':c['source_gate_sha256'],'approval_sha256':sha(approval),'budget_sha256':sha(budget),'seed_binding_sha256':sha(seed),'gpu_cap_seconds':a['cap_seconds'],'retention_cap_bytes':b['retention_cap_bytes'],'retention_reserved_bytes':b['total_reserved_bytes'],'template_sha256_by_role':c['template_sha256_by_role'],'unresolved_old_attempts':unresolved,'executable_notebooks_bound':False,'paired_gate_plan_frozen':False,'prepost_live_quota_slots_checked':False,'initial_pair_real_integration_verified':False,'launch_ready':False,'created_utc':datetime.now(timezone.utc).isoformat()}
p=H/'release_candidate_v2.json'
if p.exists():raise FileExistsError(p)
p.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False))
