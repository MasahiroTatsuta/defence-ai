"""成功・失敗の全版原本を閉じ、新版CPU診断の範囲を確定する。"""
import json,math
from common import HERE,ROOT,read,save,sha,stamp
import launch

def finish():
 assert read(HERE/'supervisor_state.json')['status']=='all_recovered_verified'
 completed={name:read(HERE/(name+'_completion.json')) for name in ('first','rest','impact')}
 assert all(v['status']=='all_raw_independently_verified' for v in completed.values())
 assert completed['first']['verified_matches']==1 and completed['rest']['verified_matches']==6 and completed['impact']['verified_matches']==0
 versions=[];passed={}
 for lock in sorted((HERE/'runs').glob('*/job01/post_once.lock')):
  a=lock.parents[1];arc=a/'job01/recovered';inventory=read(arc/'inventory.json');status=read(arc/'status.json')['status']
  assert status in launch.TERMINAL
  for name,pin in inventory.items():assert sha(arc/name)==pin['sha256'] and (arc/name).stat().st_size==pin['bytes']
  if (a/'completion.json').exists():
   check=launch.verify(a);stored=read(a/'completion.json')
   assert {k:v for k,v in check.items() if k!='at'}=={k:v for k,v in stored.items() if k!='at'}
   passed[check['job']]=check
  else:assert read(a/'failure.json')['status']=='failed_all_raw_recovered'
  versions.append(dict(attempt=a.name,kernel_ref=read(a/'job01/execution.json')['slug'],remote_status=status,accepted=(a/'completion.json').exists(),raw_files=len(inventory),raw_bytes=sum(p['bytes'] for p in inventory.values()),inventory_sha256=sha(arc/'inventory.json')))
 assert set(passed)=={'first','rest','impact'}
 checks=completed['first']['checks']+completed['rest']['checks'];assert len(checks)==7
 for name in ['submissions/learnerr0_e30_20261105_ready.zip','/Users/masahiro/Desktop/learnerr0_e30_20261105_ready.zip']:
  assert sha(ROOT/name)==read(HERE/'plan.json')['zip_sha256']
 v=completed['impact']['versions'];before,after=v['1.1.0'],v['1.2.0']
 effect={}
 for version,value in v.items():
  descending=[p for rep in value['repetitions'] for p in rep['turn_symmetry'] if p['down_deg']==20]
  nn=[p for rep in value['repetitions'] for p in rep['NN_permutation_checks']]
  effect[version]=dict(max_descending_pitch_rate_gap=max(p['pitch_rate_gap'] for p in descending),max_isolated_altitude_gap_m=max(p['drop_gap'] for p in descending),raw_IRST_orders=value['raw_IRST_order_unique'],canonical_IRST_orders=value['canonical_IRST_unique'],max_NN_finite_logit_delta=max(p['max_finite_logit_delta'] for p in nn),all_NN_permutations_close=all(p['logits_close'] for p in nn))
 newscope_files=[p for p in HERE.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
 assert sum(p.stat().st_size for p in newscope_files)<=read(HERE/'budget.json')['new_scope_reservation_bytes']
 input_pin=read(HERE/'input_manifest.json');inputs=sum((ROOT/n).stat().st_size for n in [input_pin['path'],'zip_data/simulator_v120_kaggle_roundtrip.zip'])
 assert inputs<=read(HERE/'budget.json')['components']['input_zip_extract_roundtrip']
 result=dict(status='v120_CPU_smoke_and_native_impact_independently_verified',zip_sha256=read(HERE/'plan.json')['zip_sha256'],verified_diagnostic_matches=7,verified_R0_zip_matches=sum(c['card']['agent']=='SubmissionAgent' for c in checks),baseline_matches=sum(c['card']['agent']!='SubmissionAgent' for c in checks),match_errors_in_accepted_seven=0,failed_versions_preserved=sum(not x['accepted'] for x in versions),all_posted_versions=versions,raw_files=sum(x['raw_files'] for x in versions),raw_bytes=sum(x['raw_bytes'] for x in versions),max_action_seconds=max(t for c in checks for t in c['max_action_seconds'].values()),max_creation_plus_first_action_seconds=max(t for c in checks for t in c['creation_plus_first_action'].values()),max_rss_bytes=max(c['peak_rss_bytes'] for c in checks),native_effects=effect,same_CPU_old_new=completed['impact']['same_CPU_old_and_new'],same_initial_physics=completed['impact']['same_initial_physics'],new_distribution='1.2.0',normal_runtime_native_bytes_verified=True,isolated_mechanics_not_official_matches=True,long_horizon_hidden_sensitivity_measured=False,server_environment_version_verified=False,performance_samples_added=0,stronger_model_confirmed=False,new_training=False,competition_submission=False,at=stamp())
 save(HERE/'completion.json',result);return result
if __name__=='__main__':print(json.dumps(finish(),ensure_ascii=False))
