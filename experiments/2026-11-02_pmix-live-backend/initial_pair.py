"""凍結済みCtrain/Pmixを2枠一括予約して初回POSTする。

承認・全旧版回収・seed/release/planが不足すればAPIアクセス前に拒否。
POST原本は先に確定し、結果不明でも予約・監視対象から外さない。
"""
import hashlib,json,os,re,shutil,subprocess,sys,time,urllib.error,urllib.request
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
from dispatcher import release_check
from transport import API,get,token,open_api
from platform_api import live_slots,listing,query
from gpu_two_epoch import assess
sys.path.insert(0,str(ROOT))
from kaggle_nb.gpu_reservation import booking_lock,collect,ReservationError

ROLES=('Ctrain','Pmix')
FUTURE_SECONDS=32160  # route 4600 + main 25760 + inspection 1800

def check_older_originals():
 from restart_policy import policy,require_watcher
 if policy(HERE):
  require_watcher(HERE);return
 for slug in ('defence-ai494','defence-ai495'):
  attempt=HERE/f'runs/source_{slug}';state_path=attempt/'watch_state.json';state=read(state_path) if state_path.exists() else {}
  if state.get('remote_status') not in ('complete','error','cancelAcknowledged') or state.get('all_api_recovered') is not True:raise ReservationError('older Source attempt not terminal and fully recovered')
  job=attempt/'job01';execution=read(job/'execution.json');request=read(job/'request.json');notebook=attempt/'notebook.ipynb'
  if not (job/'post_once.lock').is_file() or execution.get('slug')!=slug or execution.get('kind')!='sources' or execution.get('notebook_sha256')!=sha(notebook) or execution.get('spec_sha256')!=sha(attempt/'spec.json') or request.get('slug')!=OWNER+'/'+slug or request.get('enableGpu') is not False or request.get('text')!=json.dumps(read(notebook),ensure_ascii=False):raise ReservationError('older Source POST original changed')
  arc=attempt/'job01/recovered';inventory=read(arc/'inventory.json')
  if set(inventory)!={str(p.relative_to(arc)) for p in arc.rglob('*') if p.is_file() and p!=arc/'inventory.json'}:raise ReservationError('older Source inventory incomplete')
  for name,pin in inventory.items():
   p=(arc/name).resolve()
   if not p.is_relative_to(arc.resolve()) or not p.is_file() or p.stat().st_size!=pin['bytes'] or sha(p)!=pin['sha256']:raise ReservationError('older Source original changed')
  meta=read(arc/'metadata.json');status=read(arc/'status.json');outputs=read(arc/'output-list.json')
  names=[x.get('fileName') or x.get('fileNameNullable') for x in outputs]
  saved={str(Path(n).relative_to('files')) for n in inventory if Path(n).parts[0]=='files'}
  if status.get('status')!=state['remote_status'] or meta.get('ref')!=OWNER+'/'+slug or meta.get('currentVersionNumber')!=1 or len(names)!=len(set(names)) or set(names)!=saved:raise ReservationError('older Source identity/status/output differs')

def checked_plan():
 paths=[HERE/n for n in ('release.json','approval.json','budget.json','seed_binding.json','source_gate.json','initial_pair_plan.json','quota_initial.json')]
 if not all(p.is_file() for p in paths):raise ReservationError('initial release/approval/budget/seed/source/plan/quota not frozen')
 release=read(paths[0]);plan=read(paths[5])
 if release.get('schema')!='pmix-release-v1' or release.get('launch_ready') is not True or release.get('source_generation')!='source497_v4':raise ReservationError('initial release not ready')
 if release.get('initial_pair_plan_sha256')!=sha(paths[5]) or plan.get('schema')!='pmix-initial-pair-v1' or set(plan.get('jobs',{}))!=set(ROLES):raise ReservationError('initial pair plan mismatch')
 if (HERE/'initial_pair_reservation.json').exists():raise ReservationError('initial pair already reserved; resume monitoring')
 if release.get('future_gpu_seconds')!=FUTURE_SECONDS:raise ReservationError('future GPU reservation does not cover all stages')
 gateplan=ROOT/'experiments/2026-11-02_pmix-gpu2-release/paired_gate_plan.json'
 if not gateplan.is_file() or release.get('gate_plan_sha256_by_stage',{}).get('paired')!=sha(gateplan):raise ReservationError('independent paired gate plan not frozen')
 check_older_originals()
 watcher=HERE/'source_watch.pid'
 if watcher.exists():
  pid=int(watcher.read_text())
  try:command=subprocess.check_output(['ps','-p',str(pid),'-o','command='],text=True,timeout=5)
  except (OSError,subprocess.SubprocessError):command=''
  if 'run_source.py' in command:raise ReservationError('Source supervisor still running')
 prepared={}
 for role in ROLES:
  row=plan['jobs'][role];relative=Path(row['prepared'])
  if relative.is_absolute() or '..' in relative.parts:raise ReservationError('unsafe prepared path')
  a=(HERE/relative).resolve()
  if not a.is_relative_to((HERE/'prepared_pair').resolve()):raise ReservationError('prepared path outside approved area')
  for name in ('notebook.ipynb','spec.json','audit_spec.json','job01/execution.json','job01/request.json'):
   if row['sha256'].get(name)!=sha(a/name):raise ReservationError('prepared original changed')
  r,approval,budget,e,req=release_check(a,initial=True)
  if budget.get('total_reserved_bytes',0)<17022303870:raise ReservationError('full retention reservation incomplete')
  if e.get('role')!=role or e.get('lease_seconds')!=3300 or e.get('version')!=1 or e.get('all_raw_cap_bytes')!=128*1024**2:raise ReservationError('initial role/lease/output cap mismatch')
  spec=read(a/'spec.json');audit=read(a/'audit_spec.json')
  cells=read(a/'notebook.ipynb')['cells'];cell_hashes=[hashlib.sha256(''.join(c['source']).encode()).hexdigest() for c in cells]
  if (len(cells)!=4 or e.get('cell_sha256')!=cell_hashes or audit.get('cell_sha256')!=cell_hashes or req.get('id')!=0 or req.get('slug')!=OWNER+'/'+e['slug'] or req.get('newTitle')!=e['slug'] or req.get('isPrivate') is not True or req.get('enableTpu') is not False or req.get('enableInternet') is not True or req.get('language')!='python' or req.get('kernelType')!='notebook' or req.get('competitionDataSources')!=[] or req.get('modelDataSources')!=[] or req.get('dockerImage')!=spec.get('gpu_image') or req.get('sessionTimeoutSeconds')!=3300 or audit.get('kernel_ref')!=req['slug'] or audit.get('version')!=1 or audit.get('docker_image')!=req['dockerImage'] or audit.get('kernel_inputs')!=req.get('kernelDataSources') or audit.get('dataset_inputs')!=req.get('datasetDataSources') or audit.get('internet') is not True or audit.get('source_archive_sha256')!=r['source_archive_sha256']):raise ReservationError('initial request/audit mismatch')
  if not re.fullmatch(r'defence-ai\d+',e['slug']):raise ReservationError('invalid reserved slug')
  prepared[role]=(a,e,req)
 if len({prepared[x][1]['slug'] for x in ROLES})!=2:raise ReservationError('duplicate initial slug')
 # 固定済みの予定原本だけを増分監査から除き、POST前にseed監査を再検証。
 planned={str(paths[5].resolve().relative_to(ROOT.resolve())):sha(paths[5]),str(gateplan.resolve().relative_to(ROOT.resolve())):sha(gateplan)}
 for role in ROLES:
  a=prepared[role][0]
  for name in ('spec.json','audit_spec.json'):
   q=a/name;planned[str(q.resolve().relative_to(ROOT.resolve()))]=sha(q)
 sys.path.insert(0,str(ROOT/'experiments/2026-11-02_pmix-gpu2-release'))
 from reserve_seed import validate as validate_seed
 validate_seed(planned_files=planned)
 return release,plan,prepared

def preflight(release,prepared,snap,*,roles=ROLES,lease_seconds=6600,future_seconds=FUTURE_SECONDS):
 if shutil.disk_usage(ROOT).free<12*1024**3:raise ReservationError('insufficient free disk')
 verified_tls();credential=token();rows,active=live_slots(credential,snap)
 for slug in ('defence-ai494','defence-ai495'):
  from restart_policy import policy
  if policy(HERE):continue
  live=get(API+'/kernels/status?'+query(slug),credential);saved=read(HERE/f'runs/source_{slug}/job01/recovered/status.json')
  if live.get('status')!=saved.get('status') or live.get('status') not in ('complete','error','cancelAcknowledged'):raise ReservationError('older Source live status differs')
 occupied=[]
 for x in active:
  meta=get(API+'/kernels/pull?'+query(x['ref'].split('/')[-1]),credential)['metadata']
  if type(meta.get('enableGpu')) is not bool:raise ReservationError('unidentified active hardware')
  if meta['enableGpu']:occupied.append(x['ref'])
 if occupied:raise ReservationError('two GPU slots not both free')
 owned={x['ref'] for x in rows}
 if any(OWNER+'/'+prepared[r][1]['slug'] in owned for r in roles):raise ReservationError('reserved slug already exists')
 history=ROOT/'experiments/2026-10-29_o1-raw-cpu-plan/completion.json';independent=ROOT/'experiments/2026-10-29_o1-raw-cpu-plan/final_independent_verification.json'
 if sha(history)!=release['historical_completion_sha256'] or sha(independent)!=release['historical_verification_sha256'] or read(history).get('gpu_total_seconds')!=39120.573 or read(history).get('final_independent_verification_sha256')!=sha(independent):raise ReservationError('historical GPU carry changed')
 quota=get(API+'/kernels/quota',credential);baseline=read(HERE/'quota_initial.json');ledger=collect([HERE],baseline,OWNER)
 result=assess(ledger,quota,expected_epoch=baseline['quotaRefreshTime'],carry_seconds='39120.573',lease_seconds=lease_seconds,future_seconds=future_seconds,approval=read(HERE/'approval.json'),live_gpu_refs=occupied,cap_seconds=79200)
 if not result['permitted'] or result['active_gpu_refs']:raise ReservationError('GPU quota or two-slot reservation refused')
 for ref,version in release['input_versions'].items():
  m=get(API+'/kernels/pull?'+query(ref.split('/')[-1]),credential)['metadata'];s=get(API+'/kernels/status?'+query(ref.split('/')[-1]),credential)
  if m.get('ref')!=ref or m.get('currentVersionNumber')!=version or s.get('status')!='complete':raise ReservationError('Input version/status changed')
 datasets=listing('datasets',credential,snap)
 for ref,version in release['dataset_versions'].items():
  found=[x for x in datasets if x.get('ref')==ref]
  if len(found)!=1 or found[0].get('currentVersionNumber')!=version or found[0].get('isPrivate') is not True:raise ReservationError('dataset binding changed')
  state=get(API+'/datasets/status/'+ref,credential)
  if (state if isinstance(state,str) else state.get('status'))!='ready':raise ReservationError('dataset not ready')
 # 版番号だけでなく、C0/B26重みと初期ZIPを実APIから再取得しSHAを検査する。
 sys.path.insert(0,str(ROOT/'experiments/2026-11-02_pmix-gpu2-release'))
 from verify_live_inputs import main as verify_inputs
 candidate=ROOT/'experiments/2026-11-02_pmix-gpu2-release/initial_pair_candidate_v2.json'
 if release.get('input_candidate_sha256')!=sha(candidate):raise ReservationError('fixed Input candidate changed')
 evidence=verify_inputs()
 if evidence.get('status')!='read_only_inputs_verified_not_launch_authorization' or evidence.get('source_archive_sha256')!=release['source_archive_sha256'] or len(evidence.get('fixed_files',[]))!=3:raise ReservationError('fresh Input file verification failed')
 save(snap/'reservation.json',result)
 return credential

def post_prepared(stage,roles,prepared,credential):
  if (stage,tuple(roles)) not in (('initial',ROLES),('route',('Pmix-route0','Pmix-route4')),('main',ROLES)):raise ReservationError('unexpected pair stage')
  intent={'schema':'pmix-'+stage+'-pair-reservation-v1','plan_sha256':sha(HERE/(stage+'_pair_plan.json')),'created_utc':stamp(),'jobs':[{'role':role,'slug':prepared[role][1]['slug'],'execution_sha256':sha(prepared[role][0]/'job01/execution.json'),'request_sha256':sha(prepared[role][0]/'job01/request.json')} for role in roles]}
  with (HERE/(stage+'_pair_reservation.json')).open('x') as f:json.dump(intent,f,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
  posted=[]
  for role in roles:
   original,e,req=prepared[role];attempt=HERE/'runs'/(stage+'_'+e['slug']);attempt.mkdir(parents=True,exist_ok=False)
   shutil.copytree(original,attempt,dirs_exist_ok=True);job=attempt/'job01'
   with (job/'post_once.lock').open('x') as f:f.write(stamp()+'\n');f.flush();os.fsync(f.fileno())
   save(job/'post.json',{'status':'acceptance_unknown','at':stamp()});posted.append(str(attempt))
   request=urllib.request.Request(API+'/kernels/push',data=json.dumps(req,ensure_ascii=False).encode(),headers={'Authorization':'Bearer '+credential,'Content-Type':'application/json'},method='POST')
   try:
    with open_api(request,timeout=120) as response:value=json.loads(response.read())
    save(job/'response.json',value)
    if value.get('error') or value.get('versionNumber')!=1:raise ValueError('unexpected GPU POST response')
   except Exception as exc:
    detail={'status':'acceptance_unknown_watch_to_terminal','error_type':type(exc).__name__,'at':stamp()}
    if isinstance(exc,urllib.error.HTTPError):
     raw=exc.read(1024**2+1);detail.update(http_code=exc.code,response_body_bytes=len(raw),response_body_sha256=hashlib.sha256(raw).hexdigest())
     forbidden=(credential.encode(),b'authorization',b'access_token',b'api_key',b'password',b'secret')
     if len(raw)<=1024**2 and not any(word and word.lower() in raw.lower() for word in forbidden):
      (job/'post_http_error.body').write_bytes(raw);detail['response_body_preserved']=True
     else:detail['response_body_preserved']=False
    save(job/'acceptance_unknown.json',detail)
    break  # 初回受付不明のまま2件目を送らない。
  return posted

def post_pair():
 with booking_lock(HERE):
  release,plan,prepared=checked_plan()
  # Source自身も保存原票と最新APIから独立再検査する。
  sys.path.insert(0,str(ROOT/'experiments/2026-11-02_pmix-gpu2-release'))
  from source_gate import verify
  from api_attest import fetch
  source=HERE/'runs/source_input_defence-ai497';ref=read(ROOT/'experiments/2026-11-02_pmix-gpu2-release/source_input_reference.json')
  actual=verify(source/'job01/recovered',read(source/'audit_spec.json'),ref,fetch)
  if actual!=read(HERE/'source_gate.json'):raise ReservationError('Source gate changed')
  snap=HERE/('initial_pair_preflight_'+str(time.time_ns()));snap.mkdir(exist_ok=False);credential=preflight(release,prepared,snap)
  return post_prepared('initial',ROLES,prepared,credential)

def monitor_and_gate(*,keep_awake=True):
 import run
 awake=subprocess.Popen(['caffeinate','-dimsu','-w',str(os.getpid())]) if keep_awake and sys.platform=='darwin' else None
 try:
  run.main()
  sys.path.insert(0,str(ROOT/'experiments/2026-11-02_pmix-gpu2-release'))
  from run_gates import execute
  result=execute('paired',ROOT/'experiments/2026-11-02_pmix-gpu2-release/paired_gate_plan.json')
  print(json.dumps({'status':'paired_independently_verified','gate':result['status']}),flush=True)
 finally:
  if awake:awake.terminate();awake.wait()

if __name__=='__main__':
 before=set((HERE/'runs').glob('initial_*/job01/post_once.lock'));failed=False
 try:
  if sys.argv[1:]!=['--resume']:
   if sys.argv[1:]:raise ValueError('use no arguments or --resume')
   print(json.dumps({'status':'initial_post_finished','attempts':post_pair()}),flush=True)
  elif not before:raise ValueError('no initial POSTs to resume')
 except Exception as exc:
  failed=True;print(json.dumps({'status':'attention_required','error_type':type(exc).__name__}),flush=True)
 finally:
  after=set((HERE/'runs').glob('initial_*/job01/post_once.lock'))
  if after-before or (sys.argv[1:]==['--resume'] and after):
   try:monitor_and_gate()
   except Exception as exc:
    failed=True;print(json.dumps({'status':'attention_required','stage':'monitor_or_independent_gate','error_type':type(exc).__name__}),flush=True)
 if failed:sys.exit(1)
