"""新版の原スコア・イベント診断・両陣営の制限を独立検査。標準ライブラリのみ。"""
import json
import hashlib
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
    from src.official_raw_result import verify_result
    proof = verify_result(result)
    if result['own'] != card['color'] or metrics['card'] != card:
        raise ValueError('CPU原票とカード不一致')
    for color in ('Red','Blue'):
        times=metrics['team_action_seconds'][color]
        if not times or any(type(t) not in (int,float) or not math.isfinite(t) or not 0<=t<3.0 for t in times):
            raise ValueError('公式応答時間上限')
    detail, = result['details'].values()
    d=detail['diagnostics']
    from kaggle_nb.o1_raw_cold_gate import verify as verify_cold
    cold=verify_cold(metrics)
    assert type(metrics['torch_threads']) is int and metrics['torch_threads']==1
    assert metrics['distribution_version'] == '1.1.0' and metrics['seed'] == card['seed']
    assert metrics['python_version'][:2] == [3, 10] and metrics['python_executable']
    assert metrics['includes_first_model_load'] and not metrics['model_warmup']
    assert type(metrics['peak_rss_bytes']) is int and 0 < metrics['peak_rss_bytes'] < 7.5 * 1024**3
    assert len(metrics['cpu_affinity']) == len(set(metrics['cpu_affinity'])) == 4
    assert all(type(c) is int and c >= 0 for c in metrics['cpu_affinity'])
    return dict(card=card, status='passed', cold=cold, score_contract=proof['score_contract'], raw_result_sha256=hashlib.sha256((dest/'0/validation_results.json').read_bytes()).hexdigest(), scores=detail['scores'], diagnostic_schema=d['schema'],
                max_action_seconds={c: max(metrics['team_action_seconds'][c]) for c in ('Red', 'Blue')},
                peak_rss_bytes=metrics['peak_rss_bytes'], end_reason=detail['endReason'],
                verification_python=list(sys.version_info[:3]), verification_executable=sys.executable)


def score_row(dest,card):
    """実ファイルの得点/資源を検査。全stream・NN・3者比較の独立監査前は未受理。"""
    report=check_result(dest,card)
    return dict(card,score=report['scores'][card['color']],verified=False,error=None,validation_stage='score_and_resources_only',
        score_contract=report['score_contract'],raw_result_sha256=report['raw_result_sha256'])


def main():
    assert sys.version_info[:2] == (3, 10), '原票検査は対戦と同じPython3.10で実行してください'
    dest, card_path, output = map(Path, sys.argv[1:])
    metrics = json.loads((dest / 'metrics.json').read_text())
    assert metrics['python_executable'] == sys.executable, '対戦と原票検査のexecutableが異なります'
    checked = check_result(dest, json.loads(card_path.read_text()))
    output.write_text(json.dumps(checked, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
