"""セミナー原本とGPU270の保存JSON/CSVだけを検査。ML/nativeのロードなし。"""
import csv
import hashlib
import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
RECOVERED = ROOT / 'experiments/2026-10-17_gpu-pool-main/job01/recovered'
RUN = RECOVERED / 'files/gpu_pool_main_20261017T054846Z_7cf82a'
ARCHIVE_SHA = '3c4a93128e615f3f41b2cbc61c909a589e6cd00d281859a212583c68e8616248'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    archive = RECOVERED / 'archive_inventory.json'
    assert sha(archive) == ARCHIVE_SHA
    inventory = json.loads(archive.read_bytes())
    sources = {}

    def verified(path):
        raw = path.read_bytes()
        pin = inventory[str(path.relative_to(RECOVERED))]
        digest = hashlib.sha256(raw).hexdigest()
        assert len(raw) == pin['bytes'] and digest == pin['sha256'], path
        sources[str(path.relative_to(ROOT))] = digest
        return raw

    seminar = ROOT / 'experiments/2026-10-16_seminar-and-public-review'
    manifest = json.loads((seminar / 'seminar/source_manifest.json').read_bytes())
    for item in manifest['files']:
        path = seminar / item['path']
        assert path.stat().st_size == item['bytes'] and sha(path) == item['sha256']
        sources[str(path.relative_to(ROOT))] = item['sha256']

    for name in ['repo/handyrl/train.py', 'repo/handyrl/envs/ASRC/ASRCAISim1.py',
                 'module/r8_contest_sample/R8ContestPyRewardSample01.py',
                 'module/r8_contest_sample/R8ContestPyRewardSample02.py',
                 'repo/configs/R8_contest_agent_ruler_reward_models.json',
                 'repo/configs/R8_contest_learning_config_S_phase2_dense.json',
                 'reward_spec.json', 'training_spec.json', 'helpers/pool_hooks.py']:
        verified(RUN / name)
    train = (RUN / 'repo/handyrl/train.py').read_text()
    assert 'summed_advantages = sum(advantages.values())' in train
    assert "batch['outcome'], None, args['lambda'], 1," in train
    assert "batch['return'], batch['reward'], args['lambda'], args['gamma']" in train
    assert 'reward_components' not in (RUN / 'helpers/pool_hooks.py').read_text()

    rows = []
    grouped = defaultdict(list)
    for arm, expected in [('A', 107), ('B', 113)]:
        folder = RUN / 'main' / arm
        config = json.loads(verified(folder / 'config.json'))
        args = config['train_args']['Learner']
        assert args['batch_size'] == 4 and args['gamma'] == .997
        logs = list((folder / 'training/matches').glob('*.csv'))
        assert len(logs) == 1
        import io
        matches = list(csv.DictReader(io.StringIO(verified(logs[0]).decode())))
        assert len(matches) == expected
        for path in sorted((folder / 'episodes').glob('*/episode.json')):
            ep = json.loads(verified(path))
            assert ep['status'] == 'passed'
            ids = ep['adapter']['trainable_players']
            assert len(ids) == 4 and all(ep['policy_map'][i] == 'Learner' for i in ids)
            outcome = {ep['outcome'][str(i)] for i in ids}
            assert len(outcome) == 1
            outcome = outcome.pop()
            rewards = [ep['reward_total'][str(i)] for i in ids]
            assert all(math.isfinite(v) for v in rewards)
            average = statistics.mean(rewards)
            color = ep['generation']['learner_color']
            # MatchMonitor CSVは完了順。全行で別途集計照合する。
            row = dict(arm=arm, index=ep['generation']['index'], seed=ep['generation']['seed'],
                       opponent=ep['generation']['opponent']['Policy'], color=color,
                       outcome=outcome, reward_mean=average, reward_min=min(rewards), reward_max=max(rewards),
                       players_positive=sum(v > 0 for v in rewards), steps=ep['steps'])
            rows.append(row)
            grouped[arm].append(row)
        assert len(grouped[arm]) == expected
        # 完了順の違いを許し、両原票を順序に依存せず比較する。
        csv_values = sorted(float(m[f"Avg. totalReward[{'Blue' if m['Blue'] == 'Learner*' else 'Red'}]"])
                            for m in matches)
        json_values = sorted(r['reward_mean'] for r in grouped[arm])
        # CSVはチーム内Agent平均、JSONは学習4機平均。実全件で4/5の比を照合。
        # この換算を学習rewardや既存の原票へ書き戻さない。
        assert all(math.isclose(a, b * 4 / 5, rel_tol=1e-12, abs_tol=1e-12)
                   for a, b in zip(csv_values, json_values))

    def describe(part):
        return dict(n=len(part), positive_mean=sum(r['reward_mean'] > 0 for r in part),
                    all_four_positive=sum(r['players_positive'] == 4 for r in part),
                    reward_mean=statistics.mean(r['reward_mean'] for r in part) if part else None,
                    reward_range=[min(r['reward_mean'] for r in part), max(r['reward_mean'] for r in part)] if part else None)

    report = dict(status='passed', seminar_raw_verified=32, episodes_verified=len(rows),
                  archive_inventory_sha256=ARCHIVE_SHA, consumed_files_verified=len(sources), arms={},
                  local_native_or_model_loads=0, new_training_or_matches=0,
                  reward_terms_individually_recorded=False,
                  csv_team_mean_over_learner_four_mean=0.8,
                  inference_limit='正の報酬総量は方策勾配の符号や勝敗軽視を証明しない。項目別寄与・advantageは未記録。')
    for arm, part in grouped.items():
        report['arms'][arm] = dict(outcomes={str(o): describe([r for r in part if r['outcome'] == o]) for o in [-1, 0, 1]},
                                  opponents=dict(Counter(r['opponent'] for r in part)))
    report['dense_discount_examples'] = {str(seconds): .997 ** (seconds / 3) for seconds in [60, 300, 600, 900, 1800]}
    report['outcome_discount'] = 1
    (HERE / 'analysis.json').write_text(json.dumps(report, ensure_ascii=False, indent=2) + '\n')
    (HERE / 'source_hashes.json').write_text(json.dumps(sources, ensure_ascii=False, indent=2) + '\n')
    with (HERE / 'training_episodes.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
