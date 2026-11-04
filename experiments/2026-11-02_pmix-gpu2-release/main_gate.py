"""2本学習のSource・原票・CPU再読込・GPU時間を独立照合する候補。"""
import hashlib,json,math,sys
from datetime import datetime,timedelta
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];sys.path[:0]=[str(H),str(ROOT),str(H.parent/'2026-11-02_pmix-pipeline')]
from kaggle_nb.shared_source import verify_bundle
from source_gate import verify as verify_source
from archive_audit import audit as audit_archive
from main_episode_audit import audit as audit_episodes
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def timestamp(s):
 t=datetime.fromisoformat(s.replace('Z','+00:00'))
 if t.tzinfo is None:raise ValueError('UTC offset required')
 return t

def validate(jobs,bundle,reference,*,api_get,source_job,route_gate):
 labels=('Ctrain','Pmix')
 if set(jobs)!=set(labels) or not isinstance(route_gate,dict) or route_gate.get('status')!='all_routes_independently_verified' or route_gate.get('source_archive_sha256')!=reference['archive']['sha256']:raise ValueError('all-route independent gate missing')
 verify_bundle(Path(bundle),reference);source=reference['archive']['sha256'];proof=verify_source(source_job['archive'],source_job['spec'],reference,api_get)
 if proof['source_archive_sha256']!=source:raise ValueError('Source provenance mismatch')
 roots={};archives={};native={};intervals={};uuids={};identities=set()
 for role in labels:
  job=jobs[role];archive=Path(job['archive']).resolve();spec=job['spec'];relative=Path(job['output_relative']);out=(archive/relative).resolve()
  if relative.is_absolute() or '..' in relative.parts or not out.is_relative_to(archive) or not out.is_dir():raise ValueError('unsafe main output')
  identity=(spec['kernel_ref'],spec['version'])
  if identity in identities:raise ValueError('duplicate main kernel')
  identities.add(identity)
  if spec['source_archive_sha256']!=source or spec['source_manifest_sha256']!=reference['manifest_sha256'] or proof['kernel_ref'] not in spec['kernel_inputs']:raise ValueError('main Source differs')
  archives[role]=audit_archive(archive,spec);roots[role]=out
  live=api_get(spec['kernel_ref']);m=live['metadata']
  if live['status']!='complete' or m.get('ref')!=spec['kernel_ref'] or m.get('currentVersionNumber')!=spec['version'] or m.get('isPrivate') is not True or m.get('enableGpu') is not True or m.get('enableTpu') is not False or m.get('dockerImage')!=spec['docker_image'] or set(m.get('kernelDataSources',[]))!=set(spec['kernel_inputs']) or m.get('datasetDataSources')!=spec['dataset_inputs'] or m.get('enableInternet')!=spec['internet']:raise ValueError('live main settings differ')
  report=read(out/'native_verification.json');row=report.get('arms',{}).get(role,{})
  if report.get('status')!='passed' or report.get('mode')!='main' or report.get('main_started') is not True or set(report.get('arms',{}))!={role} or row.get('status')!='passed' or type(row.get('completed_matches')) is not int or row['completed_matches']<16 or type(row.get('optimizer_updates')) is not int or row['optimizer_updates']<1000 or row.get('strict_cpu_load') is not True:raise ValueError('main CPU verification incomplete')
  weight=(out/row['checkpoint']).resolve()
  if not weight.is_relative_to(out) or not weight.is_file() or sha(weight)!=row['checkpoint_sha256']:raise ValueError('main checkpoint SHA differs')
  folder=out/'main'/role;arm=read(folder/'arm_report.json');clock=read(folder/'clock.json');elapsed=arm['elapsed_seconds'];uuids[role]=arm['gpu_uuid']
  if type(elapsed) not in (int,float) or not math.isfinite(elapsed) or elapsed<10800 or elapsed>11220:raise ValueError('main 3h/drain differs')
  start=timestamp(clock['release_utc']);intervals[role]=(start,start+timedelta(seconds=elapsed));native[role]=row
 evidence=audit_episodes(roots)
 if evidence['gpu_uuids']!=[uuids[x] for x in labels] or uuids['Ctrain']==uuids['Pmix'] or max(intervals[x][0] for x in labels)>=min(intervals[x][1] for x in labels):raise ValueError('main GPUs did not run in parallel')
 return {'status':'main_independently_verified_not_performance_selected','source_archive_sha256':source,'route_gate_status':route_gate['status'],'inventory_sha256':{x:archives[x]['inventory_sha256'] for x in labels},'checkpoint_sha256':{x:native[x]['checkpoint_sha256'] for x in labels},'completed_matches':evidence['counts'],'common_scenarios':evidence['common_scenarios'],'gpu_model':evidence['gpu_model'],'gpu_uuids':uuids,'performance_samples_added':0,'submission_authorized':False}
