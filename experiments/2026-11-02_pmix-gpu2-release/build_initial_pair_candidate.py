"""初回2群のレビュー用カード。slug・起動許可・POST原本は作成しない。"""
import hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1]
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
release=read(H/'release_candidate.json');seed=read(H/'seed_preflight_candidate.json');old=ROOT/'experiments/2026-10-29_o1-raw-live-v4/runs/002_smoke/spec.json';base=read(old)
if release['schema']!='pmix-release-candidate-v1' or seed['status']!='candidate_reaudited_not_reserved' or release['source_archive_sha256']!=seed['source_archive_sha256']:raise ValueError('review candidates differ')
cards=[]
for role in ('Ctrain','Pmix'):
 template=H/f'notebook_{role}_source497_v2.ipynb';doc=read(template);assert 'UNBOUND TEMPLATE' in doc['cells'][0]['source']
 if sha(template)!=release['template_sha256_by_role'][role]:raise ValueError('template SHA differs')
 cards.append({'role':role,'seed_first':27810000,'seed_last':27810003,'minimum_completed_matches':4,'minimum_optimizer_updates':32,'lease_seconds':3300,'gpu_model':'NvidiaTeslaT4','template':str(template.relative_to(ROOT)),'template_sha256':sha(template),'slug':None})
out={'schema':'pmix-initial-pair-candidate-v1','status':'review_only_not_prepared_for_post','source_ref':'masahirotatsuta/defence-ai497','source_version':1,'source_sha256':release['source_archive_sha256'],'kernel_inputs_candidate':['masahirotatsuta/defence-ai497','masahirotatsuta/defence-ai270','masahirotatsuta/defence-ai401'],'input_versions_require_live_check':True,'dataset_input_candidate':base['dataset_input'],'gpu_image_candidate':base['gpu_image'],'initial_zip_sha256':base['initial_zip_sha256'],'initial_weight_sha256':base['initial_weight_sha256'],'previous_input_spec_sha256':sha(old),'release_candidate_sha256':sha(H/'release_candidate.json'),'seed_candidate_sha256':sha(H/'seed_preflight_candidate.json'),'cards':cards,'launch_authorized':False,'paired_gate_plan_frozen':False}
p=H/'initial_pair_candidate.json'
if p.exists():raise FileExistsError(p)
p.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,ensure_ascii=False,indent=2))
