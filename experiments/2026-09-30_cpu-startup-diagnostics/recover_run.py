"""defence-ai9保存版2を回収・照合。引数はinventory.json付き取得先。"""
import ast,hashlib,json,pathlib,shutil,sys
ROOT=pathlib.Path(__file__).resolve().parents[2]
HERE=pathlib.Path(__file__).resolve().parent
RUN='cpu_weights_resume_20260929T124741Z_beb663'
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def codes(p):return [''.join(c['source']) for c in read(p)['cells'] if c['cell_type']=='code']
def main(source):
 raw=source/'files'/RUN;s=read(raw/'summary.json');spec=read(raw/'comparison_spec.json');meta=read(source/'kernel-metadata.json')
 assert meta['ref']=='masahirotatsuta/defence-ai9' and meta['currentVersionNumber']==2 and not meta['enableGpu'] and not meta['enableInternet']
 assert codes(source/'defence-ai9.ipynb')==codes(ROOT/'kaggle_nb/notebooks/cpu_weight_resume.ipynb')
 assert spec==read(ROOT/'experiments/2026-09-29_cpu-weight-resume/manifest.json') and spec['revision']==3
 assert s['status']=='failed' and len(s['matches'])==81 and s['error_matches']==1 and s['inherited_matches']==33
 base=next(ast.literal_eval(n.value) for n in ast.parse(codes(source/'defence-ai9.ipynb')[0]).body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='SPEC')
 for n,h in spec['helper_sha256'].items():assert sha(raw/'helpers'/n)==h,n
 for n,h in base['base_files'].items():assert sha(raw/'payload'/n)==h,n
 for n,h in base['agent_files'].items():assert sha(raw/'payload/eval/SubmissionAgent'/n)==h,n
 for m in spec['weight_manifest']['candidates'].values():assert sha(raw/'weights_input'/m['file'])==m['sha256']
 assert sha(raw/base['zip_name'])==base['zip_sha256']
 sys.path.insert(0,str(raw/'helpers'))
 from check_result import check_result
 from check_outputs import check_outputs,check_pair
 from replay_check import check_replay
 from analyze_weights import analyze
 old=ROOT/'experiments/2026-09-29_cpu-weight-comparison/recovered'/spec['resume']['run_id']
 assert s['matches'][:33]==read(old/'summary.json')['matches']
 for i,row in enumerate(s['matches']):
  assert [row[k] for k in ('phase','seed','color','opponent','candidate')]==spec['schedule'][i]
  p=raw/row['directory'];checked=dict(check_result(p,row['color']),**check_outputs(p,row))
  assert all(row[k]==v for k,v in checked.items()),p.name
  assert read(p/'agent_manifest.json')['model.pth']==row['weight_sha256']==spec['weight_manifest']['candidates'][row['candidate']]['sha256']
  if (i+1)%10==0:print('verified',i+1,'/81',flush=True)
 for pair in s['paired_checks']:
  group={r['candidate']:raw/r['directory'] for r in s['matches'] if all(r[k]==pair[k] for k in ('phase','seed','color','opponent'))}
  for name in ('A26','B42'):assert check_pair(group['L50'],group[name])
 assert len(s['paired_checks'])==27
 proof=check_replay(raw/'previous_failed_match',raw/'matches'/spec['resume']['failed_card']);assert proof==read(raw/'replay_check.json') and s['replay_verified']
 assert analyze(s,spec)==read(raw/'analysis.json') and analyze(s,spec)['primary']=='not_evaluable'
 failed=raw/'matches'/s['active_match'];assert failed.name=='evaluation_BenchMark_26092915_Blue_L50'
 m=read(failed/'metrics.json');failure,=m['action_failures'];assert failure['timeout'] and failure['team_call']==1 and failure['team']=='Blue' and failure['time_limit_seconds']==3.0
 assert 'symbolic_shapes.py' in failure['traceback'] and 'sympy' in failure['traceback']
 assert read(failed/'trace_manifest.json')['steps']==0 and read(failed/'trace_manifest.json')['completed'] is False
 assert read(failed/'0/validation_results.json')['status']=='error'
 report=dict(status='recovered_incomplete',kernel=meta['ref'],version=2,run_id=RUN,completed_matches=81,inherited=33,new_completed=48,
  smoke_completed=12,evaluation_completed=69,remaining=51,action_errors=1,elapsed_seconds=s['elapsed_seconds'],paired_groups_verified=27,
  previous_replay=proof,failed_card=failed.name,failed_wall_seconds=m['team_action_seconds']['Blue'][0],failed_cpu_seconds=m['team_action_cpu_seconds']['Blue'][0],
  failed_peak_rss_bytes=m['peak_rss_bytes'],successful_max_action_seconds=max(r['max_team_action_seconds'] for r in s['matches']),
  successful_max_rss_bytes=max(r['peak_rss_bytes'] for r in s['matches']),adoption='not_evaluable',
  diagnosis='First Blue action timed out while lazily importing symbolic_shapes/SymPy. Contributions of earlier model load and inference are not timed separately.')
 inventory={};destroot=HERE/'recovered'/RUN;binary=ROOT/'checkpoints/2026-09-30_cpu-startup-diagnostics'/RUN
 for filename,expected in read(source/'inventory.json').items():
  p=source/'files'/filename;assert sha(p)==expected['sha256'] and p.stat().st_size==expected['bytes']
  rel=p.relative_to(raw);dest=(binary if p.suffix in ('.pth','.zip','.pyc') else destroot)/rel;dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,dest)
  inventory[str(rel)]=dict(**expected,stored=str(dest.relative_to(ROOT)))
 assert len(inventory)==1333
 for name in ('defence-ai9.ipynb','kernel-metadata.json','kernel-log.txt','kernel-log.json'):shutil.copyfile(source/name,destroot/name)
 (HERE/'recovery_inventory.json').write_text(json.dumps(inventory,indent=2)+'\n');(HERE/'recovery_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
 print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)
if __name__=='__main__':main(pathlib.Path(sys.argv[1]).resolve())
