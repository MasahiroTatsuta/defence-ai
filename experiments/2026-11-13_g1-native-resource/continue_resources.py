"""原票を保持し、完全な対4戦だけを確定、未着手8＋予約retry4で残りを揃える。"""
from datetime import datetime,timezone
import base64,hashlib,json,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp
from bootstrap_control import total
from recover import codes
from verify import verify_case


def prepare():
 assert not (HERE/'continuation_budget.json').exists()
 old=read(HERE/'instrument_v1/plan.json');fixed=read(HERE/'instrument_v1/source_manifest.json');lookup={c['card_id']:c for j in old['jobs'] for c in j['cards']}
 parent=HERE/'runs/resource_1_01';arc=parent/'job01/recovered';inv=read(arc/'inventory.json');meta=read(arc/'metadata.json');spec=read(parent/'spec.json')
 assert read(arc/'status.json')['status']=='error' and meta['isPrivate'] and not any(meta[k] for k in ('enableGpu','enableTpu','enableInternet'))
 assert meta['dockerImage']==spec['docker_image'] and set(meta['kernelDataSources'])==set(spec['kernel_inputs']) and set(meta['datasetDataSources'])==set(spec['dataset_inputs'])
 assert codes(read(arc/'notebook.ipynb'))==codes(read(parent/'notebook.ipynb'))
 for n,pin in inv.items():assert sha(arc/n)==pin['sha256'] and (arc/n).stat().st_size==pin['bytes']
 out=next(p.parent for p in (arc/'files').rglob('summary.json'));assert read(out/'fixed_G1_Source_binding.json')==fixed
 env=read(out/'environment.json');assert env['distribution_version']=='1.2.0' and {n:v['sha256'] for n,v in env['installed_wheels'].items()}==fixed['G1']['base']['spec']['distribution']['wheels']
 original_job=next(j for j in old['jobs'] if j['id']=='resource_1');cards=original_job['cards'][:4];assert len(read(out/'summary.json')['completed'])==4
 checks=[];probes=[];sizes=[];seconds=[]
 for c in cards:
  a,b,size,t=verify_case(out/'matches'/c['card_id'],c,fixed);checks.append(a);probes.append(b);sizes.append(size);seconds.append(t)
 for a,b in zip(cards[::2],cards[1::2]):
  left=out/'matches'/a['card_id'];right=out/'matches'/b['card_id'];assert read(left/'initial_physics.json')==read(right/'initial_physics.json')
  for k in ('cpu_identity','cpu_affinity','seed','python_executable'):assert read(left/'metrics.json')[k]==read(right/'metrics.json')[k]
 prefix=dict(id='resource_prefix_1',phase='resource',cards=cards,requires=['resource_0'],session_seconds=0,retention_MiB=0,all_raw_cap_bytes=0,output_cap_bytes=0,replay_seconds_each=600,already_complete=True)
 report=dict(status='verified_completed_prefix_from_failed_job',job_id=prefix['id'],phase='resource',at=stamp(),kernel_ref='masahirotatsuta/'+read(parent/'job01/execution.json')['slug'],
  parent_job_status='error_preserved',accepted_complete_cards=4,failed_or_incomplete_games_added=0,inventory_sha256=sha(arc/'inventory.json'),raw_files=len(inv),raw_bytes=sum(p['bytes'] for p in inv.values()),output_root=str(out),checks=checks,probes=probes,verified_matches=4,case_bytes=sizes,case_seconds=seconds,initial_physics_equal=True,performance_samples_added=0)
 save(HERE/'accepted/resource_prefix_1.json',report)
 normal=[c for j in old['jobs'] for c in j['cards'] if c['phase']=='resource' and c['seed_slot'] in ('R5','R7','R8','R9')]
 retry=[c for j in old['jobs'] for c in j['cards'] if c['phase']=='resource' and c['seed_slot'] in ('R4','R6')]
 assert len(normal)==8 and len(retry)==4
 def job(name,cs,cap,serial):return dict(id=name,phase='resource',cards=cs,requires=['resource_0','resource_prefix_1'],session_seconds=16200,retention_MiB=cap,all_raw_cap_bytes=cap*1024**2,output_cap_bytes=(cap-1)*1024**2,replay_seconds_each=600,planned_serial=serial)
 jobs=[j for j in old['jobs'] if j['phase']=='native' or j['id']=='resource_0']+[prefix,job('resource_tail_normal',normal,34,1),job('resource_tail_retry',retry,36,2)]
 original_cards={c['card_id'] for j in old['jobs'] for c in j['cards']};new_cards=[c['card_id'] for j in jobs for c in j['cards']];assert set(new_cards)==original_cards and len(new_cards)==len(set(new_cards))==32
 used=total(HERE/'runs/resource_1_01')+total(HERE/'runs/resource_2_01');assert used<16*1024**2
 maxcase=max([*seconds,*read(HERE/'accepted/resource_0.json')['case_seconds']]);setup=300
 bound=1.5*setup+8*1.5*maxcase+600;assert bound<=16200
 remaining=(datetime.fromisoformat(read(HERE/'clock.json')['deadline_utc'])-datetime.now(timezone.utc)).total_seconds();assert bound+8*3600<remaining
 save(HERE/'continuation_budget.json',dict(status='same_320MiB_reservation_rebatched_no_deadline_or_Agent_change',at=stamp(),
   old_failed_job_actual_bytes=used,failed_job_keep_cap_bytes=16*1024**2,normal_resource_caps_MiB=dict(resource0=18,failed_originals_keep=16,unstarted_continuation8=34),normal_resource_total_MiB=68,old_normal_resource_MiB=86,
   CPU_retry_jobs_used_after_next_POST=1,CPU_retry_cards=4,physical_repeated_baselines=2,unstarted_cards_in_retry_job=2,CPU_retry_cap_MiB=36,CPU_retry_original_max_cases=8,
   additional_normal_continuation_POST=1,whole_pilot_POST_upper_now=13,whole_physical_matches_upper=40,expected_completed_physical_matches=34,primary_matches_unchanged=32,
   metadata_queue_extra_inside_existing_budget=True,projected_remaining_max_job_seconds=bound,remaining_with_8h_retry_audit_queue_guard_seconds=bound+8*3600,
   current_remaining_seconds=remaining,Source655_Agent_weights_parameters_seeds_limits_unchanged=True,
   excluded_unpaired_completed_baselines=['resource_R4_H4_Red_R0_normal in resource_1_01','resource_R6_BenchMark_Red_R0_normal in resource_2_01'],
   selection_rule='retain only fully completed original same-CPU pairs; redo unpaired conditions together, never select by score'))
 save(HERE/'plan.json',dict(status='original32_cards_rebatched_after_checker_type_error',jobs=jobs,normal_matches=32,logical_report_groups=10,new_Source_POST=0,performance_released=False,original_plan_SHA256=sha(HERE/'instrument_v1/plan.json')))
 # Only the post-match checker changed. The recorder, worker, Agent and NN stay byte-identical.
 data={p.name:p.read_bytes() for p in (HERE/'helpers').glob('*.py')}
 for n,b in data.items():
  if n!='g1_check.py':assert hashlib.sha256(b).hexdigest()==fixed['helpers_members'][n],n
 archive=HERE/'g1_native_helpers_v2.zip'
 with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(data.items()):z.writestr(n,b)
 save(HERE/'source_manifest.json',dict(fixed,checker_revision=2,helpers_SHA256=sha(archive),helpers_bytes=archive.stat().st_size,helpers_members={n:hashlib.sha256(b).hexdigest() for n,b in data.items()},original_manifest_SHA256=sha(HERE/'instrument_v1/source_manifest.json')))
 # build.py reads a stable filename. Keep the original bytes in instrument_v1 and under its original snapshot.
 (HERE/'g1_native_helpers.zip').rename(HERE/'g1_native_helpers_original.zip');archive.rename(HERE/'g1_native_helpers.zip')
 for name in ('resource_1_01','resource_2_01'):
  save(HERE/'runs'/name/'resolution.json',dict(status='failed_whole_job_preserved_complete_pairs_only_reused',at=stamp(),primary_reuse='resource_prefix_1' if name=='resource_1_01' else None,unpaired_baseline_excluded=True,remaining_same_cards_in='continuation plan',checker_error_only=True))
 print(dict(prefix_verified=4,primary_already_verified=20,remaining_normal_cards=8,remaining_retry_cards=4,Agent_or_seed_changes=False,normal_resource_MiB=68))

if __name__=='__main__':prepare()
