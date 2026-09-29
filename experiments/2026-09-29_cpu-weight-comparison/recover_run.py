"""保存版2のCPU未完了実行を回収・照合。引数はfetch_kernel.pyと並列取得で保存したinventory.json付き出力先。"""
import ast,copy,gzip,hashlib,json,math,pathlib,shutil,sys
root=pathlib.Path.cwd();source=pathlib.Path(sys.argv[1]).resolve();raw=source/'files/cpu_weights_20260929T063448Z_a7bf8a';here=root/'experiments/2026-09-29_cpu-weight-comparison'
read=lambda p:json.loads(p.read_text());sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
meta=read(source/'kernel-metadata.json');assert meta['ref']=='masahirotatsuta/defence-ai8' and meta['currentVersionNumber']==2 and not meta['enableGpu'] and not meta['enableInternet']
def codes(p):return [''.join(c['source']) for c in read(p)['cells'] if c['cell_type']=='code']
assert codes(source/'defence-ai8.ipynb')==codes(root/'kaggle_nb/notebooks/cpu_weight_comparison.ipynb')
s=read(raw/'summary.json');spec=read(raw/'comparison_spec.json');assert spec==read(here/'manifest.json')==s['comparison'];assert s['status']=='failed' and len(s['matches'])==33 and s['error_matches']==1
base=next(ast.literal_eval(n.value) for n in ast.parse(codes(source/'defence-ai8.ipynb')[0]).body if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='SPEC')
for name,d in spec['helper_sha256'].items():assert sha(raw/'helpers'/name)==d
for name,d in base['base_files'].items():assert sha(raw/'payload'/name)==d
for name,d in base['agent_files'].items():
 if name not in ('model.pth','checkpoint.json'):assert sha(raw/'payload/eval/SubmissionAgent'/name)==d
for c,m in spec['weight_manifest']['candidates'].items():assert sha(raw/'weights_input'/m['file'])==m['sha256']
assert sha(raw/base['zip_name'])==base['zip_sha256']
sys.path.insert(0,str(raw/'helpers'))
from check_outputs import check_outputs,check_pair
from check_result import check_result
metrics=[]
for i,row in enumerate(s['matches']):
 assert [row[k] for k in ('phase','seed','color','opponent','candidate')]==spec['schedule'][i]
 p=raw/row['directory'];result=check_result(p,row['color']);assert all(row[k]==v for k,v in result.items())
 checked=check_outputs(p,row);assert all(row[k]==v for k,v in checked.items())
 assert read(p/'agent_manifest.json')['model.pth']==row['weight_sha256']==spec['weight_manifest']['candidates'][row['candidate']]['sha256']
 metrics.append(result)
 if (i+1)%10==0:print('verified',i+1,'matches',flush=True)
for pair in s['paired_checks']:
 paths={r['candidate']:raw/r['directory'] for r in s['matches'] if all(r[k]==pair[k] for k in ('phase','seed','color','opponent'))}
 assert len(paths)==3
 for c in ('A26','B42'):assert check_pair(paths['L50'],paths[c])
failed=raw/'matches'/s['active_match'];r=check_result(failed,'Blue');metrics.append(r)
try:check_outputs(failed,dict(r,seed=26092911,variant='A'))
except AssertionError:pass
else:raise AssertionError('failure did not reproduce')
assert s['active_match']=='evaluation_BenchMark_26092911_Blue_B42'
seen={};last=None;events=[];first=None
for line in gzip.open(failed/'trace.jsonl.gz','rt'):
 state=json.loads(line)['state'];first=first or state
 new={n:m for n,m in state['missiles'].items() if n not in seen};seen.update(new)
 if last:
  spent={n:a['remaining_missiles']-state['fighters'][n]['remaining_missiles'] for n,a in last['fighters'].items() if a['remaining_missiles']!=state['fighters'][n]['remaining_missiles']}
  if sum(spent.values())!=len(new):events.append(dict(start=last['time'],end=state['time'],spent=spent,new=list(new),fighters={n:{'alive_before':last['fighters'][n]['alive'],'alive_after':state['fighters'][n]['alive'],'altitude_before':-last['fighters'][n]['pos'][2],'altitude_after':-state['fighters'][n]['pos'][2]} for n in spent}))
 last=state
assert len(events)==1 and events[0]['spent']=={'Blue/BlueF1':1} and events[0]['new']==[]
report=dict(status='recovered_incomplete',kernel='masahirotatsuta/defence-ai8',version=2,run_id=raw.name,summary_completed=33,simulation_completed=34,simulation_errors=0,postcheck_errors=1,smoke_passed=12,evaluation_passed=21,elapsed_seconds=s['elapsed_seconds'],paired_groups_verified=len(s['paired_checks']),action_max_seconds=max(r['max_team_action_seconds'] for r in metrics),peak_rss_bytes=max(r['peak_rss_bytes'] for r in metrics),failed_card=s['active_match'],failed_card_result=r,ammo_trace_mismatch=events,adoption='not_evaluable')
archive=here/'recovered'/raw.name;weights=root/'checkpoints/2026-09-29_cpu-weight-comparison'/raw.name;inventory={}
remote_inventory=read(source/'inventory.json')
for filename in remote_inventory:
 p=source/'files'/filename
 assert sha(p)==remote_inventory[filename]['sha256']
 rel=p.relative_to(raw);is_binary=p.suffix in ('.pth','.zip','.pyc');out=(weights if is_binary else archive)/rel;out.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(p,out)
 inventory[str(rel)]=dict(sha256=sha(p),bytes=p.stat().st_size,stored=str(out.relative_to(root)))
assert len(inventory)==586
for name in ('defence-ai8.ipynb','kernel-metadata.json','kernel-log.txt','kernel-log.json'):shutil.copyfile(source/name,archive/name)
(here/'recovery_inventory.json').write_text(json.dumps(inventory,indent=2)+'\n');(here/'recovery_report.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)
