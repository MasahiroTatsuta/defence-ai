"""射程/位置取りの2ルートを事前設計する。対戦・学習・API・モデルimportなし。"""
import csv
import hashlib
import heapq
import json
import math
from pathlib import Path
import subprocess
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OPS=('B26','H4','C0','A25','BenchMark')
SEEDS={
    'R':dict(diagnostic=list(range(26400000,26400003)),exploration=list(range(26400100,26400120)),confirmation=list(range(26400200,26400250)),zip=[26400600]),
    'P':dict(diagnostic=list(range(26400300,26400303)),exploration=list(range(26400400,26400420)),confirmation=list(range(26400500,26400550)),zip=[26400601])}


def read(path):return json.loads(Path(path).read_bytes())
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def save(name,value):(HERE/name).write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def schedule():
    rows=[];jobs=[]
    triple_orders=[('F','Ctrain','Pmix'),('Ctrain','Pmix','F'),('Pmix','F','Ctrain'),('Pmix','Ctrain','F'),('Ctrain','F','Pmix'),('F','Pmix','Ctrain')]
    for route in ('R','P'):
        for phase in ('exploration','confirmation'):
            all_seeds=SEEDS[route][phase];guard_n=5 if phase=='exploration' else 10
            for stage,opponents in [('main',OPS[:1]),('guard',OPS[1:])]:
                groups=[]
                for oi,opponent in enumerate(opponents):
                    seeds=all_seeds if stage=='main' else all_seeds[:guard_n]
                    for i,seed in enumerate(seeds):
                        for ci,color in enumerate(('Red','Blue')):
                            offset=i+oi+ci
                            # 三つずつのLatin block内だけを相手/陣営で回転させる。
                            # 6順列へ単純なoffsetを足すとn=10等で位置件数差2を生む。
                            order=(('F','Rcap') if offset%2==0 else ('Rcap','F')) if route=='R' else triple_orders[(3 if (i//3)%2 else 0)+offset%3]
                            pair=f'{route}_{phase}_{stage}_{seed}_{opponent}_{color}'
                            group=[dict(route=route,phase=phase,stage=stage,seed=seed,opponent=opponent,color=color,variant=arm,position=position,pair_id=pair,card_id=pair+'_'+arm) for position,arm in enumerate(order,1)]
                            groups.append(group);rows+=group
                per_job=12//len(groups[0]);batches=[groups[:1]]+[groups[n:n+per_job] for n in range(1,len(groups),per_job)]
                for index,batch in enumerate(batches,1):
                    jobs.append(dict(id=f'{route}_{phase}_{stage}_{index:03d}',route=route,phase=phase,stage=stage,first_full_recovery_gate=index==1,groups=batch))
    with (HERE/'cards.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    save('jobs.json',jobs)
    return rows,jobs


def packages():
    previous=read(ROOT/'experiments/2026-10-22_r0-detail-rest/zip_readiness.json')
    source=ROOT/previous['package']['path'];assert sha(source)==previous['package']['zip_sha256']
    with zipfile.ZipFile(source) as archive:
        assert archive.testzip() is None
        original={name:hashlib.sha256(archive.read(name)).hexdigest() for name in archive.namelist()}
        assert original==previous['package']['files_sha256']
        proposed=dict(original);changes={}
        for name in ('agent_config.json','config.json'):
            config=json.loads(archive.read(name));before=config['shotThresholdTable']
            assert before==[0.,.1,.2,.3,.4,.5]
            after=before[:-1]+[1.0];config['shotThresholdTable']=after
            content=json.dumps(config,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False)+'\n'
            proposed[name]=hashlib.sha256(content.encode()).hexdigest()
            changes[name]=dict(json_pointer='/shotThresholdTable/5',old=.5,new=1.,new_text_sha256=proposed[name],cardinality_before=6,cardinality_after=6)
        config=json.loads(archive.read('agent_config.json'))
    bound=read(ROOT/'experiments/2026-10-21_r0-confirmation-design/binding.json')
    opponents={}
    for opponent in ('H4','C0','A25','B26'):
        item=bound['packages'][opponent];path=ROOT/item['path'];assert sha(path)==item['zip_sha256']
        with zipfile.ZipFile(path) as archive:
            assert archive.testzip() is None and {n:hashlib.sha256(archive.read(n)).hexdigest() for n in archive.namelist()}==item['members']
        opponents[opponent]=item
    template=ROOT/'experiments/2026-10-20_reward-r1-main-retry2/job01/recovered/files/reward_r1_main_retry2_20261020T035154Z/main/R0/config.json'
    saved=read(template)
    return dict(frozen_R0=dict(path=str(source.relative_to(ROOT)),zip_sha256=sha(source),members=original,model_sha256=original['model.pth'],epoch=30,updates=13855),
        Rcap=dict(status='semantic_patch_designed_not_applied_or_packaged',changes=changes,expected_members_sha256=proposed,weight_sha256=original['model.pth'],
            factor='only final firing threshold entry 0.5 to 1.0; same six actions/NN/masks/weights',training_runs=0),
        P=dict(status='future_weights_unbound_no_training_started',initial_weight_sha256=original['model.pth'],shared_old_threshold_table=config['shotThresholdTable'],
            template_config=str(template.relative_to(ROOT)),template_config_sha256=sha(template),optimizer_and_replay='fresh identically in both arms; warm-start weights only',
            frozen_train_args=saved['train_args'],opponents_control_cycle=['H4','H4','C0','C0','H4','H4','C0','C0'],
            opponents_treatment_cycle=['H4','H4','C0','C0','A25','A25','A25','A25'],
            color_cycle=['Red','Blue','Red','Blue','Red','Blue','Red','Blue'],
            single_factor='opponent schedule only; position/reachability is a hypothesized mechanism, not a direct positional intervention',
            common_registry_in_both_arms=['H4','C0','A25'],never_train_against=['B26','BenchMark'],
            seconds_per_arm=10800,total_gpu_notebook_cap_seconds=28800,same_physical_T4_uuid_required=True,
            paired_training_seed=26304001,scenario_seed_first=26300000,scenario_seed_last=26302047,replay_seed=26303001,max_issued=2048,
            train_order=['Ctrain','Pmix'],training_seed_pairs=1,training_order_not_counterbalanced=True,
            selection='maximum-update atomic checkpoint saved before arm-start + 10800 seconds; no score-based selection',
            drain_per_arm_seconds=300,minimum_completed=16,minimum_updates=1000,minimum_epoch=3,
            candidate_certificate_requirements=['initial R0 weight SHA','old agent/model config SHA','shared reward alpha zero','full state dict CPU reload and all tensors finite',
                'weight differs from R0 start','minimum episodes/updates/epoch','saved timestamp before deadline','same physical T4 UUID','normalized configs differ only in schedule and labels/paths',
                'Pmix completed learning-contributing A25 episodes in both colors','frozen opponents excluded from gradient and opponent parameters unchanged'],
            matched_time_not_matched_experience_volume=True,required_reports=['completed and issued episodes','updates','replay reuse','policy lag','device UUID','all checkpoint timestamps','gradient/finite-state health']),
        opponent_packages=opponents,benchmark_binding=dict(environment_source_sha256=sha(ROOT/'experiments/2026-10-21_r0-extra-rest/campaign.json'),
            files=read(ROOT/'experiments/2026-10-22_r0-detail-first/implementation/plan.json')['base_files']),
        previous_ready_certificate_sha256=sha(ROOT/'experiments/2026-10-22_r0-detail-rest/zip_readiness.json'))


def seeds():
    proposed={s for route in SEEDS.values() for values in route.values() for s in values}
    train=set(range(26300000,26302048))|{26303001,26304001}
    names=subprocess.check_output(['rg','--files','experiments','-g','metrics.json','-g','card.json','-g','cards.csv','-g','*spec*.json','-g','*plan*.json','-g','seed_ledger.json'],cwd=ROOT,text=True).splitlines()
    known=set();intervals=[];pins={}
    def visit(value):
        if isinstance(value,dict):
            for key,child in value.items():
                if 'seed' in key.lower():
                    if type(child) is int:known.add(child)
                    elif isinstance(child,list):known.update(x for x in child if type(x) is int)
                visit(child)
            if type(value.get('seed')) is int and type(value.get('max_issued')) is int:intervals.append((value['seed'],value['seed']+value['max_issued']-1))
            for first,last in [('scenario_seed_first','scenario_seed_last')]:
                if type(value.get(first)) is int and type(value.get(last)) is int:intervals.append((value[first],value[last]))
            for key in ('training_ranges','known_training_ranges'):
                for pair in value.get(key,[]):
                    if isinstance(pair,list) and len(pair)==2 and all(type(x) is int for x in pair):intervals.append(tuple(pair))
        elif isinstance(value,list):
            for child in value:visit(child)
    for name in sorted(names):
        path=ROOT/name
        if HERE in path.parents:continue
        pins[name]=sha(path)
        if path.suffix=='.csv':
            for row in csv.DictReader(path.open()):
                if row.get('seed'):known.add(int(row['seed']))
        else:visit(read(path))
    overlap=(proposed|train)&known
    range_overlap=sorted(s for s in proposed|train if any(lo<=s<=hi for lo,hi in intervals))
    assert not overlap and not range_overlap and not proposed&train
    return dict(status='no_known_collision_design_only_not_live_reservation',cpu=SEEDS,training=dict(first=26300000,last=26302047,replay=26303001,learner=26304001),
        known_values=len(known),scanned_files=len(pins),source_files_sha256=pins,known_intervals=sorted(set(intervals)),overlap=sorted(overlap),range_overlap=range_overlap,
        previous_consumed_confirmation_seeds_not_reused=True,unknown_random_training_history_not_guaranteed=True,cpp_rng_internal_state_captured=False)


def makespan(values):
    if not values:return 0.
    # 各ステージ最初の1job全回収後に最大5並列。
    slots=[0.]*5;heapq.heapify(slots)
    for value in values[1:]:heapq.heappush(slots,heapq.heappop(slots)+value)
    return values[0]+max(slots)


def budget(jobs):
    measured=read(HERE/'measured_resources.json');gzip_probe=read(HERE/'lossless_compression_probe.json');xz_probe=read(HERE/'lossless_xz_probe.json')
    original={key:value['max_bytes'] for key,value in measured['condition_metrics'].items()}
    gzip9={r['condition']:r['lossless_recompressed_match_bytes'] for r in gzip_probe['conditions']}
    xz={r['condition']:r['lossless_xz_match_bytes'] for r in xz_probe['conditions']}
    latest=ROOT/'experiments/2026-10-23_public-r0-ready-recovery/summary.json';public=read(latest)
    baseline=read(ROOT/'experiments/2026-10-22_r0-detail-rest/zip_readiness.json')['all_retained_including_ready_zip_and_desktop_bytes']+sum(source['bytes'] for source in public['sources'])
    rows=[]
    for route in ('R','P'):
        for encoding,values in [('current_gzip1',original),('future_gzip9',gzip9),('future_xz6',xz)]:
            for multiplier in (1.,1.25,1.5):
                stages=[];total=0
                fixed=math.ceil(measured['max_job_fixed_and_api_bytes']*multiplier)+2*1024**2
                for phase in ('exploration','confirmation'):
                    for stage in ('main','guard'):
                        byte_values=[];time_values=[]
                        for job in [j for j in jobs if (j['route'],j['phase'],j['stage'])==(route,phase,stage)]:
                            cards=[c for group in job['groups'] for c in group]
                            raw=sum(math.ceil(multiplier*max(values[f'{arm}:{c["opponent"]}:{c["color"]}'] for arm in ('C0','R0'))) for c in cards)
                            seconds=sum(multiplier*max(measured['condition_metrics'][f'{arm}:{c["opponent"]}:{c["color"]}']['max_seconds'] for arm in ('C0','R0')) for c in cards)
                            byte_values.append(raw+fixed);time_values.append(seconds+900)
                        total+=sum(byte_values)
                        stages.append(dict(phase=phase,stage=stage,jobs=len(byte_values),forecast_raw_bytes=sum(byte_values),forecast_hours=makespan(time_values)/3600))
                reserves=dict(diagnostic_all_raw_bytes=129*1024**2,retry_all_raw_bytes=128*1024**2,final_zip_tests_and_two_local_copies_bytes=128*1024**2,
                    gpu_training_outputs_bytes=256*1024**2 if route=='P' else 0)
                retained=baseline+total+sum(reserves.values())
                rows.append(dict(route=route,encoding=encoding,multiplier=multiplier,stages=stages,performance_raw_bytes=total,reserves=reserves,total_retained_bytes=retained,total_retained_gib=retained/1024**3,
                    fits_output=retained<=5*1024**3,exploration_forecast_hours=sum(s['forecast_hours'] for s in stages if s['phase']=='exploration'),confirmation_forecast_hours=sum(s['forecast_hours'] for s in stages if s['phase']=='confirmation'),
                    gpu_notebook_hours=8 if route=='P' else 0,forecast_only_no_execution_release=True))
    recommended={route:next(x for x in rows if (x['route'],x['encoding'],x['multiplier'])==(route,'future_gzip9' if route=='R' else 'future_xz6',1.5)) for route in ('R','P')}
    combined=baseline+sum(x['performance_raw_bytes']+sum(x['reserves'].values()) for x in recommended.values())
    return dict(status='measured_old_workloads_forecast_future_candidates_not_measured',baseline_retained_bytes=baseline,baseline_source_sha256=sha(ROOT/'experiments/2026-10-22_r0-detail-rest/zip_readiness.json'),
        cap_bytes=5*1024**3,old_match_count=840,compression_sample_count=20,per_job_setup_and_recovery_forecast_seconds=900,scenarios=rows,
        recommended_scenarios= recommended,combined_routes_total_retained_bytes=combined,combined_routes_fits=combined<=5*1024**3,
        no_outputs_deleted_or_recompressed_in_place=True,compression_native_implementation_and_neutrality_not_verified=True,
        required_release='actual candidate pilot resources + lossless parser/archive binding + all future leases/retry/ZIP fit; P GPU cannot start unless end-to-end forecast fits',
        queue_rate_limit_retries_not_bounded_by_forecast=True,unknown_future_candidate_trajectories=True)


def main():
    rows,jobs=schedule();save('arm_bindings.json',packages());save('seed_ledger.json',seeds());save('budget_report.json',budget(jobs))
    spec=dict(status='design_only_not_implemented_or_launched',source_commit='ab297184',
        evidence=dict(diagnostic_sha256=sha(ROOT/'experiments/2026-10-22_r0-detail-rest/diagnostic_analysis.json'),public_summary_sha256=sha(ROOT/'experiments/2026-10-23_public-r0-ready-recovery/summary.json')),
        routes=dict(R=dict(variants=['F','Rcap'],performance_matches=520,diagnostic_matches=14,final_zip_matches_if_pass=7,primary_contrasts=[['Rcap','F']],gpu_hours=0),
            P=dict(variants=['F','Ctrain','Pmix'],performance_matches=780,diagnostic_matches=20,final_zip_matches_if_pass=7,primary_contrasts=[['Pmix','Ctrain'],['Pmix','F']],gpu_hours=6)),
        primary_opponents=['B26'],guard_opponents=list(OPS[1:]),known_opponents_not_unseen_population=True,
        sample_sizes=dict(exploration_primary_seeds=20,confirmation_primary_seeds=50,exploration_guard_seeds=5,confirmation_guard_seeds=10),
        previous_300_680_template_never_launched=True,new_counts_fixed_before_new_scores=True,
        statistic=dict(unit='seed; average Red/Blue within each opponent, and equal weight across four guards',minimum_positive_se=True,primary='mean>0 and mean>=2SE and one-sided paired Student-t p<=0.025',
            multiplicity='two planned candidate claims; Bonferroni 0.025 one-sided each at independent confirmation; P claim requires both Ctrain and F contrasts (intersection-union)',
            assumptions='Student-t calibration assumes independent approximately normal paired seed differences; no distribution-free or C++ RNG independence guarantee',
            exploratory_results_not_pooled_with_confirmation=True,guard='equal-mixture and each opponent mean>=0; no opponent/color negative 2SE',guard_not_noninferiority_proof=True),
        gates=['freeze actual candidate bytes before performance scores','first R0/Rcap pair or F/Ctrain/Pmix triple API all-raw audit before subsequent jobs',
            'same-arm normal/detail exact-neutrality for new Rcap/Pmix and encoding verification; not across different policies',
            'fixed-N exploration main pass then guard pass; failure stops unstarted stages','only exploration all-pass unlocks disjoint confirmation main then guard',
            'all raw/error/resource/weight/initial physical/RNG/cold/reset audits; no missing or failed trial counted',
            'performance passes yield candidate only; actual final ZIP offline 7 and Desktop identity before ZIP readiness'],
        same_cpu_fresh_process=True,compare_initial_physical_state_and_public_rng=True,full_configs_expected_to_differ_only_at_allowlisted_policy_settings=True,
        arm_order='R alternating with color inversion; P six prespecified permutations; per-position imbalance <=1',
        diagnostic_plan=dict(R='three fresh seeds B26 both colors F/Rcap (12) plus same-arm Rcap normal/detail pair (2); first pair included in 12',
            P='three fresh seeds B26 both colors F/Ctrain/Pmix (18) plus same-arm Pmix normal/detail pair (2); first triple included in 18',
            performance_samples_added=0,activation_evidence=dict(R='actual configured final index and sampled eligible RNorm/command changes; not diagnostic score',
                P='actual common/changed training schedule, A25 experience in both colors, and frozen opponent no-gradient proof'),no_diagnostic_score_gate=True),
        resource_limits=dict(cpu=4,action_seconds=3,memory_gib=7.5,internet=False,warmup=False,max_parallel=5,match_outer_seconds=1800,max_matches_per_job=12,notebook_hours=8,
            exploration_stage_hours=24,confirmation_stage_hours=48,total_output_bytes=5*1024**3,minimum_free_bytes=12*1024**3),
        release_status=dict(R='gzip9 resource forecast may fit; archive/reader implementation and native neutral/resource gate still required',P='resource gate not released; no GPU until all downstream retained-output budget fits',
            combined_routes='not reserved together; recompute from increased retained baseline before any later route'),
        monitoring=dict(script_poll_seconds=30,status_get_seconds=60,unresponsive_seconds=300,api_running_is_progress=False,preserve_and_recover_all_attempts=True,model_reads='changes/errors/completion'),
        combined_Rcap_Pmix_policy_not_tested_or_authorized_for_adoption=True,selection='fixed priority R if both candidates qualify; no highest-score selection or claim R beats P; switching a later incumbent requires a new head-to-head design',
        api_posts=0,new_training_runs=0,new_native_matches=0,local_ml_ray_runs=0,agent_changed=False,ready_zip_changed=False)
    save('comparison_spec.json',spec)
    save('manifest.json',dict(status='design_artifacts_bound_not_execution_ready',files_sha256={p.name:sha(p) for p in HERE.iterdir() if p.is_file() and p.name not in ('manifest.json','verification.json')}))
    print({route:spec['routes'][route]['performance_matches'] for route in ('R','P')})
    print({route:(v['total_retained_gib'],v['fits_output']) for route,v in read(HERE/'budget_report.json')['recommended_scenarios'].items()})


if __name__=='__main__':main()
