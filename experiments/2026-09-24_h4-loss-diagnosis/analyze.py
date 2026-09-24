"""回収原本だけでH4敗戦を診断する。依存なし・シミュレータ実行なし。"""
from bisect import bisect_right
from collections import Counter
from copy import deepcopy
import hashlib
from itertools import combinations
import json
import math
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT/'experiments/2026-09-23_cpu-confirmation/recovered/cpu_confirmation_20260922T170812Z_17c5d3'
OFF = ROOT/'experiments/2026-09-23_submission-offline/recovered/submission_offline_20260923T152033Z_14d16c'


def read(p):
    return json.loads(p.read_text())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'))


def rows(root):
    result = []
    for row in read(root/'summary.json')['matches']:
        if row['opponent'] != 'H4':
            continue
        path = root/row['directory']/'0/validation_results.json'
        detail, = read(path)['details'].values()
        own = row['color']; opponent = 'Blue' if own == 'Red' else 'Red'
        assert not detail['error'] and not detail['red_error_message'] and not detail['blue_error_message']
        assert row['score'] == detail['scores'][own]
        assert not detail['config']['Loggers']
        cfg = deepcopy(detail['config'])
        seed = cfg.pop('seed')
        states = {}
        for color in ('Red', 'Blue'):
            states[color] = cfg['AssetConfigDispatcher'].pop(color+'InitialState')['elements']
        own_states = [s['value']['instanceConfig'] for s in states[own]]
        fighters, escort = own_states[:4], own_states[4]
        nearest = min(math.dist(s['pos'][:2], escort['pos'][:2]) for s in fighters)/1000
        result.append(dict(directory=row['directory'], color=own, repeat=row['repeat'], score=row['score'],
            outcome=row['outcome'], end_reason=detail['endReason'], simulation_seconds=detail['spentTime'],
            own_surviving_assets=detail['numAlives'][own], opponent_surviving_assets=detail['numAlives'][opponent],
            own_actual_missiles=detail['launchedMissilesAll'][own], opponent_actual_missiles=detail['launchedMissilesAll'][opponent],
            opponent_assets_lost=detail['hitCounts'][own], own_assets_lost=detail['hitCounts'][opponent],
            own_escort_x_km=escort['pos'][0]/1000, initial_nearest_escort_fighter_xy_km=nearest,
            seed=seed, initial_state_sha256=hashlib.sha256(canonical(states).encode()).hexdigest(),
            fixed_config_sha256=hashlib.sha256(canonical(cfg).encode()).hexdigest(), result_sha256=sha(path)))
    return result


def packages(path):
    return dict(line.split('==',1) for line in path.read_text().splitlines() if '==' in line)


def main():
    baseline, offline = rows(BASE), rows(OFF)
    assert len(baseline) == 80 and len(offline) == 4
    assert Counter(r['outcome'] for r in baseline) == dict(win=43,loss=35,draw=2)
    assert all(r['outcome'] == 'loss' and r['end_reason'] == 'ELIMINATION' for r in offline)
    spec = read(ROOT/'experiments/2026-09-23_submission-offline/manifest.json')
    for name, h in spec['base_files'].items():
        assert sha(BASE/'payload'/name) == sha(OFF/'payload'/name) == h
    for name, h in spec['agent_files'].items():
        source = 'agent_config.json' if name == 'config.json' else name
        assert sha(BASE/'payload/eval/CpuCheckpoint'/source) == sha(OFF/'payload/eval/SubmissionAgent'/name) == h
    initial_overlap = set(r['initial_state_sha256'] for r in baseline) & set(r['initial_state_sha256'] for r in offline)
    assert not initial_overlap
    fixed_config = {}
    for color in ('Red','Blue'):
        a = {r['fixed_config_sha256'] for r in baseline if r['color'] == color}
        b = {r['fixed_config_sha256'] for r in offline if r['color'] == color}
        assert len(a) == 1 and a == b
        fixed_config[color] = next(iter(a))
    a,b = packages(BASE/'installed_packages.txt'),packages(OFF/'installed_packages.txt')
    env_diff = dict(added={k:v for k,v in b.items() if k not in a},
        changed={k:dict(before=a[k],after=v) for k,v in b.items() if k in a and a[k] != v},
        removed={k:v for k,v in a.items() if k not in b})
    losses = [r for r in baseline if r['outcome'] == 'loss']
    loss_survivors = Counter(r['own_surviving_assets'] for r in losses)
    blocks = [baseline[i:i+4] for i in range(0,80,4)]
    all_loss_blocks = [dict(start=i*4, directories=[r['directory'] for r in block],
        mean=statistics.mean(r['score'] for r in block)) for i,block in enumerate(blocks)
        if all(r['outcome'] == 'loss' for r in block)]
    red = [r for r in baseline if r['color']=='Red']; blue = [r for r in baseline if r['color']=='Blue']
    # 同じ80戦から赤青各2を非復元抽出する全608,400組。検定p値ではない。
    red_sums = [x['score']+y['score'] for x,y in combinations(red,2)]
    blue_sums = sorted(x['score']+y['score'] for x,y in combinations(blue,2))
    total = len(red_sums)*len(blue_sums)
    threshold = sum(r['score'] for r in offline)
    lower_count = sum(bisect_right(blue_sums,threshold-x+1e-14) for x in red_sums)
    all_loss_count = math.comb(sum(r['outcome']=='loss' for r in red),2)*math.comb(sum(r['outcome']=='loss' for r in blue),2)
    ranges = {}
    for key in ['score','simulation_seconds','own_surviving_assets','own_actual_missiles','own_escort_x_km','initial_nearest_escort_fighter_xy_km']:
        ranges[key] = dict(baseline_all=[min(r[key] for r in baseline),max(r[key] for r in baseline)],
            baseline_losses=[min(r[key] for r in losses),max(r[key] for r in losses)],
            offline=[r[key] for r in offline])
    report = dict(status='diagnosed_from_saved_results_no_new_matches', baseline_run=BASE.name, offline_run=OFF.name,
        baseline_h4=dict(matches=80, wins=43, losses=35, draws=2,
            loss_end_reasons=dict(Counter(r['end_reason'] for r in losses)), loss_surviving_assets=dict(loss_survivors)),
        offline_matches=offline, fixed_config_sha256_by_color=fixed_config,
        identical_agent_and_weight=True, identical_evaluation_sources=True, duplicate_initial_states=0,
        package_differences=env_diff, ranges=ranges, nonoverlapping_four_match_blocks=dict(total=20,all_loss=all_loss_blocks),
        stratified_historical_resampling=dict(total_combinations=total, all_loss_count=all_loss_count,
            all_loss_fraction=all_loss_count/total, mean_at_or_below_offline_count=lower_count,
            mean_at_or_below_offline_fraction=lower_count/total,
            note='過去標本からの赤青各2戦の非復元抽出。将来確率・環境影響の検定p値ではない。'),
        findings=['全4敗は護衛対象機喪失のELIMINATION。自軍戦闘機3〜4機が残存。',
            'Agent/重み/評価ソースとseed・初期配置以外の保存済みManager設定は一致。',
            '保存された初期配置に追試との重複なし。過去の35敗にも護衛対象機喪失があり、4敗ブロックも存在。',
            '依存全体は同一でなく、環境影響を除外できない。行動も確率的で乱数固定なし。',
            'make-log=0のため移動・標的選択・ミサイル命中の時系列はなく、具体的原因は断定不能。'],
        decision='方策・重みの即修正やH4置換は行わない。まず固定乱数と時系列ログによる診断を別試験として準備する。',
        source_sha256={str(p.relative_to(ROOT)):sha(p) for p in [BASE/'summary.json',OFF/'summary.json',
            BASE/'installed_packages.txt',OFF/'installed_packages.txt',
            ROOT/'simulator/user_plugins/r8_contest_models/r8_contest_models/config/factory/ruler.json']})
    (HERE/'analysis.json').write_text(json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in report.items() if k not in ['source_sha256','offline_matches','package_differences','ranges']},ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
