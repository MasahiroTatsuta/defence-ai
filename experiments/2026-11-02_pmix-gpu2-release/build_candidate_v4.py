"""CPU検査import修正を含むSource497 v4のレビュー票を固定。"""
import hashlib,json
from datetime import datetime,timezone
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];LIVE=H.parent/'2026-11-02_pmix-live-backend'
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
binding=read(H/'source497_template_binding_v4.json');previous=read(H/'release_candidate_v2.json');approval=LIVE/'approval.json';budget=LIVE/'budget.json';seed=LIVE/'seed_binding.json'
if read(approval).get('approved') is not True or read(budget).get('approval_sha256')!=sha(approval) or read(seed).get('status')!='audited_reserved' or binding['source_archive_sha256']!=read(seed)['source_archive_sha256']:raise ValueError('approval/source/seed differs')
out=dict(previous,schema='pmix-release-candidate-v3',status='approved_budget_and_seed_review_only',prior_candidate_sha256=sha(H/'release_candidate_v2.json'),source_binding_sha256=sha(H/'source497_template_binding_v4.json'),approval_sha256=sha(approval),budget_sha256=sha(budget),seed_binding_sha256=sha(seed),retention_reserved_bytes=read(budget)['total_reserved_bytes'],template_sha256_by_role=binding['notebook_sha256_by_role'],executable_notebooks_bound=False,paired_gate_plan_frozen=False,launch_ready=False,created_utc=datetime.now(timezone.utc).isoformat())
release=H/'release_candidate_v3.json';candidate=H/'initial_pair_candidate_v2.json'
if release.exists() or candidate.exists():raise FileExistsError('v4 review outputs already exist')
release.write_text(json.dumps(out,indent=2)+'\n')
pair=read(H/'initial_pair_candidate.json');pair['release_candidate_sha256']=sha(release)
for row in pair['cards']:
 role=row['role'];path=H/f'notebook_{role}_source497_v4.ipynb'
 if sha(path)!=binding['notebook_sha256_by_role'][role]:raise ValueError('v4 template differs')
 row['template']=str(path.relative_to(ROOT));row['template_sha256']=sha(path)
candidate.write_text(json.dumps(pair,indent=2)+'\n');print(json.dumps({'status':'review_only','release':str(release),'pair_candidate':str(candidate),'launch_ready':False}))
