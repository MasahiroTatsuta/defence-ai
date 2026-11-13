"""666の完走4戦を保全し、未着手C0の4戦だけを既存normal枠で実行する。"""
from datetime import datetime,timezone
import hashlib,zipfile
from common import HERE,ROOT,read,save,sha,stamp
from verify import verify_case
from recover import codes
from bootstrap_control import total


def main():
 assert not (HERE/'c0_continuation_budget.json').exists()
 old=read(HERE/'instrument_v2/plan.json');fixed=read(HERE/'instrument_v2/source_manifest.json');parent=HERE/'runs/resource_tail_normal_01';arc=parent/'job01/recovered';inv=read(arc/'inventory.json');meta=read(arc/'metadata.json');spec=read(parent/'spec.json')
 assert read(arc/'status.json')['status']=='error' and meta['isPrivate'] and not any(meta[k] for k in ('enableGpu','enableTpu','enableInternet'))
 assert meta['dockerImage']==spec['docker_image'] and set(meta['kernelDataSources'])==set(spec['kernel_inputs']) and set(meta['datasetDataSources'])==set(spec['dataset_inputs'])
 assert codes(read(arc/'notebook.ipynb'))==codes(read(parent/'notebook.ipynb'))
 for n,pin in inv.items():assert sha(arc/n)==pin['sha256'] and (arc/n).stat().st_size==pin['bytes']
 out=next(p.parent for p in (arc/'files').rglob('summary.json'));summary=read(out/'summary.json');assert len(summary['completed'])==4
 assert read(out/'fixed_G1_Source_binding.json')==fixed
 env=read(out/'environment.json');assert env['distribution_version']=='1.2.0' and {n:v['sha256'] for n,v in env['installed_wheels'].items()}==fixed['G1']['base']['spec']['distribution']['wheels']
 original=next(j for j in old['jobs'] if j['id']=='resource_tail_normal');cards=original['cards'][:4];remaining=original['cards'][4:];assert len(remaining)==4 and all(c['opponent']=='C0' for c in remaining)
 checks=[];probes=[];sizes=[];times=[]
 for card in cards:
  c,p,size,t=verify_case(out/'matches'/card['card_id'],card,fixed);checks.append(c);probes.append(p);sizes.append(size);times.append(t)
 for l,r in zip(cards[::2],cards[1::2]):
  a=out/'matches'/l['card_id'];b=out/'matches'/r['card_id'];assert read(a/'initial_physics.json')==read(b/'initial_physics.json')
  for k in ('cpu_identity','cpu_affinity','seed','python_executable'):assert read(a/'metrics.json')[k]==read(b/'metrics.json')[k]
 prefix=dict(original,id='resource_prefix_2',cards=cards,session_seconds=0,all_raw_cap_bytes=0,output_cap_bytes=0,retention_MiB=0,already_complete=True)
 report=dict(status='verified_completed_prefix_from_failed_job',job_id=prefix['id'],phase='resource',at=stamp(),kernel_ref='masahirotatsuta/defence-ai666',parent_job_status='error_preserved',accepted_complete_cards=4,failed_or_incomplete_games_added=0,inventory_sha256=sha(arc/'inventory.json'),raw_files=len(inv),raw_bytes=sum(p['bytes'] for p in inv.values()),output_root=str(out),checks=checks,probes=probes,verified_matches=4,case_bytes=sizes,case_seconds=times,initial_physics_equal=True,performance_samples_added=0)
 save(HERE/'accepted/resource_prefix_2.json',report)
 last=dict(original,id='resource_C0_final',cards=remaining,requires=['resource_prefix_2','resource_tail_retry'],retention_MiB=18,all_raw_cap_bytes=18*1024**2,output_cap_bytes=17*1024**2,planned_serial=1)
 jobs=[j for j in old['jobs'] if j['id']!='resource_tail_normal']+[prefix,last]
 assert len([c for j in jobs for c in j['cards']])==32
 assert {c['card_id'] for j in jobs for c in j['cards']}=={c['card_id'] for j in read(HERE/'instrument_v1/plan.json')['jobs'] for c in j['cards']}
 assert total(parent)<8*1024**2
 duration=1.5*300+4*1.5*max(times)+600;assert duration<=16200
 remaining_seconds=(datetime.fromisoformat(read(HERE/'clock.json')['deadline_utc'])-datetime.now(timezone.utc)).total_seconds();assert duration+2*3600<remaining_seconds
 save(HERE/'c0_continuation_budget.json',dict(status='unstarted_C0_only_normal_continuation',at=stamp(),retained_prefix_matches=4,remaining_unstarted_matches=4,repeated_matches=0,additional_CPU_retry_jobs=0,CPU_retry_jobs_total=1,
  prior_tail_normal_cap_MiB=34,failed_tail_keep_MiB=8,new_normal_C0_MiB=18,normal_resource_total_MiB=62,old_normal_resource_MiB=86,whole_pilot_POST_upper_now=15,
  primary_matches=32,expected_actual_completed_matches=34,actual_match_original_cap=40,normal_continuation_projected_seconds=duration,remaining_seconds=remaining_seconds,
  helper_only_addition='c0_reference.py, exact prior validated resource helper',helper_SHA256=sha(HERE/'helpers/c0_reference.py'),Agent_Source655_seed_params_limits_unchanged=True))
 save(HERE/'plan.json',dict(status='same32_cards_complete_prefixes_plus_unstarted_C0',jobs=jobs,normal_matches=32,logical_report_groups=len(jobs),new_Source_POST=0,performance_released=False,prior_plan_SHA256=sha(HERE/'instrument_v2/plan.json')))
 data={p.name:p.read_bytes() for p in (HERE/'helpers').glob('*.py')}
 for n,b in data.items():
  if n!='c0_reference.py':assert hashlib.sha256(b).hexdigest()==fixed['helpers_members'][n],n
 archive=HERE/'g1_native_helpers_v3.zip'
 with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(data.items()):z.writestr(n,b)
 save(HERE/'source_manifest.json',dict(fixed,bootstrap_revision=3,helpers_SHA256=sha(archive),helpers_bytes=archive.stat().st_size,helpers_members={n:hashlib.sha256(b).hexdigest() for n,b in data.items()},prior_manifest_SHA256=sha(HERE/'instrument_v2/source_manifest.json')))
 (HERE/'g1_native_helpers.zip').rename(HERE/'g1_native_helpers_revision2.zip');archive.rename(HERE/'g1_native_helpers.zip')
 save(parent/'resolution.json',dict(status='fully_completed_pairs_preserved_C0_unstarted',at=stamp(),primary_prefix='resource_prefix_2',remaining_cards='resource_C0_final',C0_matches_already_executed=0))
 print(dict(primary_verified=28,remaining_C0=4,new_repeated_games=0,CPU_retry_jobs_total=1,normal_resource_MiB=62))

if __name__=='__main__':main()
