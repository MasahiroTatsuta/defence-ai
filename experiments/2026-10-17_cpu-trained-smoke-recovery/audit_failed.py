"""失敗した274の全原票を監査。合格へ変換せず、実測と保守時間の違反を記録。"""
import ast,gzip,json,math,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];RUNTIME=ROOT/'experiments/2026-10-17_cpu-trained-smoke-retry1'
sys.path.insert(0,str(RUNTIME))
from pool_data import read,save,sha
from recover import codes
from audit import verify_stream

def audit_failed(number=3):
 spec=read(RUNTIME/'campaign.json');job=spec['jobs'][number-1];dest=RUNTIME/f'job{number:02d}';archive=dest/'recovered'
 meta=read(archive/'metadata.json');status=read(archive/'status.json');inv=read(archive/'inventory.json')
 if status['status']!='error' or meta['currentVersionNumber']!=1 or not meta['isPrivate']:raise ValueError('not original failed version')
 if meta['dockerImage']!=spec['docker_image'] or any(meta[k] is not False for k in ('enableGpu','enableTpu','enableInternet')):raise ValueError('CPU environment mismatch')
 refs=set(spec['kernel_inputs'])|{read(RUNTIME/'job01/recovery_report.json')['kernel_ref']}
 if set(meta['kernelDataSources'])!=refs or meta['datasetDataSources']!=[spec['dataset_input']]:raise ValueError('Input mismatch')
 if codes(read(archive/'notebook.ipynb'))!=codes(read(ROOT/job['notebook'])):raise ValueError('actual code mismatch')
 names={str(p.relative_to(archive)) for p in archive.rglob('*') if p.is_file() and p!=archive/'inventory.json'}
 if set(inv)!=names:raise ValueError('missing raw files')
 for name,item in inv.items():
  p=archive/name
  if not p.resolve().is_relative_to(archive.resolve()) or sha(p)!=item['sha256'] or p.stat().st_size!=item['bytes']:raise ValueError('raw inventory mismatch')
 listed=read(archive/'output-list.json')
 if {'files/'+(r.get('fileName') or r['fileNameNullable']) for r in listed}!={n for n in inv if n.startswith('files/')}:raise ValueError('not all API outputs recovered')
 root,=(archive/'files').glob(job['run_prefix']+'*');inner=root/'run'
 if read(root/'campaign.json')!=spec or read(inner/'binding.json')!=spec['cpu_binding'] or read(inner/'job.json')!=job:raise ValueError('execution binding mismatch')
 if read(root/'environment.json')!=spec['bundle_environment']:raise ValueError('native environment mismatch')
 for name,pin in spec['helpers_sha256'].items():
  if sha(root/'helpers'/name)!=pin:raise ValueError('native helper mismatch')
 ns={'__name__':'failed_raw_auditor'};exec((root/'helpers/check_result.py').read_text(),ns)
 matches=[];violations=[];initial={}
 done_groups=[g for g in job['blocks'] if all((inner/'matches'/c['card_id']/'0/validation_results.json').exists() for c in g)]
 for card in [c for group in done_groups for c in group]:
  path=inner/'matches'/card['card_id'];m=read(path/'metrics.json');r=read(path/'0/validation_results.json')
  ns['check_result'](path,card)
  if not m['completed'] or m['failure'] is not None or m['card']!=card or m['live_nr1'] or m['adapter_opponent']:raise ValueError('battle failure/candidate mismatch')
  for item in m['streams']:verify_stream(path/item['file'],item['rows'],item['bytes'],item['sha256'])
  t=read(path/'trace_manifest.json');truth=read(path/'truth_manifest.json');s=truth['events']
  verify_stream(path/'trace.jsonl.gz',t['frames'],t['uncompressed_bytes'],t['trace_sha256']);verify_stream(path/'truth_events.jsonl.gz',s['rows'],s['bytes'],s['sha256'])
  if not t['completed'] or not truth['completed']:raise ValueError('incomplete trace')
  reset=[];cold=dict(Red=0,Blue=0);calls=0
  with gzip.open(path/'common.jsonl.gz','rt') as f:
   for line in f:
    row=json.loads(line)
    if row['kind'] in ('invalid_nn','policy_failure'):raise ValueError('invalid native NN')
    if row['kind']=='reset_rng':reset.append(row['rng'])
    if row['kind']=='policy' and row['policy_kind']=='L50' and not row['done']:
     calls+=1;fw=row['forward']
     if not fw['valid'] or fw['hidden_elements']!=512 or sum(fw['counts'].values())!=37:raise ValueError('invalid logits/hidden')
     color=next(c for c in cold if row['agent'].startswith(c));cold[color]+=bool(row['cold_model'])
  expected_cold={card['color']} if card['opponent']!='FrozenL50' else {'Red','Blue'}
  if len(reset)!=1 or cold!={c:int(c in expected_cold) for c in cold}:raise ValueError('cold/reset mismatch')
  initial.setdefault(card['block_id'],[]).append({k:m[k] for k in ('python_version','python_executable','cpu_identity','cpu_affinity','worker_session','torch_config','torch_threads','torch_interop_threads','initial_rng')}|dict(initial_physical=t['initial_state_sha256'],config=t['config_sha256'],reset_rng=reset[0]))
  for color in ('Red','Blue'):
   for index,v in enumerate(m['conservative_team_seconds'][color]):
    if not math.isfinite(v) or v<0:raise ValueError('invalid time record')
    if v>=3:violations.append(dict(card_id=card['card_id'],color=color,step_index=index,conservative_seconds=v,actual_action_seconds=m['team_action_seconds'][color][index]))
  base=spec['cpu_binding']['c0_members'];expected=dict(base)
  if card['variant'] in ('A','B'):
   candidate=spec['cpu_binding']['trained'][card['variant']];expected['model.pth']=candidate['checkpoint']['sha256']
   import hashlib
   blob=(json.dumps(candidate['checkpoint'],sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2)+'\n').encode();expected['checkpoint.json']=hashlib.sha256(blob).hexdigest()
  if m['projection_sha256']!={'PoolFocal':expected,'PoolOpponent':base}:raise ValueError('wrong model projection')
  detail,=r['details'].values()
  matches.append(dict(card=card,scores=detail['scores'],win=r['win'],loss=r['loss'],draw=r['draw'],cold_loads=cold,nn_calls=calls,
   max_seconds=max(max(a) for a in m['team_action_seconds'].values()),max_conservative_seconds=max(max(a) for a in m['conservative_team_seconds'].values()),rss_bytes=m['peak_rss_bytes']))
 if any(any(i!=items[0] for i in items[1:]) for items in initial.values()) or not violations:raise ValueError('same CPU/raw time failure not reproduced')
 state=read(inner/'summary.json')
 if 'conservative cold/native/recording action time exceeds limit' not in state['failure']:raise ValueError('unclassified failure')
 unstarted=[c for group in job['blocks'] for c in group if not (inner/'matches'/c['card_id']).exists()]
 violated={v['card_id'] for v in violations}
 qualifying=sum(len(g) for g in done_groups if not any(c['card_id'] in violated for c in g))
 if state['native_verified_matches']!=qualifying:raise ValueError('prior qualified count mismatch')
 result=dict(status='failed_conservative_timing_all_raw_verified',job=number,completed_matches=len(matches),verified_matches=qualifying,
  kernel_ref=meta['ref'],kernel_id=meta['id'],version=1,matches=matches,timing_violations=violations,
  raw_files=len(inv),raw_bytes=sum(v['bytes'] for v in inv.values()),api_output_files=len(listed),archive_inventory_sha256=sha(archive/'inventory.json'),
  unstarted_cards=unstarted,performance_samples_added=0,battle_program_errors=0,
  unknown='old metrics have no component wall-clock breakdown; actual diagnostic-inclusive latency cannot be reconstructed or certified below 3s')
 save(HERE/f'job{number:02d}_failure_audit.json',result);return result
if __name__=='__main__':print(json.dumps({k:v for k,v in audit_failed().items() if k not in ('matches','unstarted_cards')},ensure_ascii=False,indent=2))
