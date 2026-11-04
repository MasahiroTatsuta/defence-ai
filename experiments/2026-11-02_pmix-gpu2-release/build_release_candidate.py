"""Source・seed・予算を束ねたレビュー専用候補票。起動票を生成しない。"""
import hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];LIVE=H.parent/'2026-11-02_pmix-live-backend'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
source=H/'source497_template_binding_v2.json';seed=H/'seed_preflight_candidate.json';budget=H/'budget_extension_proposal.json';gate=LIVE/'runs/source_input_defence-ai497/source_gate.json'
s=read(source);a=read(seed);b=read(budget);g=read(gate)
if s['source_archive_sha256']!=a['source_archive_sha256'] or g['source_archive_sha256']!=s['source_archive_sha256'] or sha(gate)!=s['source_gate_sha256'] or a['status']!='candidate_reaudited_not_reserved' or b['status']!='proposal_not_approved':raise ValueError('candidate inputs disagree')
history=ROOT/'experiments/2026-10-29_o1-raw-cpu-plan/completion.json';verification=ROOT/'experiments/2026-10-29_o1-raw-cpu-plan/final_independent_verification.json'
if read(history)['gpu_total_seconds']!=39120.573 or read(history)['final_independent_verification_sha256']!=sha(verification):raise ValueError('historical GPU record mismatch')
out={'schema':'pmix-release-candidate-v1','status':'review_only_not_launch_authorized','source_ref':s['source_ref'],'source_version':s['source_version'],'source_archive_sha256':s['source_archive_sha256'],'source_binding_sha256':sha(source),'seed_candidate_sha256':sha(seed),'budget_proposal_sha256':sha(budget),'source_gate_sha256':sha(gate),'historical_completion_sha256':sha(history),'historical_verification_sha256':sha(verification),'gpu_historical_seconds':39120.573,'initial_roles':['Ctrain','Pmix'],'lease_per_initial_role_seconds':3300,'future_reserved_seconds':32160,'study_upper_seconds':77880.573,'proposed_gpu_cap_seconds':79200,'proposed_retention_bytes':b['proposed_total_retention_bytes'],'proposed_retention_cap_bytes':b['proposed_cap_bytes'],'template_sha256_by_role':s['notebook_sha256_by_role'],'old_unresolved':['defence-ai494','defence-ai495'],'seed_reserved':False,'approval_received':False,'executable_notebooks_bound':False,'paired_gate_plan_frozen':False,'live_quota_slots_checked':False,'launch_ready':False}
p=H/'release_candidate.json'
if p.exists():raise FileExistsError(p)
p.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
