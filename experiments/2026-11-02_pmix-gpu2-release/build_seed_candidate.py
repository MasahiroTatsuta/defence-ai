"""過去監査の原本・新規差分・Source497内のseedを再照合する。

予約や実行許可は行わず、暫定票だけを作成する。
"""
import csv,gzip,hashlib,json,subprocess,zipfile
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
audits=[ROOT/'experiments/2026-11-02_pmix-audit/seed_audit.json.gz',ROOT/'experiments/2026-11-02_pmix-native-prep/seed_audit.json.gz']
expected=[{'smoke':[27810000,27810003],'training':[27812000,27814047],'resource':[27820000,27820009],'exploration':[27821000,27821019],'confirmation':[27822000,27822044],'zip':[27823000,27823006],'replay':[27824000,27824001]},{'independent_route':[27810004,27810011]}]
reports=[];old=set();errors=[]
for path,ranges in zip(audits,expected):
 raw=path.read_bytes();data=json.loads(gzip.decompress(raw));old.update(data['input_sha256'])
 if data['status']!='passed' or data['collision'] or data['errors'] or data['candidate_ranges']!=ranges:raise ValueError('historical seed audit differs')
 changed=[]
 for name,pin in data['input_sha256'].items():
  p=ROOT/name
  if not p.is_file() or sha(p.read_bytes())!=pin:changed.append(name)
 if changed:errors.append({'audit':str(path.relative_to(ROOT)),'changed_or_missing':changed})
 reports.append({'audit':str(path.relative_to(ROOT)),'sha256':sha(raw),'pinned_files_checked':len(data['input_sha256']),'changed_or_missing':len(changed)})
cmd=['rg','--files','--hidden','experiments']
for name in ('config.json','cards.json','cards.csv','metrics.json','*spec*.json','*plan*.json','*seed*.json','campaign.json','preparation.json','job.json'):cmd+=['-g',name]
names=subprocess.check_output(cmd,cwd=ROOT,text=True).splitlines()
planned_prefixes=('experiments/2026-11-02_pmix-pipeline/candidate/','experiments/2026-11-02_pmix-native-prep/candidate/','experiments/2026-11-02_pmix-native-prep/candidate_v1_before_independent_route/')
planned_exact={'experiments/2026-11-02_pmix-live-backend/parallel_plan.json'}
delta={};unexpected=[]
for name in sorted(set(names)-old):
 p=ROOT/name;delta[name]=sha(p.read_bytes())
 if not name.startswith(planned_prefixes) and name not in planned_exact:unexpected.append(name)
allowed_new_bundles={'experiments/2026-11-02_pmix-gpu2-release/bundles/pmix_sources_input.zip','experiments/2026-11-02_pmix-gpu2-release/bundles/pmix_sources.zip'} | {'experiments/2026-11-02_pmix-pipeline/bundles/'+n for n in ('pmix_preview.zip','pmix_preview_v2.zip','pmix_preview_v3.zip','pmix_preview_v4.zip')}
for p in sorted((ROOT/'experiments').glob('*/bundles/*.zip')):
 name=str(p.relative_to(ROOT))
 if name not in old:
  delta[name]=sha(p.read_bytes())
  if name not in allowed_new_bundles:unexpected.append(name)
# 実行原票はignore対象なので別に調べ、Source以外の新規試行があれば再監査を要求。
run_root=ROOT/'experiments/2026-11-02_pmix-live-backend/runs';unexpected_runs=[]
for p in run_root.glob('*/job01/execution.json'):
 e=json.loads(p.read_bytes())
 if e.get('kind') not in ('sources','sources_input'):unexpected_runs.append(str(p.relative_to(ROOT)))
source=H/'bundles/pmix_sources_input.zip';reference=json.loads((H/'source_input_reference.json').read_bytes())
if sha(source.read_bytes())!=reference['archive']['sha256']:raise ValueError('Source archive changed')
seeds={}
with zipfile.ZipFile(source) as z:
 for name,want in (('smoke/Ctrain/config.json',27810000),('smoke/Pmix/config.json',27810000),('route/Pmix0/config.json',27810004),('route/Pmix4/config.json',27810004)):
  data=json.loads(z.read(name));args=data['match_maker_args'];actual=(args['seed'],args['pool']['seed'])
  if actual!=(want,want):raise ValueError('Source seed differs: '+name)
  seeds[name]={'match_maker_seed':actual[0],'pool_seed':actual[1]}
out={'status':'candidate_reaudited_not_reserved' if not (errors or unexpected or unexpected_runs) else 'incomplete', 'historical_audits':reports,'expected_ranges':expected,'new_scoped_file_sha256':delta,'unexpected_new_scoped_files':unexpected,'unexpected_new_run_originals':unexpected_runs,'source_archive_sha256':reference['archive']['sha256'],'source_seeds':seeds,'scope_limit':'same tracked/visible JSON/CSV and bundle scope as previous audits; unlisted logs and unknown C++ RNG are not proven','reservation_created':False,'launch_ready':False}
p=H/'seed_preflight_candidate.json'
if p.exists():raise FileExistsError(p)
p.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:v for k,v in out.items() if k!='new_scoped_file_sha256'}))
