"""最終選択ZIPと新CPU原票・統計・main精算の独立再照合。POST/MLなし。"""
import ast,json,subprocess,sys,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp

def inventory(arc):
 inv=read(arc/'inventory.json')
 assert set(inv)=={str(p.relative_to(arc)) for p in arc.rglob('*') if p.is_file() and p!=arc/'inventory.json'}
 for n,pin in inv.items():assert (arc/n).stat().st_size==pin['bytes'] and sha(arc/n)==pin['sha256']
 partial=[]
 for file in (arc.parent/'partial_downloads').glob('*/partial_inventory.json'):
  values=read(file)
  for name,pin in values.items():assert (file.parent/name).stat().st_size==pin['bytes'] and sha(file.parent/name)==pin['sha256']
  partial.append({'inventory_sha256':sha(file),'bytes':sum(v['bytes'] for v in values.values()),'files':len(values)})
 return {'preserved_partials':partial,'inventory_sha256':sha(arc/'inventory.json'),'raw_files':len(inv),'raw_bytes':sum(x['bytes'] for x in inv.values())}

def main():
 ready=read(HERE/'zip_readiness.json');package=ready['package'];selected=ready['selected_arm'];assert selected in ('R0','Pmix') and ready['competition_submission'] is False
 path=Path(package['path']);desktop=Path(package['desktop_path']);assert path.read_bytes()==desktop.read_bytes() and sha(path)==package['sha256'] and path.stat().st_size<64000000
 with zipfile.ZipFile(path) as z:
  assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==13
  assert all(Path(n).name==n for n in z.namelist())
  funcs={n.name for n in ast.parse(z.read('__init__.py')).body if isinstance(n,ast.FunctionDef)};assert {'getUserAgentClass','getUserAgentModelConfig','isUserAgentSingleAsset','getUserPolicy'}<=funcs
  for n in z.namelist():
   if n.endswith('.py'):ast.parse(z.read(n),feature_version=(3,10))
 mainroot=ROOT/'experiments/2026-11-02_pmix-live-backend';assert read(mainroot/'main_completion.json')['status']=='main_recovered_verified_and_settled'
 assert sha(ROOT/'experiments/2026-11-02_pmix-gpu2-release/main_gate.json')==read(mainroot/'main_completion.json')['main_gate_sha256']
 assert sha(HERE/'main_proof.json')==read(HERE/'full_future_budget.json')['main_proof_sha256']
 versions=[];reports=[];phases=[]
 for phase in ('resource','exploration','confirmation'):
  root=ROOT/'experiments'/('2026-11-04_pmix-cpu-'+phase)
  if not root.exists():continue
  done=read(root/'completion.json');state=read(root/'state.json');assert not state['active_attempts'] and done['all_old_versions_recovered'] and done['canonical_match_errors']==0
  code="""import sys,json
from pathlib import Path
root=Path(sys.argv[1]);sys.path.insert(0,str(root))
from common import read
from audit import verify
state=read(root/'state.json');count=0
for item in state['jobs'].values():
 if item.get('accepted_attempt'):
  a=root/item['accepted_attempt'];assert verify(a)==read(a/'job01/recovery_report.json');count+=item['verified_matches']
print(json.dumps({'matches':count}))
"""
  r=subprocess.run([sys.executable,'-B','-c',code,str(root)],cwd=ROOT,text=True,capture_output=True)
  if r.returncode:raise RuntimeError('CPU independent re-audit failed: '+phase)
  assert json.loads(r.stdout)['matches']==done['verified_matches'];phases.append({'phase':phase,'matches':done['verified_matches'],'status':done['status']})
  for item in state['jobs'].values():
   for n in item['attempts']:
    a=root/n;assert read(a/'watch_state.json')['status'] in ('complete','failed');versions.append({'attempt':str(a.relative_to(ROOT)),**inventory(a/'job01/recovered')})
  if phase!='resource':
   sys.path.insert(0,str(HERE/'implementation'));from evaluate import evaluate
   rows=read(root/'verified_rows_all.json');cards=read(root/'implementation/plan.json')['cards']
   for stage in ('main','guard'):
    ss=[x for x in rows if x['stage']==stage];expected=[x for x in cards if x['stage']==stage]
    if len(ss)==len(expected):
     report=evaluate(ss,cards,'Pmix',phase,stage);assert report==read(root/(stage+'_gate.json'));reports.append(report)
 for folder in HERE.glob('publication*'):
  if folder.is_dir() and (folder/'job01/post_once.lock').exists():
   assert (folder/'completion.json').exists() or (folder/'failure.json').exists();versions.append({'attempt':str(folder.relative_to(ROOT)),**inventory(folder/'job01/recovered')})
 if selected=='R0':
  from export_selected import baseline_audit
  proof,audits=baseline_audit();assert sum(x['verified_matches'] for x in audits)==7 and sha(path)==proof['package']['zip_sha256']
 else:
  sys.path.insert(0,str(HERE/'implementation'));from evaluate import final_decision
  assert final_decision(reports,'Pmix').startswith('statistical_candidate')
  final=read(ROOT/'experiments/2026-11-04_pmix-final-zip/completion.json');assert final['status']=='submission_zip_offline_verified' and final['verified_matches']==7 and final['canonical_match_errors']==0 and final['package']['zip_sha256']==sha(path)
 from metadata_budget import check
 metadata=check()
 out={'status':'selected_zip_and_new_cpu_originals_independently_verified','selected':selected,'package':package,'phases':phases,'reports':reports,'raw_versions':versions,'raw_files':sum(v['raw_files'] for v in versions),'raw_bytes':sum(v['raw_bytes'] for v in versions),'main_completion_sha256':sha(mainroot/'main_completion.json'),'main_settlement_sha256':sha(mainroot/'main_independent_verification.json'),'metadata':metadata,'prior_exact_zip_seven_inherited':selected=='R0','new_final_zip_matches':7 if selected=='Pmix' else 0,'old_cpu_494_495_excluded_from_fresh_scope':True,'competition_submission':False,'at':stamp()}
 save(HERE/'final_independent_verification.json',out);print(json.dumps({k:out[k] for k in ('status','selected','raw_files','raw_bytes')}))
if __name__=='__main__':main()
