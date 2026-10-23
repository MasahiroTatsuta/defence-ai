"""新版の原スコア・イベント診断・両陣営の制限を独立検査。標準ライブラリのみ。"""
import json
import math
from pathlib import Path
import sys


def check_result(dest, card):
    dest = Path(dest)
    result = json.loads((dest / '0/validation_results.json').read_text())
    metrics = json.loads((dest / 'metrics.json').read_text())
    log = (dest / 'match.log').read_text()
    if any(s in log for s in ('TimeOut', 'Traceback (most recent call last)', 'MemoryLimitExceed')):
        raise ValueError('対戦例外またはタイムアウト')
    assert result['status'] == 'success' and result['own'] == card['color'] and len(result['details']) == 1
    assert result['win'] + result['loss'] + result['draw'] == 1
    detail, = result['details'].values()
    assert not any(detail.get(k) for k in ('error', 'red_error_message', 'blue_error_message'))
    assert 'hit_rate' not in detail and 'time_bonus' not in detail
    d = detail['diagnostics']
    assert d['schema'] == 'v1.1.0-hit-events-v1' and d['distribution_version'] == '1.1.0'
    assert d['score_basis'] == 'hit_events/all_fighters_remaining_missiles'
    assert math.isfinite(d['spent_time']) and d['spent_time'] >= 0
    bonus = 0.1 * min(1, max(0, 2 - d['spent_time'] / 900))
    assert math.isclose(d['time_bonus'], bonus, rel_tol=0, abs_tol=1e-15)
    for color in ('Red', 'Blue'):
        hits, launched = d['hit_counts'][color], d['launched_missiles'][color]
        assert type(hits) is int and type(launched) is int and 0 <= hits <= launched
        assert d['hit_rates'][color] == (hits / launched if launched else 0.0)
        assert math.isfinite(detail['scores'][color]) and 0 <= detail['scores'][color] <= 1
        times = metrics['team_action_seconds'][color]
        assert times and all(math.isfinite(t) and 0 <= t < 3.0 for t in times)
    assert math.isclose(sum(detail['scores'].values()), 1.0, rel_tol=0, abs_tol=1e-15)
    if result['draw']:
        assert detail['scores'] == {'Red': 0.5, 'Blue': 0.5} and d['winner_hit_rate'] == 0.0
    else:
        assert detail['endReason'] in ('PENALTY', 'ELIMINATION')
        winner = card['color'] if result['win'] else ('Blue' if card['color'] == 'Red' else 'Red')
        rate = d['hit_rates'][winner]
        assert d['winner_hit_rate'] == rate
        assert math.isclose(detail['scores'][winner], 0.6 + 0.3 * rate + bonus, rel_tol=0, abs_tol=1e-15)
    assert metrics['distribution_version'] == '1.1.0' and metrics['seed'] == card['seed']
    assert metrics['python_version'][:2] == [3, 10] and metrics['python_executable']
    assert metrics['includes_first_model_load'] and not metrics['model_warmup']
    assert 0 < metrics['peak_rss_bytes'] < 7.5 * 1024**3
    assert 1 <= len(metrics['cpu_affinity']) <= 4
    return dict(card=card, status='passed', scores=detail['scores'], diagnostic_schema=d['schema'],
                max_action_seconds={c: max(metrics['team_action_seconds'][c]) for c in ('Red', 'Blue')},
                peak_rss_bytes=metrics['peak_rss_bytes'], end_reason=detail['endReason'],
                verification_python=list(sys.version_info[:3]), verification_executable=sys.executable)


def main():
    assert sys.version_info[:2] == (3, 10), '原票検査は対戦と同じPython3.10で実行してください'
    dest, card_path, output = map(Path, sys.argv[1:])
    metrics = json.loads((dest / 'metrics.json').read_text())
    assert metrics['python_executable'] == sys.executable, '対戦と原票検査のexecutableが異なります'
    checked = check_result(dest, json.loads(card_path.read_text()))
    output.write_text(json.dumps(checked, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
