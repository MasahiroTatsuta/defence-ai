"""設計票・全カード・依存job・保持予算を生成。外部通信/POST/MLを実行しない。"""
import csv,hashlib,itertools,json,math,shutil,subprocess,zipfile
from pathlib import Path

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];MIB=1024**2
ARMS=('R0','Ctrain','Pmix');OPS=('B26','A25');COLORS=('Red','Blue')
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save(name,value):
 (HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def measured_bytes(root):return sum(p.stat().st_size for p in root.rglob('*') if p.is_file() and '__pycache__' not in p.parts)

def build():
 old=ROOT/'experiments/2026-11-04_pmix-cpu-plan';smoke=ROOT/'experiments/2026-11-05_v120-cpu-impact'
 parent=read(old/'full_future_budget.json');closed=read(old/'completion.json');native=read(smoke/'completion.json')
 assert closed['status']=='selected_R0_zip_ready_fresh_scope_complete' and closed['confirmation_not_started']
 assert native['status']=='v120_CPU_smoke_and_native_impact_independently_verified'
 binding=read(old/'implementation/binding.json');original=read(old/'implementation/plan.json')
 manifest_path=Path(read(old/'publication/completion.json')['manifest_file']);manifest=read(manifest_path)
 weights={};opponents={}
 for arm in ARMS:
  path=manifest_path.parent/(arm+'.zip');pin=manifest['arms'][arm]
  assert sha(path)==pin['zip_sha256']
  with zipfile.ZipFile(path) as z:
   assert z.testzip() is None and len(z.namelist())==13
   members={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()};assert members==pin['members_sha256']
  weights[arm]=dict(path=str(path.relative_to(ROOT)),zip_sha256=pin['zip_sha256'],model_sha256=members['model.pth'],members_sha256=members,
    v120_native_status='R0_four_matches_verified' if arm=='R0' else 'pending_new_qualification')
 for arm,name in [('A25','learnera25_20261017_experimental.zip'),('B26','learnerb26_20261017_experimental.zip')]:
  p=ROOT/'submissions'/name
  with zipfile.ZipFile(p) as z:
   assert z.testzip() is None
   members={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()};assert members==binding['packages'][arm]['members']
  opponents[arm]=dict(path=str(p.relative_to(ROOT)),zip_sha256=sha(p),model_sha256=members['model.pth'],members_sha256=members,
   ancestry='C0-derived; not fully independent unseen population',v120_native_status='pending_new_qualification')
 opponents['B26']['training_exposure']='Pmix trained on this fixed opponent; not an unseen-opponent test'
 opponents['A25']['training_exposure']='not exact training weight, but shares C0 ancestry'
 opponents['C0']=dict(model_sha256=binding['c0_members']['model.pth'],members_sha256=binding['c0_members'],v120_native_status='pending_new_qualification')
 opponents['H4']=dict(members_sha256=original['h4_members'],v120_native_status='v120_smoke_verified')
 opponents['BenchMark']=dict(members_sha256={k.removeprefix('Agents/BenchMark/'):v for k,v in original['base_files'].items() if k.startswith('Agents/BenchMark/')},v120_native_status='v120_smoke_verified')
 for key in ('A25','B26'):opponents[key].update(kernel_ref='masahirotatsuta/defence-ai270',kernel_version=1)
 opponents['C0'].update(kernel_ref='masahirotatsuta/defence-ai295',kernel_version=1)
 for key in ('H4','BenchMark'):opponents[key].update(kernel_ref='masahirotatsuta/defence-ai226',kernel_version=1)
 assert all(weights[a]['members_sha256']['R8ContestPyAgentSample01.py']==weights['R0']['members_sha256']['R8ContestPyAgentSample01.py'] for a in ARMS)
 for arm in ARMS:
  assert all(value==weights['R0']['members_sha256'][name] for name,value in weights[arm]['members_sha256'].items() if name not in ('model.pth','checkpoint.json'))
 save('bindings.json',dict(distribution=read(smoke/'distribution_manifest.json'),dataset_ref=read(smoke/'dataset_verified.json')['ref'],dataset_version=1,
  saved_dataset_receipt_sha256=sha(smoke/'dataset_verified.json'),runtime_kernel_ref='masahirotatsuta/defence-ai226',runtime_version=1,candidate_kernel_ref='masahirotatsuta/defence-ai504',candidate_version=1,
  runtime_bundle_manifest_sha256=read(ROOT/'experiments/2026-11-04_pmix-cpu-resource/campaign.json')['bundle_manifest_sha256'],docker_image=read(ROOT/'experiments/2026-11-04_pmix-cpu-resource/campaign.json')['docker_image'],weights=weights,opponents=opponents,
  candidate_manifest_sha256=sha(manifest_path),native_completion_sha256=sha(smoke/'completion.json'),main_gate_sha256=sha(ROOT/'experiments/2026-11-02_pmix-gpu2-release/main_gate.json'),live_service_rechecked=False))
 ranges=dict(neutrality=list(range(27850000,27850002)),resource=list(range(27850100,27850110)),exploration=list(range(27851000,27851020)),confirmation=list(range(27852000,27852045)),final_zip=list(range(27853000,27853007)))
 seeds=[s for values in ranges.values() for s in values];assert len(seeds)==len(set(seeds))==84
 save('seed_candidates.json',dict(status='candidates_not_reserved',ranges=ranges,known_collision_audit_complete=False,paired_color_opponent_variant_reuse_intentional=True,unrecorded_CPP_RNG_nonoverlap_not_guaranteed=True))
 cards=[];jobs=[]
 orders=[ARMS,ARMS[1:]+ARMS[:1],ARMS[2:]+ARMS[:2],(ARMS[0],ARMS[2],ARMS[1]),(ARMS[2],ARMS[1],ARMS[0]),(ARMS[1],ARMS[0],ARMS[2])]
 def card(phase,seed,opponent,color,variant,position,block,mode='measured'):
  c=dict(card_id=f'V120P_{phase}_{opponent}_{color}_{seed}_{variant}_{mode}',phase=phase,seed=seed,opponent=opponent,color=color,variant=variant,position=position,block_id=block,mode=mode,performance_sample=phase in ('exploration','confirmation'))
  cards.append(c);return c
 def job(phase,items,requires=(),kind='three_arm',group=''):
  jid=f'{phase}_{group}_{sum(j["phase"]==phase for j in jobs)+1:03d}'
  cap=sum(8*MIB if c['phase']=='neutrality' else 4*MIB for c in items)+MIB
  gate={'neutrality':['new_Source_all_API_verified','seed_reservation_and_budget_live_ready'],'resource':['native_qualification_passed'],'exploration':['resource_maxima_times1p5_reforecast_passed'],'confirmation':['one_candidate_locked_from_complete_exploration','remaining_budget_reforecast_passed'],'final_zip':['selected_actual_ZIP_frozen','all_submitted_versions_recovered_at_selection']}[phase]
  j=dict(id=jid,phase=phase,cards=[c['card_id'] for c in items],requires=list(requires),requires_gates=gate,release_required=True,kind=kind,all_raw_cap_bytes=cap,case_seconds=1800,nonmatch_seconds=1800,queue_recovery_in_phase_buffer=True,normal_execution_seconds=1800*(len(items)+1),notebook_session_seconds=21600,first_gate=group=='first' or group.endswith('_first'))
  jobs.append(j);return jid
 pairs=[]
 for ci,color in enumerate(COLORS):
  for arm in ARMS:
   block=f'neutral_{color}_{arm}';pairs.append([card('neutrality',ranges['neutrality'][ci],'B26',color,arm,i+1,block,mode) for i,mode in enumerate(('normal','measured'))])
 nfirst=job('neutrality',pairs[0],kind='normal_measured_pair',group='first')
 job('neutrality',sum(pairs[1:4],[]),[nfirst],kind='normal_measured_pairs',group='rest');job('neutrality',sum(pairs[4:],[]),[nfirst],kind='normal_measured_pairs',group='rest')
 blocks=[]
 for i,(op,color) in enumerate(itertools.product(('H4','C0','A25','B26','BenchMark'),COLORS)):
  block=f'resource_{op}_{color}';blocks.append([card('resource',ranges['resource'][i],op,color,a,p+1,block) for p,a in enumerate(orders[i%6])])
 prior=[j['id'] for j in jobs if j['phase']=='neutrality'];rfirst=job('resource',blocks[0],prior,group='first')
 for i in range(1,len(blocks),3):job('resource',sum(blocks[i:i+3],[]),[rfirst],group='rest')
 for phase in ('exploration','confirmation'):
  prior=[j['id'] for j in jobs if j['phase']==('resource' if phase=='exploration' else 'exploration')]
  phase_first=None
  for op in OPS:
   blocks=[]
   for si,seed in enumerate(ranges[phase]):
    for ci,color in enumerate(COLORS):
     block=f'{phase}_{op}_{seed}_{color}';blocks.append([card(phase,seed,op,color,a,p+1,block) for p,a in enumerate(orders[(si*2+ci)%6])])
   first=job(phase,blocks[0],prior+([phase_first] if phase_first else []),group=op+'_first')
   if phase_first is None:phase_first=first
   for i in range(1,len(blocks),3):job(phase,sum(blocks[i:i+3],[]),[first],group=op+'_rest')
 final=[]
 for i,(op,color) in enumerate([('H4','Red'),('H4','Blue'),('BenchMark','Red'),('BenchMark','Blue'),('C0','Red'),('C0','Blue'),('SELECTED','Red')]):
  final.append(card('final_zip',ranges['final_zip'][i],op,color,'SELECTED',1,'final_zip_'+str(i)))
 zfirst=job('final_zip',final[:1],kind='actual_zip_first',group='first');job('final_zip',final[1:],[zfirst],kind='actual_zip_rest',group='rest')
 counts={p:sum(c['phase']==p for c in cards) for p in ranges};assert counts==dict(neutrality=12,resource=30,exploration=240,confirmation=540,final_zip=7)
 jc={p:sum(j['phase']==p for j in jobs) for p in ranges};assert jc==dict(neutrality=3,resource=4,exploration=28,confirmation=62,final_zip=2)
 save('cards.json',cards);save('jobs.json',jobs)
 raw_closed=[ROOT/'experiments/2026-11-04_pmix-cpu-resource',ROOT/'experiments/2026-11-04_pmix-cpu-exploration']
 old_bytes=sum(measured_bytes(p) for p in raw_closed)
 smoke_bytes=measured_bytes(smoke)+sum((ROOT/n).stat().st_size for n in ['zip_data/simulator_v1.2.0_kaggle_input.zip','zip_data/simulator_v120_kaggle_roundtrip.zip'])
 assert old_bytes+8*MIB<=224*MIB and smoke_bytes+16*MIB<=128*MIB
 retained=dict(all_preexisting_and_GPU_full_reservation_retained=parent['components']['all_preexisting_and_gpu_reservations_retained'],completed_old_CPU_150_and_all_failures=224*MIB,completed_v120_inputs_and_all_five_versions=128*MIB,prior_protocol_metadata=256*MIB,prior_publication_and_candidate_Input=128*MIB,prior_ZIP_copies=128*MIB)
 fresh=dict(native_qualification12_and_resource30=sum(j['all_raw_cap_bytes'] for j in jobs if j['phase'] in ('neutrality','resource')),exploration240=sum(j['all_raw_cap_bytes'] for j in jobs if j['phase']=='exploration'),confirmation540=sum(j['all_raw_cap_bytes'] for j in jobs if j['phase']=='confirmation'),shared_failure_and_nonresponse_retry=128*MIB,actual_selected_ZIP_seven=sum(j['all_raw_cap_bytes'] for j in jobs if j['phase']=='final_zip'),private_Source_and_full_recovery=16*MIB,new_protocol_metadata=8*MIB,new_two_selected_ZIP_copies=16*MIB)
 total=sum(retained.values())+sum(fresh.values());assert total<=16*1024**3
 save('full_pipeline_budget.json',dict(status='proposed_design_within_approved_cap_not_activated',retained_components=retained,new_components=fresh,total_reserved_bytes=total,cap_bytes=16*1024**3,headroom_bytes=16*1024**3-total,parent_budget_sha256=sha(old/'full_future_budget.json'),parent_completion_sha256=sha(old/'completion.json'),v120_closed_completion_sha256=sha(smoke/'completion.json'),original_reservations_unchanged=True,old_originals_deleted=False,new_GPU_seconds=0,carried_GPU_seconds='64219.225',GPU_cap_seconds=79200,GPU_unreserved_remaining_seconds='14980.775',new_retraining_included=False,
  closure_measurement=dict(old_CPU_actual_bytes=old_bytes,old_CPU_future_allowance_bytes=8*MIB,old_CPU_cap_bytes=224*MIB,v120_scope_actual_with_input_copies_bytes=smoke_bytes,v120_future_allowance_bytes=16*MIB,v120_scope_cap_bytes=128*MIB),concurrency=dict(service_CPU_max=5,legacy_unresolved_CPU_reserved=2,new_CPU_parallel_max=3,service_GPU_max=2,new_GPU=0),case_cap_bytes=4*MIB,native_case_cap_bytes=8*MIB,job_fixed_all_API_and_host_cap_bytes=MIB,active_failure_extra_each_bytes=16*MIB,three_active_failure_reserve_bytes=48*MIB,largest_single_retry_with_extra_bytes=max(j['all_raw_cap_bytes'] for j in jobs)+16*MIB,all_active_failure_plus_largest_retry_fits=48*MIB+max(j['all_raw_cap_bytes'] for j in jobs)+16*MIB<=128*MIB))
 save('time_budget.json',dict(status='proposed_deadlines_not_started',overall_hours=192,clock_origin='first new Source publication POST or first preparation command of actual execution, whichever earlier; never reuse or reset old study clocks',CPU_match_timeout_seconds=1800,normal_nonmatch_per_job_seconds=1800,Notebook_seconds=21600,phase_base_hours=dict(source=3,neutrality=6,resource=8,exploration=48,confirmation=104,final_zip=5),phase_hard_max_hours=dict(source=6,neutrality=12,resource=16,exploration=60,confirmation=120,final_zip=12),retry_shared_hours=12,additional_shared_queue_recovery_hours=2,unassigned_overall_headroom_hours=4,phase_overrun_requires_shared_pool_debit=True,hard_phase_limits_not_additive_global192_dominates=True,retry_inside_phase_and_overall_caps=True,retries_recovery_queue_count_toward_all_clocks=True,normal_parallel=3,normal_jobs=len(jobs),ordinary_matches=len(cards),Source_publication_jobs=1,model_periodic_wake=False,monitor_interval_seconds=30,no_saved_progress_seconds=300))
 save('protocol.json',dict(schema='v120-fixed-weight-comparison-v1',status='design_only',distribution_version='1.2.0',arms=list(ARMS),selection_candidates=['Ctrain','Pmix'],fallback='R0',primary_opponents=list(OPS),diagnostic_opponents=['H4','C0','A25','B26','BenchMark'],counts=counts,job_counts=jc,max_normal_matches=829,
  exploration_seed_units_per_opponent=20,confirmation_seed_units_per_opponent=45,experimental_unit='scenario seed; Red/Blue mean; all three arms share initial physical scenario within each block',UUID_and_observation_equality_not_assumed=True,old_or_smoke_scores_pooled=False,resource_scores_used_for_selection=False,raw_score_contract='official_v120_raw_S_no_clipping',direction='larger is better',minimum_positive_SE=2,per_color_negative_SE_stop=2,
  candidate_route='four positive contrasts: candidate minus each other arm on B26 and A25',candidate_route_p='maximum of the four one-sided Student p values (intersection-union)',exploration_family_alpha=.025,exploration_multiple_candidates='Holm across the two composite candidate p values; initial threshold .0125',confirmation_alpha=.025,confirmation_candidate_frozen_before_first_confirmation_POST=True,confirmation_not_pooled_with_exploration=True,SE_zero='not adopted; do not fabricate infinite significance',missing_error_nan='invalid stage; never add to success',all_four_selected_candidate_confirmation_contrasts_required=True,
  native_neutrality_gate='same captured policy input/hidden/RNG strict replay: action, model outputs, post-hidden and post-RNG equality; hash and trace do not mutate native calls; do not infer neutrality from equal outcome under uncontrolled UUIDs',lazy_model_and_policy_reset_state_must_match=True,joint_policy_call_order_and_opponent_RNG_must_match=True,StaticMaskScope_must_be_restored=True,first_R0_normal_measured_pair_full_API_recovery=True,native_first_pair_then_rest10=True,first_three_arm_block_of_each_opponent_stage_full_recovery=True,performance_gates_only_after_all_two_opponents_complete=True,actual_selected_ZIP7_before_export=True,final_ZIP_matches_are_diagnostic_only=True,early_statistical_peeking=False,performance_false_improvement_not_promised=True,launch_ready=False))
 save('readiness.json',dict(status='design_complete_execution_closed',launch_ready=False,checks=dict(all_prior_closures_and_bytes_checked=True,local_candidate_opponent_ZIP_CRC_SHA_checked=True,full_plan_arithmetic_checked=True),pending=['complete archived seed audit and actual seed reservation','freeze v1.2.0 native/measurement Source and independent replay auditor','current Dataset/Kernel Input version/image/live CPU and retention/free-disk preflight','publish and recover private Source with full API audit','first R0 normal/measured pair and remaining native12 qualification','resource30 reforecast at measured maxima times1.5 including all per-job API/host bytes'],service_POSTs_this_task=0,new_CPU_matches=0,new_GPU_seconds=0))
 return dict(matches=len(cards),jobs=len(jobs),counts=counts,job_counts=jc,total_reserved_bytes=total,headroom_bytes=16*1024**3-total)

if __name__=='__main__':print(json.dumps(build(),ensure_ascii=False))
