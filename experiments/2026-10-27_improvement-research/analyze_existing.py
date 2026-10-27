"""既存原票/凍結ソースの読取りだけで改善考察の根拠を再集計。ML/nativeなし。"""
import ast
import hashlib
import json
import statistics
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PINS = {}


def raw(relative):
    path = ROOT/relative
    data = path.read_bytes()
    PINS[str(path.relative_to(ROOT))] = dict(bytes=len(data), sha256=hashlib.sha256(data).hexdigest())
    return data


def read(relative):
    return json.loads(raw(relative))


def main():
    experiments = {}
    for folder in ['2026-10-26_d1-fair-comparison', '2026-10-24_rcap-performance-exploration']:
        rows = read('experiments/'+folder+'/verified_rows_all.json')
        selected = [r for r in rows if r['stage'] == 'main']
        assert len(selected) == len({r['card_id'] for r in selected}) == 80
        assert all(r['verified'] and r['error'] is None for r in selected)
        groups = {}
        for variant in sorted({r['variant'] for r in selected}):
            scores = [r['score'] for r in selected if r['variant'] == variant]
            assert len(scores) == 40
            wins = [s for s in scores if s > .5]
            losses = [s for s in scores if s < .5]
            groups[variant] = dict(matches=40, mean_score=statistics.mean(scores),
                wins=len(wins), draws=sum(s == .5 for s in scores), losses=len(losses),
                winning_score_range=[min(wins), max(wins)], losing_score_range=[min(losses), max(losses)],
                official_terminal_utility_range=[2*min(scores)-1, 2*max(scores)-1])
        gate = read('experiments/'+folder+'/main_gate.json')
        assert gate['status'] == 'not_passed'
        experiments[folder] = dict(groups=groups, gate=gate, performance_samples_added=0)

    training = 'experiments/2026-10-20_reward-r1-main-retry2/job01/recovered/files/reward_r1_main_retry2_20261020T035154Z'
    env = raw(training+'/repo/handyrl/envs/ASRC/ASRCAISim1.py').decode()
    train = raw(training+'/repo/handyrl/train.py').decode()
    batcher = raw(training+'/repo/handyrl/batcher.py').decode()
    assert 'def outcome(self):' in env and 'scores = self.env.manager.scores' in env
    assert "batch['outcome'], None, args['lambda'], 1," in train
    assert "(outputs['value'] - targets['value']) ** 2" in train
    assert "hidden_in=batch.pop('hidden_in',None)" in batcher and 'hidden = hidden_in' in batcher
    episodes = {}
    for arm, count in [('R0', 127), ('R1', 95)]:
        paths = sorted((ROOT/training/'main'/arm/'episodes').glob('*/episode.json'))
        assert len(paths) == count
        data = [read(p.relative_to(ROOT)) for p in paths]
        outcomes = sorted({v for d in data for v in d['outcome'].values()})
        scores = sorted({v for d in data for v in d['score'].values()})
        assert outcomes == [-1, 0, 1] and scores == [0., 1.]
        matches = sum(all(2*d['score'][k]-1 == v for k, v in d['outcome'].items()) for d in data)
        episodes[arm] = dict(completed_episodes=count, recorded_outcome_values=outcomes,
            recorded_manager_score_values=scores, episodes_where_2manager_score_minus1_matches_outcome=matches,
            official_hit_rate_time_score_not_reconstructable_from_these_fields_alone=True)

    prefix = 'experiments/2026-10-26_d1-fair-comparison/'
    spec, ledger, gate = [read(prefix+n) for n in ['campaign.json', 'lease_adjustments.json', 'pilot_resource_gate.json']]
    final = read(prefix+'final_review.json')
    base = final['all_retained_with_new_zip_copies_bytes']
    normal = sum(ledger['jobs'][j['id']]['all_raw_lease_bytes'] for j in spec['jobs'])
    future = gate['future_confirmation_reserved_bytes']+128*1024**2
    retry = spec['budget']['retry_reserved_bytes']
    total = base+normal+future+retry
    assert total == 5468032629 and total > spec['budget']['cap_bytes']
    budget = dict(status='no_go_proxy_only_not_new_campaign', baseline_retained_bytes_lower_bound=base,
        exploration_162_proxy_bytes=normal, independent_confirmation_and_final_zip_proxy_bytes=future,
        retry_reserved_bytes=retry, total_proxy_bytes=total, total_proxy_gib=total/2**30,
        cap_bytes=spec['budget']['cap_bytes'], excess_bytes=total-spec['budget']['cap_bytes'],
        additional_new_diagnostics_candidate_zips_training_and_recent_public_archives_included=False,
        meaning='Existing 520-card D1 template with current retained baseline, preserving old bounds; not a reserved NR1/O1 plan')
    public = read('experiments/2026-10-27_public-r0-rcap-batch2/summary.json')
    files = [
        'src/fight.py', prefix+'implementation/build/runtime/check_result.py',
        'experiments/2026-10-26_d1-inference-first/rcap_retrospective.json',
        'experiments/2026-10-22_r0-detail-rest/next_hypotheses.md',
        'experiments/2026-10-19_seminar-gap-review/design.md',
        'experiments/2026-10-16_nr1-behavior/result.md',
    ]
    for name in files:
        raw(name)
    output = dict(status='existing_evidence_analysis_complete', analyzed_utc=datetime.now(timezone.utc).isoformat(),
        independent_experiments_kept_separate=experiments, archived_training_episodes=episodes,
        source_findings=dict(binary_outcome=True, value_target_gamma=1, value_loss='MSE',
                             stored_hidden_and_burn_in_already_implemented=True),
        latest_public_ratings={k:v['public_rating'] for k,v in public['agents'].items()},
        budget_proxy=budget, local_ml_ray_or_native_runs=0, new_matches_or_training=0,
        candidate_or_zip_changed=False, new_seeds_reserved=False)
    for name, value in [('evidence.json', output), ('source_manifest.json', PINS)]:
        (HERE/name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n')
    ast.parse(Path(__file__).read_text(), feature_version=(3, 10))
    print(dict(status=output['status'], archived_training_episodes=sum(v['completed_episodes'] for v in episodes.values()),
               source_files=len(PINS), proxy_gib=budget['total_proxy_gib']))


if __name__ == '__main__':
    main()
