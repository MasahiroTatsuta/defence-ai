"""既存Source/native/seedと設計全工程予約を引継ぐ。カード・採否・時計を変更しない。"""
from datetime import datetime,timezone,timedelta
from pathlib import Path
import hashlib,json,zipfile
from common import HERE,ROOT,read,save,sha,stamp
PARENT=ROOT/'experiments/2026-11-06_v120-native-source'
DESIGN=ROOT/'experiments/2026-11-05_v120-performance-design'

def main():
 assert not (HERE/'plan.json').exists(),'frozen resource/performance cards must not be regenerated'
 closure=read(PARENT/'closure.json');assert closure['completion_sha256']==sha(PARENT/'completion.json')
 assert closure['final_independent_verification_sha256']==sha(PARENT/'final_independent_verification.json')
 assert read(PARENT/'completion.json')['verified_matches']==12 and read(PARENT/'completion.json')['strict_replays']==24
 source=read(PARENT/'source_manifest.json');assert sha(PARENT/'v120_native_source.zip')==source['source_sha256']=='2b3278da759ffcf47918ff19b2ced589b446e33d5fa7789408df89c457cd69f2'
 for n,pin in read(DESIGN/'design_manifest.json')['files_sha256'].items():assert sha(DESIGN/n)==pin,n
 for item in read(PARENT/'completion.json')['all_versions']:
  arc=PARENT/'runs'/item['attempt']/'job01/recovered'
  for name,pin in read(arc/'inventory.json').items():assert sha(arc/name)==pin['sha256'] and (arc/name).stat().st_size==pin['bytes']
 save(HERE/'parent_binding.json',dict(source_manifest_sha256=sha(PARENT/'source_manifest.json'),native_completion_sha256=sha(PARENT/'completion.json'),native_closure_sha256=sha(PARENT/'closure.json'),seed_binding_sha256=sha(PARENT/'seed_binding.json'),design_manifest_sha256=sha(DESIGN/'design_manifest.json'),budget_sha256=sha(DESIGN/'full_pipeline_budget.json'),native_retry_debit_bytes=closure['retention']['retry_pool_bytes'],native_originals_reaudited=398,at=stamp()))
 cards=read(DESIGN/'cards.json');lookup={c['card_id']:c for c in cards};jobs=[]
 for j in read(DESIGN/'jobs.json'):
  if j['phase'] not in ('resource','exploration'):continue
  jobs.append(dict(j,cards=[lookup[n] for n in j['cards']],session_seconds=j['notebook_session_seconds'],output_cap_bytes=j['all_raw_cap_bytes']-256*1024,replay_seconds_each=600))
 assert sum(len(j['cards']) for j in jobs if j['phase']=='resource')==30
 assert sum(len(j['cards']) for j in jobs if j['phase']=='exploration')==240
 seeds=read(PARENT/'seed_binding.json')['reserved_ranges']
 for j in jobs:assert all(c['seed'] in seeds[c['phase']] for c in j['cards'])
 save(HERE/'plan.json',dict(scope='resource30_then_gate_conditioned_exploration240',jobs=jobs,statistics_cards_ref=str((DESIGN/'cards.json').relative_to(ROOT)),cards_sha256=sha(DESIGN/'cards.json'),all_conditions_unchanged=True))
 save(HERE/'clock.json',read(PARENT/'clock.json'))
 started=datetime.fromtimestamp((HERE/'common.py').stat().st_mtime,timezone.utc)
 overall=datetime.fromisoformat(read(PARENT/'clock.json')['deadline_utc'])
 save(HERE/'resource_clock.json',dict(started_utc=started.isoformat(),deadline_utc=min(started+timedelta(hours=16),overall).isoformat(),base_hours=8,hard_hours=16,global_deadline_utc=overall.isoformat(),origin='first resource execution-preparation file; never reset'))
 save(HERE/'authorization.json',dict(user_request='資源30戦の実行・予算再確認と性能比較への接続',scope=['resource30','fixed exploration240 only after resource max1.5 gate'],confirmation540_not_started_by_this_runner=True,competition_submission=False,new_GPU_seconds=0,at=stamp()))
 save(HERE/'seed_inheritance.json',dict(status='reserved_parent_values_exact',parent_binding_sha256=sha(PARENT/'seed_binding.json'),resource_seeds=seeds['resource'],exploration_seeds=seeds['exploration'],new_seed_values=0,intentional_arms_color_opponent_reuse=True))
 checkpoints={}
 for name in ('A25',):
  pin=source['spec']['bindings']['opponents'][name];path=ROOT/pin['path'];assert sha(path)==pin['zip_sha256']
  with zipfile.ZipFile(path) as z:checkpoints[name]=z.read('checkpoint.json').decode()
 old=read(ROOT/'experiments/2026-11-04_pmix-cpu-resource/campaign.json')
 c0={k:old[k] for k in ('first_recovery_gate','l50_zip_name','l50_zip_sha256','l50_zip_bytes','l50_files','cpu_binding')}
 save(HERE/'extension_spec.json',dict(A25_checkpoint=checkpoints['A25'],c0_reference=c0,source531_ref='masahirotatsuta/defence-ai531',source531_version=1))
 save(HERE/'budget_activation.json',dict(design_budget_sha256=sha(DESIGN/'full_pipeline_budget.json'),total_reserved_bytes=17152643825,cap_bytes=17179869184,native_shared_retry_debit_bytes=closure['retention']['retry_pool_bytes'],all_unstarted_240_and_540_and_ZIP7_fully_reserved=True,old_budgets_unchanged=True,new_GPU_seconds=0))
 print(dict(status='prepared',resource=30,exploration=240,Source=531,clock_not_reset=True))

if __name__=='__main__':main()
