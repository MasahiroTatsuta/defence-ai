"""API全回収後のPmix統合一次監査。独立release票はまだ発行しない。"""
import json,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1]
sys.path[:0]=[str(ROOT),str(H.parent/'2026-11-02_pmix-pipeline')]
from audit_pipeline import audit as audit_pipeline
from kaggle_nb.o1_raw_native_gate import validate_report

def read(p):return json.loads(Path(p).read_bytes())
def audit(archive,spec,bundle,reference,output_relative):
 result=audit_pipeline(archive,spec,bundle,reference,output_relative)
 root=(Path(archive)/output_relative).resolve();native=read(root/'native_verification.json')
 arms=('Ctrain','Pmix','Pmix-route0','Pmix-route4')
 if native.get('status')!='passed' or native.get('mode')!='smoke' or set(native.get('arms',{}))!=set(arms):raise ValueError('native report incomplete')
 for label in arms:
  data=native['arms'][label]
  if data.get('status')!='passed' or data.get('completed_matches')!=4 or type(data.get('optimizer_updates')) is not int or data['optimizer_updates']<32 or data.get('strict_cpu_load') is not True:raise ValueError('native arm incomplete')
 for arm in ('Ctrain','Pmix'):
  report=read(root/'smoke'/arm/'fixed_batch_check.json');validate_report(report)
  if report['gpu_uuid']!=result['episodes']['gpu_uuid']:raise ValueError('fixed batch GPU differs')
  expected={'original':reference['files']['reference_train.py']['sha256'],'candidate':reference['files']['repo/handyrl/train.py']['sha256']}
  if report['source_sha256']!=expected:raise ValueError('fixed batch source differs')
 return {'status':'local_recovered_archive_episode_fixedbatch_checked','archive':result,'native_arms':4,'api_origin_independently_verified':False,'main_release':False}

if __name__=='__main__':raise RuntimeError('supply pre-POST pinned spec and recovered files through approved controller')
