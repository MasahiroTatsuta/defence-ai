"""監査済み候補seedをPmix研究用に固定。GPU起動許可は発行しない。"""
import gzip,hashlib,json,os,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];LIVE=H.parent/'2026-11-02_pmix-live-backend'
sys.path.insert(0,str(ROOT));from kaggle_nb.gpu_reservation import booking_lock,ReservationError
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verify_prior_gpu(p,proof):
 p=Path(p);state_path=p.parents[1]/'watch_state.json';inventory=p.parent/'recovered/inventory.json'
 state=json.loads(state_path.read_bytes()) if state_path.is_file() else {}
 if not proof or sha(p)!=proof.get('execution_sha256') or not (p.parent/'request.json').is_file() or sha(p.parent/'request.json')!=proof.get('request_sha256') or state.get('remote_status') not in ('complete','error','cancelAcknowledged') or state.get('remote_status')!=proof.get('remote_status') or state.get('all_api_recovered') is not True or not inventory.is_file() or sha(inventory)!=proof.get('inventory_sha256'):raise ReservationError('new GPU attempt requires fresh seed audit')
def validate(path=H/'seed_preflight_candidate.json',*,planned_files=None,verified_runs=None):
 candidate=json.loads(Path(path).read_bytes());source=json.loads((H/'source_input_reference.json').read_bytes())
 if candidate.get('status')!='candidate_reaudited_not_reserved' or candidate.get('reservation_created') is not False or candidate.get('source_archive_sha256')!=source['archive']['sha256'] or candidate.get('unexpected_new_scoped_files') or candidate.get('unexpected_new_run_originals'):raise ReservationError('seed candidate not valid')
 if sha(H/'bundles/pmix_sources_input.zip')!=source['archive']['sha256']:raise ReservationError('Source SHA changed')
 if len(candidate.get('historical_audits',[]))!=2:raise ReservationError('seed audit evidence missing')
 known=set()
 for entry in candidate['historical_audits']:
  p=ROOT/entry['audit']
  if sha(p)!=entry['sha256']:raise ReservationError('seed audit SHA changed')
  data=json.loads(gzip.decompress(p.read_bytes()))
  if data.get('status')!='passed' or data.get('collision') or data.get('errors') or len(data['input_sha256'])!=entry['pinned_files_checked']:raise ReservationError('seed audit did not pass')
  for name,pin in data['input_sha256'].items():
   q=ROOT/name
   if not q.is_file() or sha(q)!=pin:raise ReservationError('historical seed input changed: '+name)
  known.update(data['input_sha256'])
 for name,pin in candidate['new_scoped_file_sha256'].items():
  p=ROOT/name
  if not p.is_file() or sha(p)!=pin:raise ReservationError('new seed-scoped input changed: '+name)
 known.update(candidate['new_scoped_file_sha256'])
 cmd=['rg','--files','--hidden','experiments']
 for n in ('config.json','cards.json','cards.csv','metrics.json','*spec*.json','*plan*.json','*seed*.json','campaign.json','preparation.json','job.json'):cmd+=['-g',n]
 current=set(subprocess.check_output(cmd,cwd=ROOT,text=True).splitlines())
 permitted={'experiments/2026-11-02_pmix-gpu2-release/seed_preflight_candidate.json'}
 binding_path=LIVE/'seed_binding.json'
 if binding_path.exists():
  binding=json.loads(binding_path.read_bytes())
  if binding.get('candidate_sha256')!=sha(path) or binding.get('source_archive_sha256')!=source['archive']['sha256'] or binding.get('status')!='audited_reserved':raise ReservationError('existing seed reservation differs')
  permitted.add(str(binding_path.relative_to(ROOT)))
 for name,pin in (planned_files or {}).items():
  q=(ROOT/name).resolve()
  if not q.is_relative_to(ROOT.resolve()) or not q.is_file() or sha(q)!=pin:raise ReservationError('planned seed-scoped original changed')
  permitted.add(name)
 unknown=current-known-permitted
 if unknown:raise ReservationError('new seed-scoped files require audit: '+str(sorted(unknown)[:3]))
 for p in (LIVE/'runs').glob('*/job01/execution.json'):
  if json.loads(p.read_bytes()).get('kind') not in ('sources','sources_input'):
   name=str(p.resolve().relative_to(ROOT.resolve()));proof=(verified_runs or {}).get(name)
   verify_prior_gpu(p,proof)
 return candidate
def reserve():
 with booking_lock(LIVE):
  target=LIVE/'seed_binding.json'
  if target.exists():raise FileExistsError('seed binding already exists')
  candidate=validate();source=json.loads((H/'source_input_reference.json').read_bytes())
  result={'schema':'pmix-seed-binding-v1','status':'audited_reserved','scope':'2026-10-27_o1-study/pmix-gpu2','source_archive_sha256':source['archive']['sha256'],'candidate_sha256':sha(H/'seed_preflight_candidate.json'),'reserved_ranges':candidate['expected_ranges'],'historical_audits':candidate['historical_audits'],'source_seeds':candidate['source_seeds'],'scope_limit':candidate['scope_limit'],'reserved_utc':datetime.now(timezone.utc).isoformat(),'gpu_launch_authorized':False}
  with target.open('x') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n');f.flush();os.fsync(f.fileno())
  return result
if __name__=='__main__':print(json.dumps(reserve(),ensure_ascii=False))
