"""4つの保存版を独立に照合し別GPUの原票を統合。解放票は発行しない。"""
import hashlib,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];sys.path[:0]=[str(ROOT),str(H.parent/'2026-11-02_pmix-pipeline')]
from archive_audit import audit as archive_audit
from episode_audit_split import audit as episode_audit
from kaggle_nb.shared_source import verify_bundle
from kaggle_nb.o1_raw_native_gate import validate_report
ARMS=('Ctrain','Pmix','Pmix-route0','Pmix-route4')
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def audit(jobs,bundle,reference):
 if set(jobs)!=set(ARMS):raise ValueError('four distinct jobs required')
 verify_bundle(Path(bundle),reference)
 source_sha=reference['archive']['sha256'];manifest_sha=reference['manifest_sha256'];roots={};archives={};native={};identities=set()
 for label in ARMS:
  job=jobs[label];root=Path(job['archive']).resolve();spec=job['spec'];rel=Path(job['output_relative'])
  if rel.is_absolute() or '..' in rel.parts:raise ValueError('unsafe output path')
  output=(root/rel).resolve()
  if not output.is_relative_to(root) or not output.is_dir():raise ValueError('missing output')
  ident=(spec['kernel_ref'],spec['version'])
  if ident in identities:raise ValueError('duplicate kernel identity')
  identities.add(ident)
  if spec['source_archive_sha256']!=source_sha or spec['source_manifest_sha256']!=manifest_sha:raise ValueError('source binding differs')
  archives[label]=archive_audit(root,spec);roots[label]=output
  result=read(output/'native_verification.json');arm=result.get('arms',{}).get(label,{})
  if result.get('status')!='passed' or result.get('mode')!='smoke' or set(result.get('arms',{}))!={label}:raise ValueError('per-job native report incomplete')
  if arm.get('status')!='passed' or arm.get('completed_matches')!=4 or type(arm.get('optimizer_updates')) is not int or arm['optimizer_updates']<32 or arm.get('strict_cpu_load') is not True:raise ValueError('native arm incomplete')
  ck=(output/arm['checkpoint']).resolve()
  if not ck.is_relative_to(output) or not ck.is_file() or sha(ck)!=arm['checkpoint_sha256']:raise ValueError('checkpoint SHA mismatch')
  native[label]=arm
 episodes=episode_audit(roots)
 for i,label in enumerate(ARMS):
  report=read(roots[label]/'smoke'/label/'arm_report.json')
  if report['gpu_uuid']!=episodes['gpu_uuids'][i]:raise ValueError('per-job GPU mismatch')
 for label in ('Ctrain','Pmix'):
  fixed=read(roots[label]/'smoke'/label/'fixed_batch_check.json');validate_report(fixed)
  expected={'original':reference['files']['reference_train.py']['sha256'],'candidate':reference['files']['repo/handyrl/train.py']['sha256']}
  if fixed['source_sha256']!=expected or fixed['gpu_uuid']!=read(roots[label]/'smoke'/label/'arm_report.json')['gpu_uuid']:raise ValueError('fixedbatch source/GPU mismatch')
 return {'status':'split_archives_episodes_fixedbatch_checked_locally','jobs':archives,'episodes':episodes,'api_origin_independently_verified':False,'main_release':False}
