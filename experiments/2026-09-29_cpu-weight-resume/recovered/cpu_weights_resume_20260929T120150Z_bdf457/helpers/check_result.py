"""エラー・タイムアウト・不正スコアを完走と誤認しない。"""
import json
import math
from pathlib import Path

def check_result(dest, color):
    dest = Path(dest)
    result = json.loads((dest/'0/validation_results.json').read_text())
    metrics = json.loads((dest/'metrics.json').read_text())
    log = (dest/'match.log').read_text()
    if any(s in log for s in ('TimeOut', 'Traceback (most recent call last)', 'MemoryLimitExceed')):
        raise ValueError('対戦ログに例外またはタイムアウトがあります')
    if result['status'] != 'success' or result['own'] != color or len(result['details']) != 1:
        raise ValueError('対戦未完了です')
    detail, = result['details'].values()
    if any(detail.get(k) for k in ('error', 'red_error_message', 'blue_error_message')):
        raise ValueError('いずれかの陣営で行動エラーです')
    if not all(math.isfinite(detail['scores'][c]) for c in ('Red', 'Blue')):
        raise ValueError('スコアが非有限です')
    if result['win'] + result['loss'] + result['draw'] != 1:
        raise ValueError('勝敗数が不正です')
    times = metrics['team_action_seconds'][color]
    if not times or not all(math.isfinite(t) and 0 <= t < 3.0 for t in times):
        raise ValueError('行動時間3秒の検査に失敗しました')
    if not 0 < metrics['peak_rss_bytes'] < 7.5*1024**3:
        raise ValueError('最大RSS 7.5 GiBの検査に失敗しました')
    return dict(color=color, score=detail['scores'][color],
                outcome=next(k for k in ('win','loss','draw') if result[k]),
                end_reason=detail['endReason'], action_calls=len(times),
                max_team_action_seconds=max(times),
                peak_rss_bytes=metrics['peak_rss_bytes'])
