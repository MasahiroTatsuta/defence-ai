"""O1_raw用の単一CPU結果再計算。範囲仮定を置かず公式原票と照合する。"""
import math
from src.official_terminal_score import score_terminal, TEAMS
from src.terminal_teacher_raw import SCORE_CONTRACT_ID, finite_number


def close(value, expected, label):
    finite_number(value, label)
    finite_number(expected, label + '.expected')
    if not math.isclose(value, expected, rel_tol=0, abs_tol=1e-15):
        raise ValueError(label + ': 公式再計算と不一致')


def verify_result(result):
    if result['status'] != 'success' or result['own'] not in TEAMS:
        raise ValueError('成功した単一対戦が必要')
    flags = [result[k] for k in ('win', 'loss', 'draw')]
    if any(type(v) is not int or v not in (0, 1) for v in flags) or sum(flags) != 1:
        raise ValueError('単一対戦の勝敗フラグが不正')
    if len(result['details']) != 1:
        raise ValueError('一試合のdetailsが必要')
    detail, = result['details'].values()
    if detail['error'] is not False or any(detail.get(k) not in (None, '') for k in ('red_error_message','blue_error_message')):
        raise ValueError('エラー試合は得点化しない')
    d = detail['diagnostics']
    if (d['schema'] != 'v1.1.0-hit-events-v1' or d['distribution_version'] != '1.1.0'
            or d['score_basis'] != 'hit_events/all_fighters_remaining_missiles'):
        raise ValueError('計数schema/version/basis不一致')
    for field in ('scores',):
        if set(detail[field]) != set(TEAMS):raise ValueError('両陣営の得点が必要')
    for field in ('hit_counts', 'launched_missiles', 'hit_rates'):
        if set(d[field]) != set(TEAMS):raise ValueError('両陣営の計数が必要')
    own = result['own'];other = 'Blue' if own == 'Red' else 'Red'
    winner = own if result['win'] else other if result['loss'] else 'Draw'
    computed = score_terminal(winner=winner, end_reason=detail['endReason'], spent_time=d['spent_time'],
        hit_counts=d['hit_counts'], launched_missiles=d['launched_missiles'], error=False)
    if bool(result['draw']) != (not computed['decisive']):
        raise ValueError('終了理由と勝敗フラグが矛盾')
    for team in TEAMS:
        close(detail['scores'][team], computed['scores'][team], 'score.' + team)
        close(d['hit_rates'][team], computed['hit_rates'][team], 'hit_rate.' + team)
    close(d['time_bonus'], computed['time_bonus'], 'time_bonus')
    close(d['winner_hit_rate'], computed['hit_rates'].get(winner, 0.), 'winner_hit_rate')
    return dict(status='passed', score_contract=SCORE_CONTRACT_ID, official=computed,
        scores=dict(detail['scores']), clipping=False, independent_event_stream_audited=False)
