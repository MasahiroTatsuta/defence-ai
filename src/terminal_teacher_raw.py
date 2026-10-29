"""O1_raw研究専用。公式生Uを保持し、旧O1の範囲契約は変更しない。"""
import copy
import math
import struct
from src.terminal_teacher import digest, validate_probe

CONTRACT_ID = 'o1-raw-terminal-teacher-v1'
SCORE_CONTRACT_ID = 'official-raw-terminal-score-v1'


def finite_number(value, label):
    if type(value) not in (int, float):
        raise ValueError(label + ': bool/非数値不可')
    try:
        valid = math.isfinite(value)
    except OverflowError:
        valid = False
    if not valid:
        raise ValueError(label + ': 有限値が必要')
    return value


def float32_witness(value):
    finite_number(value, 'teacher')
    try:
        cast = struct.unpack('!f', struct.pack('!f', value))[0]
    except (OverflowError, struct.error) as exc:
        raise ValueError('teacher: float32変換でoverflow') from exc
    if not math.isfinite(cast):
        raise ValueError('teacher: float32変換後が非有限')
    return cast


def validated_utilities(record):
    """元票の公式再計算・全機inventory・配賦一致に加え数値型/finiteを検査。"""
    if type(record['official']['decisive']) is not bool:
        raise ValueError('official.decisive: boolが必要')
    for field in ('legacy_outcome', 'legacy_manager_score', 'candidate_utility_by_player'):
        for value in record[field].values():
            finite_number(value, field)
    for field in ('scores', 'utilities', 'hit_rates'):
        for value in record['official'][field].values():
            finite_number(value, 'official.' + field)
    finite_number(record['official']['time_bonus'], 'time_bonus')
    finite_number(record['official']['spent_time'], 'spent_time')
    # boolとintのPython等値を利用した不正計数を排除する。
    for field in ('initial_missiles', 'remaining_missiles', 'launched_missiles', 'hit_counts'):
        for value in record[field].values():
            if type(value) is not int or value < 0:
                raise ValueError(field + ': 非負整数が必要')
    for field in ('initial_fighters', 'final_fighters'):
        for fighter in record[field].values():
            for key in ('initial_missiles', 'remaining_missiles'):
                if type(fighter[key]) is not int or fighter[key] < 0:
                    raise ValueError('fighter inventory: 非負整数が必要')
    utilities = validate_probe(record)
    for value in utilities.values():
        finite_number(value, 'official utility')
    return utilities


def connect(episode, record, arm):
    if arm not in ('Ctrain', 'O1_raw') or not isinstance(episode, dict):
        raise ValueError('O1_raw契約の群名とepisodeが必要')
    utilities = validated_utilities(record)
    if episode['outcome'] != record['legacy_outcome'] or episode['score'] != record['legacy_manager_score']:
        raise ValueError('episodeと原票の教師値/scoreが不一致')
    for value in episode['outcome'].values():
        if type(value) is not int or value not in (-1, 0, 1):
            raise ValueError('旧outcomeは二値勝敗/引分のみ')
    for value in episode['score'].values():
        finite_number(value, 'legacy score')
    target = episode['outcome'] if arm == 'Ctrain' else utilities
    cast = {p: float32_witness(v) for p, v in target.items()}
    result = episode if arm == 'Ctrain' else dict(episode, outcome=dict(target))
    receipt = dict(schema=CONTRACT_ID, score_contract=SCORE_CONTRACT_ID, status='passed', arm=arm,
        probe_sha256=digest(record), legacy_outcome=copy.deepcopy(episode['outcome']),
        teacher_outcome=dict(target), official_utility=dict(utilities), float32_witness=cast,
        changed_fields=[] if arm == 'Ctrain' else ['outcome'], dense_actor_return_weight=1,
        reward_and_moments_unchanged=True, clipping=False, normalization=False,
        native_numeric_update_verified=False)
    return result, receipt
