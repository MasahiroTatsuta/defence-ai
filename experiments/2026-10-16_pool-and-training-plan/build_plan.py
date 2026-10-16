"""事前計画・全CPUカード・設定の固定。標準ライブラリのみ。実行/通信機能なし。"""
from collections import Counter
import csv
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = '513abdf'
SAMPLE = 'simulator/sample/scripts/R8Contest/HandyRLSample'
OLD_GPU = 'experiments/2026-09-21_gpu-duration/recovered/gpu_duration_20260921T141918Z_a9558c/training_config.yaml'
NAMES = dict(H4='h4_20261013_candidate', C0='learner50_20261014_candidate')
PINS = dict(H4='7783eb6d5c4837c7b274515113f8ef78050accb5fe654ff433445d87428e40e5',
            C0='e5ae091196bb2d084a8029c430b0fa9b9cb17adf5ca0bc2cd04be12b2ecbc994')


def read(path):
    return json.loads(path.read_bytes())


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for part in iter(lambda: f.read(1024*1024), b''):
            h.update(part)
    return h.hexdigest()


def save(name, value):
    (HERE/name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n')


def seeds_in(value):
    result = set()
    if isinstance(value, dict):
        for key, item in value.items():
            if 'seed' in key.lower():
                if type(item) is int and 26_000_000 <= item < 27_000_000:
                    result.add(item)
                elif isinstance(item, list):
                    result.update(x for x in item if type(x) is int and 26_000_000 <= x < 27_000_000)
            result.update(seeds_in(item))
    elif isinstance(value, list):
        for item in value:
            result.update(seeds_in(item))
    return result


def main():
    archive_specs = {}
    for label, name in NAMES.items():
        p = ROOT/f'submissions/{name}.zip'
        assert sha(p) == PINS[label]
        with zipfile.ZipFile(p) as z:
            assert z.testzip() is None
            members = {n: hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
        archive_specs[label] = dict(path=str(p.relative_to(ROOT)), bytes=p.stat().st_size,
                                    sha256=PINS[label], members=members)
    old = read(ROOT/'experiments/2026-10-15_loss-driven-plan/schedule.json')
    binding = read(ROOT/'experiments/2026-10-16_nr1-behavior/binding.json')
    source_names = [
        'docs/RULES.md', 'kaggle_nb/distributions/v1.1.0.json',
        'experiments/2026-10-16_seminar-and-public-review/direction.md',
        'experiments/2026-10-16_seminar-and-public-review/audit.json',
        'experiments/2026-10-16_seminar-and-public-review/code_audit.json',
        'experiments/2026-10-15_loss-driven-plan/plan.md',
        'experiments/2026-10-15_loss-driven-plan/seed_ledger.json',
        'experiments/2026-10-16_nr1-behavior/binding.json',
        'experiments/2026-10-16_nr1-behavior/verification.json',
        'experiments/2026-09-30_b42-l50-fresh/final_result.md',
        'experiments/2026-09-29_h4-numeric-diagnostics/diagnostic_result.md',
        'experiments/2026-09-29_h4-numeric-diagnostics/numeric_diagnostics.py',
        'experiments/2026-09-29_h4-numeric-diagnostics/patch_training.py',
        'experiments/2026-09-29_h4-numeric-diagnostics/recovered/gpu_h4_diag_20260929T013847Z_a1ac36/kernel-metadata.json',
        'experiments/2026-09-17_gpu-smoke/payload_manifest.json',
        'experiments/2026-09-21_gpu-duration/recovered/gpu_duration_20260921T141918Z_a9558c/summary.json',
        'experiments/2026-09-28_h4-gpu-comparison/comparison_matchmaker.py', OLD_GPU,
        'simulator/core_plugins/MatchMaker/MatchMaker/TwoTeamCombatMatchMaker.py',
        'simulator/user_plugins/r8_contest_models/r8_contest_models/R8ContestTwoTeamCombatMatchMaker.py',
        'simulator/sample/modules/r8_contest_sample/r8_contest_sample/R8ContestPyRewardSample01.py',
        'simulator/sample/modules/r8_contest_sample/r8_contest_sample/R8ContestPyRewardSample02.py',
        f'{SAMPLE}/handyrl/train.py', f'{SAMPLE}/handyrl/generation.py',
        f'{SAMPLE}/handyrl/envs/ASRC/ASRCAISim1.py',
        f'{SAMPLE}/R8_contest_open_sample_S_phase2.yaml',
        *[f'{SAMPLE}/configs/{n}' for n in ('R8_contest_open_mission_config.json',
            'R8_contest_open_asset_placeholder.json', 'R8_contest_learning_config_S_phase2_dense.json',
            'R8_contest_agent_ruler_reward_models.json')],
    ]
    save('source_manifest.json', dict(planning_base_commit=BASE,
        sources_sha256={n: sha(ROOT/n) for n in source_names}, archives=archive_specs,
        cpu_environment=old['environment'], distribution=read(ROOT/'kaggle_nb/distributions/v1.1.0.json'),
        v110_input=dict(path='zip_data/simulator_v1.1.0_kaggle_input.zip',
                        sha256=sha(ROOT/'zip_data/simulator_v1.1.0_kaggle_input.zip')),
        nr1_candidate_sources_sha256=binding['candidate_source_sha256'], nr1_rule_sha256=binding['rule_sha256'],
        runtime_rehashed=False, remote_api_checked=False, native_or_weight_load=False))

    ranges = dict(
        NR1=dict(diagnostic=[26101700], exploration=list(range(26101710,26101730)),
                 confirmation=list(range(26101740,26101790)), final_zip=[26101790]),
        T1=dict(adapter=[26101800], diagnostic=[26101801], exploration=list(range(26101810,26101830)),
                confirmation=list(range(26101840,26101890)), final_zip=[26101890]))
    reserved = set().union(*(set(xs) for r in ranges.values() for xs in r.values()))
    prior, inventory = set(), {}
    canonical = {'campaign.json','design.json','validation_plan.json','manifest.json','execution.json',
                 'build_manifest.json','comparison_spec.json','seed_ledger.json','seed_preflight.json','plan.json','binding.json'}
    names = subprocess.check_output(['git','ls-tree','-r','--name-only',BASE,'--','experiments','kaggle_nb'],cwd=ROOT,text=True).splitlines()
    for name in names:
        p = ROOT/name
        if p.name in canonical and p.is_file():
            found = seeds_in(read(p))
            if found:
                prior.update(found)
                inventory[name] = dict(sha256=sha(p), seed_count=len(found))
    previous_ledger = read(ROOT/'experiments/2026-10-15_loss-driven-plan/seed_ledger.json')
    prior.update(previous_ledger['new_reserved_seeds'])
    prior.update(previous_ledger['preserved_prior_NR1_reservations'])
    prior.update(range(26100630,26100650))  # 旧計画build_plan.pyが明示して保持した20予約。
    assert not prior & reserved
    save('seed_ledger.json', dict(planning_base_commit=BASE, prior_sources=inventory,
        inherited_explicit_range=dict(first=26100630,last=26100649,source='experiments/2026-10-15_loss-driven-plan/build_plan.py'),
        known_prior_seeds=sorted(prior), known_prior_count=len(prior), cpu_reservations=ranges,
        new_cpu_seed_count=len(reserved), overlap=[],
        training_rng_seed=26101900, smoke_rng_seed=26101901,
        gpu_smoke_episode_seed_range=dict(first=2610190000,last=2610190007),
        gpu_training_episode_seed_range=dict(first=2610200000,last=2610202047),
        gpu_seed_range_shared_intentionally_between_arms=True,
        unknown_unfixed_random_history_not_guaranteed=True))

    rows = []
    def block(track,stage,role,seed,opponent,color,variants,order):
        key = f'{track}_{stage}_{seed}_{opponent}_{color}'
        for position, variant in enumerate(order,1):
            rows.append(dict(card_id=f'{key}_{variant}',track=track,stage=stage,role=role,seed=seed,
                             opponent=opponent,color=color,variant=variant,block_id=key,position=position,
                             block_size=len(variants),statistical_unit='seed' if role!='diagnostic' else 'none'))
    for card in binding['cards']:
        variant = 'C0' if card['variant']=='L50' else 'NR1'
        variants = ('C0','NR1')
        block_id = f"NR1_inherited_{card['pair_id']}"
        rows.append(dict(card_id=f'{block_id}_{variant}',track='NR1',stage='inherited_behavior',role='diagnostic',
            seed=card['seed'],opponent=card['opponent'],color=card['color'],variant=variant,block_id=block_id,
            position=variants.index(variant)+1,block_size=2,statistical_unit='none'))
    for color in ('Red','Blue'):
        block('NR1','mirror_diagnostic','diagnostic',26101700,'FrozenL50',color,('C0','NR1'),('C0','NR1'))
        bridge_variants=('original_C0_opponent','frozen_adapter_opponent')
        block('T1','adapter_baseline','diagnostic',26101800,'FrozenL50',color,bridge_variants,bridge_variants)
    for opponent,color in itertools.product(('H4','FrozenL50','BenchMark'),('Red','Blue')):
        block('T1','trained_weight_diagnostic','diagnostic',26101801,opponent,color,('C0','A','B'),('C0','A','B'))
    # 20/50 seedでも先行回数の差を1以下にする6順序。辞書順だとC0が8/20になる。
    permutations = [('C0','A','B'),('A','B','C0'),('B','C0','A'),
                    ('C0','B','A'),('B','A','C0'),('A','C0','B')]
    for track, variants in (('NR1',('C0','NR1')),('T1',('C0','A','B'))):
        for stage in ('exploration','confirmation'):
            seeds = ranges[track][stage]
            for i,seed in enumerate(seeds):
                for j,opponent in enumerate(('H4','FrozenL50')):
                    for k,color in enumerate(('Red','Blue')):
                        order = (variants if (i+j+k)%2==0 else tuple(reversed(variants))) if track=='NR1' else permutations[(i+2*j+k)%6]
                        block(track,stage,'primary',seed,opponent,color,variants,order)
                if i < (5 if stage=='exploration' else 10):
                    for k,color in enumerate(('Red','Blue')):
                        order = (variants if (i+k)%2==0 else tuple(reversed(variants))) if track=='NR1' else permutations[(i+k)%6]
                        block(track,stage,'benchmark_guard',seed,'BenchMark',color,variants,order)
        for opponent,color in itertools.product(('H4','FrozenL50','BenchMark'),('Red','Blue')):
            block(track,'final_zip','diagnostic',ranges[track]['final_zip'][0],opponent,color,('selected_zip',),('selected_zip',))
        block(track,'final_zip','diagnostic',ranges[track]['final_zip'][0],'same_selected_zip','Both',('selected_zip',),('selected_zip',))
    with (HERE/'cards.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n');w.writeheader();w.writerows(rows)

    save('comparison_spec.json',dict(status='preregistered_design_not_implemented_or_started',planning_base_commit=BASE,
        primary_opponents=dict(H4=0.5,FrozenL50=0.5),primary_colors=dict(Red=0.5,Blue=0.5),
        variants=dict(NR1=['C0','NR1'],T1=['C0','A','B']),
        fixed_model_definitions=dict(C0='exact submitted L50 ZIP',NR1='same C0 + frozen NR1 hook; no training',
            A='L50 warm start; legacy Initial/dynamic-self opponent generation',
            B='L50 warm start; fixed H4/FrozenL50 opponents; no NR1'),
        adapter_baseline_definition='focal C0 unchanged; compare original C0 opponent vs frozen training adapter opponent on same CPU/seed; strict trajectory/NN/hidden/public-RNG equality',
        nr1_support_and_eight_behavior_unchanged=True,
        seed_reservations=ranges,
        contrasts=dict(NR1=['NR1-C0'],T1=['A-C0','B-C0','B-A']),
        primary_difference='D_s = mean over 2 opponents x 2 colors of (candidate score - reference score)',
        standard_error='sqrt(sum((D_s-mean(D))**2)/(n*(n-1)))',
        sample_size=dict(exploration=20,confirmation=50),
        improvement_gate='mean > 0 and SE > 0 and mean >= 2*SE',
        opponent_gate='paired mean difference >= 0 for both primary opponents',
        harm_gate='reject if mean < 0 and (SE == 0 or mean <= -2*SE)',
        harm_cells='each primary opponent/color and pooled-color BenchMark guard',
        benchmark_seed_counts=dict(exploration=5,confirmation=10),
        benchmark_excluded_from_primary=True,benchmark_noninferiority_proven=False,
        training_exploration_selection='eligible A/B vs C0; choose larger primary mean; exact tie -> A; none -> stop',
        selected_training_candidate_pinned_before_confirmation=True,
        confirmation='same gates for previously selected candidate vs C0; no replacement by other arm',
        training_distribution_claim='only if selected B passes confirmation AND B-A passes the predeclared primary/opponent/harm gates in independent confirmation seeds',
        pooling_exploration_confirmation=False,checkpoint_or_seed_cherry_picking=False,
        missing_error_nonfinite_timeout='incomplete/not_evaluable; preserve raw and stop new launches; no success imputation',
        count_by_track_stage={track:dict(Counter(r['stage'] for r in rows if r['track']==track)) for track in ('NR1','T1')},
        max_cpu_matches=len(rows),only_conditionally_run_later_stages=True,
        side_order='NR1 alternate first variant; T1 cycle all 6 permutations separately per condition',
        same_hardware_block='fresh process per variant; every 2/3-member block on same Notebook CPU with matched initial state/RNG',
        no_within_match_or_4_aircraft_independence=True,public_or_old_samples_added=0,
        final_zip_requirements=dict(root_four_functions=True,max_bytes=64_000_000,required_matches_per_track=7),
        automatic_adoption_or_submission=False,new_jobs_started=0))

    original_text=(ROOT/OLD_GPU).read_text()
    old_train=original_text.split('train_args:\n',1)[1].split('match_maker_args:\n',1)[0]
    common_args=dict(node_designation=None,num_gpus=1,match_monitor_class='TwoTeamCombatMatchMonitor',
        turn_based_training=False,observation=False,auto_tune_lr=False,default_lr=0.0001,gamma=0.997,
        forward_steps=64,burn_in_steps=16,compress_steps=16,entropy_regularization=0.004,
        entropy_regularization_decay=0.1,separate_policy_gradients=False,
        exploration_config=dict(use_exploration=True,only_one_explorer_per_policy=False,eps_start=0.4,eps_end=0.4,
                                eps_decay=-1,alpha=7.0,cycle=16),checkpoint_interval=1,update_episodes=4,batch_size=4,
        minimum_episodes=4,epochs=-1,time_limit=10800,num_batchers=1,auto_adjust_eval_rate=False,eval_rate=0.0,
        worker=dict(num_parallel=2),policy_target='UPGO',value_target='TD',seed=26101900,
        policy_to_train='Learner',policy_to_imitate=[],imitation_beta=0.6,imitation_kl_threshold=1.0,
        imitation_loss_scale=1.0,imitation_loss_threshold=1.0,deterministic=dict(g=0.1,e=0.1),
        record_hidden_in=False,prioritized_replay=True,
        replay_buffer_config=dict(node_designation=None,independent_replay_for_each_player=True,
            discard_untrainable_players=True,ignore_noaction_timesteps=True,maximum_episodes=64,
            calc_initial_priority=False,priority_target='SAME',capacity=20000,alpha=0.6,beta=0.4,
            beta_decay=6000000,store_interval=1,eta=0.9,eps=1e-8),worker_options=dict(num_cpus=0.5))
    common_args['lambda']=0.7
    with zipfile.ZipFile(ROOT/archive_specs['C0']['path']) as z:
        agent_config=read_json_bytes(z.read('agent_config.json'))
        model_config=read_json_bytes(z.read('model_config.json'))
    save('training_spec.json',dict(status='conditions_frozen_runtime_and_launcher_not_implemented',
        hypothesis='opponent-generation regime affects performance and escort loss; not an isolated H4-only causal effect',
        initial_weight_sha256=archive_specs['C0']['members']['model.pth'],
        warm_start_weights_only=True,reset_optimizer_replay_counters=True,full_training_resume=False,
        train_args=common_args,baseline_train_args_yaml=old_train,baseline_training_config=OLD_GPU,
        optimizer=dict(name='Adam',lr=0.0001,weight_decay=1e-5,other_parameters='torch 2.7.0 defaults; source train.py pinned'),
        learner_policy_population=dict(active_limit=50,first_population=1000,interval=1000,on_start=False),
        model_config=model_config,agent_config=agent_config,agent_and_model_code_source='exact C0 ZIP members',
        mission_parameters_source=f'{SAMPLE}/R8_contest_open_sample_S_phase2.yaml::match_maker_args.match_config after v1.1.0 migration',
        initial_state_dict_check='all keys/dtypes/shapes/values of Learner-0 and initial latest-self must equal C0; partial strict=False load alone is insufficient',
        normalized_config_diff_allowlist=['save/output paths','arm label','opponent-generation mode'],
        identical_policy_registry_in_both_arms=True,
        arms=dict(A=dict(opponent_regime='legacy base setAgent',latest_self_probability=0.4,Initial_probability=0.4,
                         past_self_probability=0.2,empty_past_fallback='latest self',warm_up_episodes=0),
                  B=dict(opponent_regime='fixed balanced 4-card cycle',cycle=['H4/Blue','H4/Red','FrozenL50/Blue','FrozenL50/Red'],
                         H4_fraction=0.5,FrozenL50_fraction=0.5,updating_opponents=False)),
        arm_order=['A','B'],same_single_gpu_uuid=True,expected_gpu='Tesla T4; mismatch -> stop before training',
        gpu_image_reference='gcr.io/kaggle-private-byod/python@sha256:37c64f7dd9c54116ecd1bcc88817c5469b88387388fade02bfa8bf3fc647d461',
        gpu_image_and_v110_runtime_live_verification_required=True,
        gpu_internet='setup may use pinned dependencies; CPU evaluation offline',
        generation_index='central monotonic issued index, not worker return order',
        match_maker_seed=26101900,warm_up_episodes=0,youth=False,expert_ratio=0.0,
        scenario_randomness='reset/restore NumPy global and MatchMaker RNG to per-episode seed; choose base opponent also in B before overriding',
        learner_color='even generation index Blue; odd Red, for both arms',
        trainable_players_per_match=4,frozen_or_past_or_Initial_players_in_replay=0,
        frozen_l50_policy='separate CPU eval-mode adapter with exact submitted Policy sampling/reset/mask; no exploration override or optimizer',
        frozen_l50_no_double_sampling_or_hidden_update=True,
        copied_past_policy_version_logged=True,
        initialization_policy='Learner-0 and initial latest-self snapshot equal C0; do not overwrite with random constructor model',
        smoke=dict(max_minutes_total=30,rollouts_per_arm=4,total_rollouts=8,min_updates_per_arm=32,
                   force_cases=dict(A=['Initial/Blue','Initial/Red','Self/Blue','Self/Red'],
                                    B=['H4/Blue','H4/Red','FrozenL50/Blue','FrozenL50/Red']),
                   changes_discarded_before_main=True,numerical_guard_selftest_required=True),
        main=dict(wall_seconds_per_arm=10800,hard_child_seconds=11100,max_completed_or_issued_episodes_per_arm=2048,
                  minimum_completed_matches=16,minimum_saved_optimizer_updates=1000,
                  minimum_matches_per_present_opponent_and_color=1,
                  minimum_saved_epochs=3,all_finite=True,changed_from_initial=True),
        arm_clock_start='release of shared parent barrier after all initial models/workers/diagnostics ready, before episode 0; Trainer and parent deadlines use this t0',
        checkpoint_selection='highest optimizer update with completed atomic checkpoint timestamp <= t0+10800 seconds; never best score',
        shutdown='stop new optimizer steps/rollouts at deadline; drain <=300s; later checkpoints ineligible; timeout invalidates arm',
        min_training_time_seconds=10800,all_updates_and_wall_start_recorded=True,
        numerical_policy='retain prior numeric diagnostics; invalid masked -inf allowed only by expected action mask; NaN/+inf on valid logits, hidden, loss, grad, weight, optimizer -> fail and save bundle',
        reward_unchanged_between_arms=True,NR1_LI1_EP_hooks_in_training=False,
        changed_factors_only=['opponent-generation regime'],
        source_current_yaml_is_not_training_baseline='current phase2 YAML batch16/replay3000 differs from actual L50 batch4/replay64/20000',
        require_same_hardware_and_numeric_instrumentation=True,
        independence_limit='asynchronous generation/update order is not deterministic; one training per arm cannot establish across-run learning reproducibility',
        cpu_candidate_binding='atomic checkpoint selection -> SHA/epoch/updates/time pinned before any CPU diagnostic score; cannot switch after smoke loss'))

    learning=read(ROOT/f'{SAMPLE}/configs/R8_contest_learning_config_S_phase2_dense.json')
    models=read(ROOT/f'{SAMPLE}/configs/R8_contest_agent_ruler_reward_models.json')['Factory']['Reward']
    active=[x['model'] for x in learning['Manager']['Rewards']]
    save('reward_spec.json',dict(id='R0_preserve_actual_dense',active_order=learning['Manager']['Rewards'],
        models={n:models[n] for n in active},inactive_winlose_callback='MyWinLoseReward is defined but not in Manager.Rewards',
        unchanged_from_actual_l50_source_manifest='experiments/2026-09-17_gpu-smoke/payload_manifest.json -> L50 run summary base_source_sha256; both reward model JSON and active callbacks JSON bytes unchanged',
        outcome_channel='handyrl/envs/ASRC/ASRCAISim1.py::outcome -> winner +1 / loser -1 / draw 0',
        reward_channel='Manager Rewards -> per-step reward -> discounted return',
        score_channel='HandyRL score() uses manager.scores; CPU primary uses official fight.py episode scores, not this logging metric',
        victory_not_absent=True,known_tension='per-aircraft pAlive can be positive on a team escort-loss ending; value/outcome channel still carries loss -1',
        contribution_logging='callback/term totals before return discount; sum must reproduce original reward; no extra RNG/launch API',
        structural_changes_allowed=False,parameters_changed=False))
    save('execution_limits.json',dict(status='design_only_no_remote_launch',
        cpu=dict(python='3.10',vcpus=4,memory_gib=16,policy_rss_limit_gib=7.5,action_seconds=3.0,
                 dependencies=dict(tensorflow='2.13.0',torch='2.7.0',scikit_learn='1.6.1',lightgbm='4.5.0',
                                   pandas='2.1.4',timeout_decorator='0.5.0',opencv_python_headless='4.11.0.86'),
                 initial_model_load_included=True,warmup=False,internet=False,private=True,
                 first_block_parallel=1,max_parallel_after_recovery=4,reported_available_cpu_slots=5,
                 fifth_slot_reserved_for_recovery_or_diagnostic=True,notebook_hours=4,
                 max_variants_per_notebook=6,max_match_wall_seconds=1800,
                 exploration_wall_hours=24,confirmation_wall_hours=48,unstarted_cards_pending_not_failed=True,
                 campaign_deadline='immutable from first launch of each stage; pending may carry across Notebooks only before this deadline; after deadline incomplete/not_evaluable, no extension',
                 do_not_split_2_or_3_member_blocks=True),
        gpu=dict(max_parallel=1,notebook_total_hours=8,main_training_hours_total=6,smoke_minutes_total=30,
                 setup_minutes=60,shutdown_drain_minutes_total=10,verification_save_minutes=20,
                 frameworks=dict(torch='2.7.0',ray='2.46.0'),
                 do_not_reuse_pre_v110_wheels=True),
        storage=dict(cpu_outputs_gib_per_track=2,gpu_outputs_gib=1,local_new_total_gib=5,
                     local_free_reserve_gib=10,stream_compressed=True,no_runtime_copy_per_notebook=True,
                     preserve_all_raw_metrics_hashes_errors_and_failure_bundles=True,
                     checkpoint_policy='always initial/final/last3 and numeric-failure referenced snapshots; intermediates may be pruned before output per preregistered rule'),
        scheduling='priority T1 implementation/training; NR1 8+mirror behavior first, optional NR1 exploration; NR1 confirmation cannot block T1',
        prelaunch='verify actual quotas, image/Input version + SHA, Python/wheels/native bytes, CPU/GPU topology and source/policy hashes',
        no_retry_on_new_cpu_or_seed=True,no_continuation_after_failed_started_card=True,
        incomplete_shutdown='preserve output and metadata, stop new launches, collect other running jobs',
        native_matches_started=0,training_started=False,api_calls=0,submission_or_selection_change=False))
    print(json.dumps(dict(status='design_generated',cpu_cards=len(rows),counts={t:dict(Counter(r['stage'] for r in rows if r['track']==t)) for t in ('NR1','T1')},
                          historical_seeds=len(prior),new_cpu_seeds=len(reserved)),ensure_ascii=False))


def read_json_bytes(raw):
    return json.loads(raw)


if __name__=='__main__':
    main()
