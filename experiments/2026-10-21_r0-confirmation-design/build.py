"""固定R0追試の事前登録と資源試算。標準ライブラリのみ、POST/対戦なし。"""
import csv
import hashlib
import heapq
import json
import math
from pathlib import Path
import subprocess
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PERF = ROOT / 'experiments/2026-10-21_reward-r1-performance'
REVIEW = ROOT / 'experiments/2026-10-21_reward-r1-performance-review'
OLD = ROOT / 'experiments/2026-10-19_seminar-gap-review'
PREP = ROOT / 'experiments/2026-10-20_reward-r1-cpu-prepare'
SEEDS = list(range(26110140, 26110190))
OPPONENTS = ('H4', 'C0', 'A25', 'B26', 'BenchMark')


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(name, value):
    (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def cards():
    result = []
    for phase, opponents in [('primary', OPPONENTS[:2]), ('extra', OPPONENTS[2:])]:
        for i, seed in enumerate(SEEDS):
            for oi, opponent in enumerate(opponents):
                if opponent == 'BenchMark' and i >= 10:
                    continue
                for ci, color in enumerate(('Red', 'Blue')):
                    pair_id = f'{phase}_{seed}_{opponent}_{color}'
                    order = ('C0', 'R0') if (i + oi + ci) % 2 == 0 else ('R0', 'C0')
                    for position, arm in enumerate(order, 1):
                        result.append(dict(phase=phase, seed=seed, opponent=opponent, color=color,
                            variant=arm, position=position, pair_id=pair_id, card_id=f'{pair_id}_{arm}'))
    return result


def jobs(rows):
    result = []
    for phase in ('primary', 'extra'):
        selected = [r for r in rows if r['phase'] == phase]
        pairs = [selected[i:i+2] for i in range(0, len(selected), 2)]
        batches = [pairs[:1]] + [pairs[i:i+6] for i in range(1, len(pairs), 6)]
        for index, batch in enumerate(batches, 1):
            result.append(dict(job_id=f'{phase}_{index:03d}', phase=phase,
                first_pair_full_recovery_gate=index == 1, pairs=batch))
    return result


def scan_seeds():
    old = read(OLD / 'seed_ledger.json')
    assert not old['overlap'] and old['new_cpu_reservations']['confirmation'] == SEEDS
    for name, pin in old['prior_source_sha256'].items():
        assert sha(ROOT / name) == pin, name
    sources = subprocess.check_output(['rg', '--files', 'experiments', '-g', 'metrics.json', '-g', 'card.json'], cwd=ROOT, text=True).splitlines()
    found = set()
    digest = hashlib.sha256()

    def visit(x):
        if isinstance(x, dict):
            for key, value in x.items():
                if key == 'seed' and isinstance(value, int):
                    found.add(value)
                visit(value)
        elif isinstance(x, list):
            for value in x:
                visit(value)

    for name in sorted(sources):
        path = ROOT / name
        visit(read(path))
        digest.update(f'{name}\t{sha(path)}\n'.encode())
    assert not set(SEEDS) & found
    # 追加学習はCPU追試のseed範囲から離れている。旧270の既知範囲も検査。
    train = read(ROOT / 'experiments/2026-10-19_reward-r1/implementation_spec.json')
    ranges = [[26101900, 26103947], [26111000, 26111003], [26120000, 26122047]]
    assert all(not any(lo <= s <= hi for s in SEEDS) for lo, hi in ranges)
    # spec内の実際の値とも照合（固定の数値を書いただけの検査にしない）。
    encoded = json.dumps(train)
    assert all(str(n) in encoded for n in (26111000, 26111003, 26120000, 26122047, 26115001, 26124001))
    state = read(PERF / 'state.json')
    assert state['status'] == 'not_passed' and state['verified_matches'] == 240
    assert all(not item['attempts'] for name, item in state['jobs'].items() if name.startswith('confirmation'))
    return dict(status='no_known_collision', seeds=SEEDS, prior_reservation='unused_original_confirmation',
        old_seed_ledger_sha256=sha(OLD / 'seed_ledger.json'), historical_source_count=len(old['prior_source_sha256']),
        executed_metric_card_files=len(sources), executed_metric_card_digest=digest.hexdigest(),
        known_observed_seed_count=len(found), known_observed_seed_overlap=sorted(set(SEEDS) & found),
        training_ranges=ranges, training_spec_sha256=sha(ROOT / 'experiments/2026-10-19_reward-r1/implementation_spec.json'),
        old_terminal_state_sha256=sha(PERF / 'state.json'),
        old_final_zip_seed_reserved=26110190, unknown_random_history_not_guaranteed=True,
        independence_scope='new match seeds; not independent training runs or guaranteed C++ RNG state')


def binding():
    old = read(PREP / 'binding.json')
    package = read(ROOT / 'experiments/2026-10-20_reward-r1-budget-and-zips/packages.json')['R0']
    paths = dict(C0='submissions/learner50_20261014_candidate.zip', R0=package['path'],
        H4='submissions/h4_20261013_candidate.zip', A25='submissions/learnera25_20261017_experimental.zip',
        B26='submissions/learnerb26_20261017_experimental.zip')
    result = {}
    for arm, name in paths.items():
        path = ROOT / name
        with zipfile.ZipFile(path) as z:
            assert z.testzip() is None
            assert len(z.namelist()) == len(set(z.namelist()))
            members = {n: hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
        expected = old['c0_members'] if arm == 'C0' else old['packages'][arm]['members'] if arm != 'H4' else read(PREP / 'campaign.json')['archives']['H4']['members']
        assert members == expected, arm
        result[arm] = dict(path=name, zip_sha256=sha(path), zip_bytes=path.stat().st_size, members=members)
    assert result['R0']['zip_sha256'] == package['zip_sha256']
    assert result['C0']['zip_sha256'] == package['source_c0_zip_sha256']
    result['R0']['epoch'] = package['epoch']
    result['R0']['optimizer_updates'] = package['optimizer_updates']
    result['R0']['certificate_sha256'] = package['certificate_sha256']
    assert [n for n in result['C0']['members'] if result['C0']['members'][n] != result['R0']['members'][n]] == ['checkpoint.json', 'model.pth']
    original = read(PERF / 'campaign.json')
    environment = {k: original[k] for k in ('docker_image', 'dataset_input', 'dataset_input_version', 'kernel_inputs', 'distribution_version', 'bundle_manifest_sha256')}
    environment['BenchMark'] = 'same frozen distribution and runtime hashes as prior campaign; not a new ZIP'
    return dict(packages=result, environment=environment, source_binding_sha256=sha(PREP / 'binding.json'),
        source_campaign_sha256=sha(PERF / 'campaign.json'), previous_result_sha256=sha(REVIEW / 'completion.json'))


def budget(schedule):
    observed = []
    sources = {}
    fixed_bytes = []
    for attempt in sorted((PERF / 'runs').iterdir()):
        archive = attempt / 'job01/recovered'
        inv = read(archive / 'inventory.json')
        sources[str((archive / 'inventory.json').relative_to(ROOT))] = sha(archive / 'inventory.json')
        match_bytes = 0
        for path in sorted((archive / 'files').glob('*/run/matches/*/metrics.json')):
            metric = read(path)
            assert metric['completed'] and metric['failure'] is None
            prefix = str(path.parent.relative_to(archive)) + '/'
            size = sum(v['bytes'] for name, v in inv.items() if name.startswith(prefix))
            match_bytes += size
            wall = path.parent / 'wall.json'
            assert sha(path) == inv[str(path.relative_to(archive))]['sha256']
            assert sha(wall) == inv[str(wall.relative_to(archive))]['sha256']
            observed.append(dict(card=metric['card'], seconds=read(wall)['seconds'], bytes=size))
        fixed_bytes.append(sum(v['bytes'] for v in inv.values()) + (archive / 'inventory.json').stat().st_size - match_bytes)
    diagnostic_path = ROOT / 'experiments/2026-10-20_reward-r1-cpu12-review/resource_review.json'
    diagnostic = read(diagnostic_path)
    observed += diagnostic['matches']
    known = {}
    for row in observed:
        c = row['card']
        if c['variant'] not in ('C0', 'R0'):
            continue
        key = (c['variant'], c['opponent'], c['color'])
        value = known.setdefault(key, dict(seconds=0, bytes=0, seed_set=set()))
        value['seed_set'].add(c['seed'])
        for field in ('seconds', 'bytes'):
            value[field] = max(value[field], row[field])
    assert len(known) == 20
    overhead_bytes = max(max(fixed_bytes), diagnostic['max_job_fixed_and_api_bytes'])
    # 先行21jobの実測POST→回収からも固定費を検算する。
    from datetime import datetime
    overhead_seconds = diagnostic['max_job_overhead_seconds']
    for attempt in sorted((PERF / 'runs').iterdir()):
        started = datetime.fromisoformat((attempt / 'job01/post_once.lock').read_text().strip())
        finished = datetime.fromisoformat(read(attempt / 'watch_state.json')['finished_utc'])
        walls = sum(read(p)['seconds'] for p in (attempt / 'job01/recovered/files').glob('*/run/matches/*/wall.json'))
        overhead_seconds = max(overhead_seconds, math.ceil((finished - started).total_seconds() - walls))
    previous = read(REVIEW / 'completion.json')
    baseline = previous['actual_retained_raw_plus_existing_zips_bytes']
    reserves = 256 * 1024**2  # 将来ZIP検査128MiB＋失敗/再試行128MiB。原本削除なし。

    def makespan(durations):
        slots = [0.] * 5
        heapq.heapify(slots)
        for seconds in durations[1:]:
            heapq.heappush(slots, heapq.heappop(slots) + seconds)
        return durations[0] + max(slots)

    scenarios = []
    for factor in (1., 1.25, 1.5):
        phases = []
        for phase in ('primary', 'extra'):
            durations = []
            sizes = []
            for job in (j for j in schedule if j['phase'] == phase):
                values = [known[(c['variant'], c['opponent'], c['color'])] for pair in job['pairs'] for c in pair]
                durations.append(overhead_seconds + factor * sum(v['seconds'] for v in values))
                sizes.append(overhead_bytes + sum(math.ceil(v['bytes'] * factor) for v in values))
            phases.append(dict(phase=phase, jobs=len(durations), hours=makespan(durations)/3600, raw_bytes=sum(sizes)))
        hours = sum(p['hours'] for p in phases)
        size = baseline + reserves + sum(p['raw_bytes'] for p in phases)
        scenarios.append(dict(multiplier=factor, phases=phases, hours=hours, retained_bytes=size,
            retained_gib=size/1024**3, fits_time=hours <= 48, fits_output=size <= 5*1024**3))
    return dict(status='forecast_only_not_execution_release', measured_conditions=[dict(variant=k[0], opponent=k[1], color=k[2],
            max_seconds=v['seconds'], max_bytes=v['bytes'], measured_seeds=len(v['seed_set'])) for k,v in sorted(known.items())],
        inventory_sources_sha256=sources, diagnostic_resource_review_sha256=sha(diagnostic_path),
        baseline_retained_raw_and_zips_bytes=baseline, future_zip_and_retry_reserve_bytes=reserves,
        per_job_fixed_bytes=overhead_bytes, per_job_fixed_seconds=overhead_seconds, scenarios=scenarios,
        assumptions=['condition-wise maximum time and bytes; maxima can come from different games',
            'A25/B26/BenchMark only one measured seed; sensitivity multipliers are not confidence bounds',
            'five CPU slots assumed; queue, rate limits, retries and future variance can exceed forecast',
            'all prior failed and successful reward-study raw plus existing R0/R1 ZIPs retained',
            'same Input295 C0 reference, all output streams, and no duplicate ZIP per job',
            'new two-arm runner not implemented; payload overhead and leases must be rechecked before POST'],
        max_notebook_reservation_seconds=12*1800+2700+300+600,
        hard_timeout_makespan_hours=sum(makespan([overhead_seconds+1800*sum(map(len,j['pairs'])) for j in schedule if j['phase']==phase]) for phase in ('primary','extra'))/3600)


def main():
    rows = cards()
    schedule = jobs(rows)
    with (HERE / 'cards.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    save('jobs.json', schedule)
    save('seed_ledger.json', scan_seeds())
    save('binding.json', binding())
    save('budget_report.json', budget(schedule))
    save('comparison_spec.json', dict(status='preregistered_design_only', hypothesis='fixed R0 epoch30 improves over fixed C0 on new match seeds',
        selected_after_exploration=True, prior_exploration_samples_in_confirmation=0, variants=['C0','R0'],
        primary_opponents=['H4','C0'], heldout_opponents=['A25','B26'], auxiliary_opponents=['BenchMark'],
        match_seeds=SEEDS, benchmark_match_seeds=SEEDS[:10], cards=840, primary_cards=400, extra_cards=440,
        jobs=len(schedule), max_matches_per_job=12, same_cpu_fresh_process_pairs=True,
        arm_order='alternating seed index + opponent index within phase + color index; exactly balanced per condition',
        statistic=dict(unit='seed', difference='R0 score - C0 score', se='sample stdev of within-seed averaged differences / sqrt(n)',
            positive_two_se='mean > 0 and mean >= 2*SE; zero SE treated as inconclusive',
            primary='both opponents and both colors equally weighted; n=50',
            heldout='A25/B26 and both colors equally weighted; n=50', benchmark='both colors equally weighted; n=10',
            pooling_with_exploration=False, formal_multiple_comparison_pvalue_claim=False),
        gates=dict(primary='positive_two_se; each opponent mean >= 0; no opponent/color negative_two_se',
            extra='heldout positive_two_se; each heldout opponent mean >= 0; BenchMark mean >= 0; no opponent/color negative_two_se',
            completeness='all expected rows exactly once, finite, verified, error-free, native evidence and limits checked',
            decisions='primary-only never adopts; all pass yields performance-confirmed candidate, final ZIP offline check still required',
            failure='stop unstarted stages; no data-dependent sample extension or threshold/candidate change'),
        phases=['primary: first pair audit then remaining 398; fixed-N performance gate at 400',
            'extra after primary passes: first pair audit then remaining 438; gate only at 440'],
        limits=dict(cpu=4, gpu=False, internet=False, warmup=False, action_seconds=3., memory_gib=7.5,
            outer_match_seconds=1800, parallel=5, notebook_hours=8, total_hours=48, output_bytes=5*1024**3, free_space_bytes=10*1024**3),
        monitoring=dict(poll_seconds=30, reupload_after_unresponsive_seconds=300, api_running_is_progress=False,
            unchanged_logs_to_model=False, preserve_and_recover_all_attempts=True, retry_selection='earliest POST that fully passes audit; never score based'),
        execution_blockers=['implement and test separate two-arm runner/recovery/gates without editing failed R1 campaign',
            'live account/Input/version/quota/UTC48h/resource-lease checks; reserve all unstarted cards and all raw',
            'first same-CPU pair native completion, all-file API recovery and independent audit before subsequent jobs',
            'R0 actual final ZIP offline inspection remains separate; no automatic competition submission'],
        no_independent_training_seed_claim=True, no_leaderboard_rating_claim=True,
        native_runs_started=0, api_posts=0, local_model_loads=0, competition_submission=False))
    names = ['cards.csv','jobs.json','seed_ledger.json','binding.json','budget_report.json','comparison_spec.json','build.py','evaluate.py','verify_local.py','design.md']
    save('manifest.json', dict(status='design_inputs_sealed', files_sha256={n:sha(HERE/n) for n in names}))
    print(json.dumps(dict(cards=len(rows),jobs=len(schedule),scenarios=read(HERE/'budget_report.json')['scenarios']), ensure_ascii=False))


if __name__ == '__main__':
    main()
