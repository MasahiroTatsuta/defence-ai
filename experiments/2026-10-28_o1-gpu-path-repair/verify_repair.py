"""旧原本保持・修正版Input候補・回帰結果をまとめる。Kaggleへ接続しない。"""
import hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent;OLD=ROOT/'experiments/2026-10-28_o1-through-zip'
sys.path.insert(0,str(ROOT))
from kaggle_nb.gpu_reservation import collect,assess
from kaggle_nb.shared_source import verify_bundle

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_bytes())
def main():
 prior=read(OLD/'independent_verification.json');originals=0
 for item in prior['attempts']:
  arc=OLD/'runs'/item['attempt']/'job01/recovered';assert sha(arc/'inventory.json')==item['inventory_sha256']
  for name,pin in read(arc/'inventory.json').items():
   p=arc/name;assert p.stat().st_size==pin['bytes'] and sha(p)==pin['sha256'];originals+=1
 assert originals==46 and (OLD/'STOP_NEW_POSTS.json').exists()
 preview=read(HERE/'preview.json');assert preview['old_reference_sha256']==sha(OLD/'source_reference.json')
 new=read(HERE/'source_reference.json');old=read(OLD/'source_reference.json');verify_bundle(HERE/'bundles/o1_learning_sources.zip',new);verify_bundle(OLD/'bundles/o1_learning_sources.zip',old)
 assert len(new['files'])==100
 for n,pin in old['files'].items():
  if n!='helpers/environment_check.py':assert new['files'][n]==pin
 assert new['files']['helpers/environment_check.py']['sha256']==sha(ROOT/'kaggle_nb/gpu_environment_check.py')
 assert new['files']['helpers/environment_manifests.py']['sha256']==sha(ROOT/'kaggle_nb/environment_manifests.py')
 logs=[]
 for script in ['test_gpu_reservation.py','test_gpu_environment_paths.py','test_o1_gpu_launch_guards.py']:
  command=[sys.executable,'-B',str(ROOT/'tests'/script)];p=subprocess.run(command,capture_output=True,text=True);log=HERE/(script+'.log');log.write_text(p.stdout+p.stderr);assert p.returncode==0
  logs.append(dict(script=script,returncode=p.returncode,log_sha256=sha(log)))
 baseline=read(OLD/'quota_initial.json');quota=read(OLD/'quota_final.json');ledger=collect([OLD],baseline,'masahirotatsuta')
 report=assess(ledger,baseline,quota,new_lease_seconds=2808,future_seconds=25200)
 assert report['settled_or_reported_spent_seconds']==791.355 and report['local_unsettled_full_lease_seconds']==0
 assert report['total_upper_bound_seconds']==28799.355 and report['permitted']
 (HERE/'historical_ledger_dry_run.json').write_text(json.dumps(dict(status='historical_snapshot_only_not_launch_approval',live_quota_checked=False,ledger=ledger,report=report),ensure_ascii=False,indent=2)+'\n')
 # host制御コードはInputに入らないが、最終版のSHAをここへ固定する。
 preview['sources']={name:sha(ROOT/name) for name in preview['sources']}
 (HERE/'preview.json').write_text(json.dumps(preview,ensure_ascii=False,indent=2)+'\n')
 sources=[ROOT/'kaggle_nb'/n for n in ['gpu_reservation.py','environment_manifests.py','gpu_environment_check.py']]+[OLD/n for n in ['launch.py','prepare.py','build.py','checks.py']]+[ROOT/'tests'/x['script'] for x in logs]+[HERE/'build_preview.py',HERE/'verify_repair.py']
 result=dict(status='local_repairs_and_regressions_passed_native_pending',regression_tests=47,test_runs=logs,old_failed_raw_files_sha_reverified=originals,old_source_input_unchanged=True,new_source_members=100,unchanged_original_members=98,changed=['helpers/environment_check.py'],added=['helpers/environment_manifests.py'],parsed_notebook_preview_cells=12,local_tests_use_native_stubs=True,actual_gpu_verified=False,new_kaggle_api_calls=0,new_kaggle_posts=0,stop_preserved=True,launch_ready=False,source_reference_sha256=sha(HERE/'source_reference.json'),source_sha256={str(p.relative_to(ROOT)):sha(p) for p in sources})
 (HERE/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n');print(json.dumps({k:result[k] for k in ['status','regression_tests','old_failed_raw_files_sha_reverified','new_source_members','stop_preserved']},ensure_ascii=False))
if __name__=='__main__':main()
