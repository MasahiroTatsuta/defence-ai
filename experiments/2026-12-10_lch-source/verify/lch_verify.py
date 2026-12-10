"""LCH（LC＋HG、experiments/2026-12-10_lch-design）の deploy の行の規則の全行再計算。
LC の検査（lc_verify と同じつなぎ方）に HG の検査器（hg_verify、HG探索で使ったものと同一bytes）を1段足したもの。
adapter の段の逆順に戻す：RC → PD → E2 → HG → L2。
- RC・PD・E2：lc_verify と同じ（各検査器は自分の記録を再計算して照合し、自分の変えた項目を戻して記録を除き、次へ渡す）。
  PD は「ほかの規則（L1 を含む）がこの行の turn を変えたら当たらない」を、行の l1 の記録で確かめる（HG で630秒より前に当たった L1 も同じ扱い）。
- HG：hg_verify.check_match(·,'HGL')（引き金を機体ごとに再計算して照合し、働いている行は g2 を照合して pitch を NN の値へ戻し、
  630秒より前の行は l1 を l1_reference と照合して切り替え前の形へ戻す）。HG の検査器の「最後の呼び先」l2_verify を L2 の検査へつなぐ。
  hg_verify は e1・pd・rc の記録が無いことを求めるが、その前の段で取り除かれている。
- L2：l2_verify.check_match(·,'L2',630.0)。
LC の腕は lc_verify.check_match(·,('E2','EVF','PD','RC'),…)（hg・g2 の記録が無いこと）。
戻り値は各検査器の集計を合わせたもの（同じ名前の数が2つの検査器から来たら止まる）。"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import l2_verify
import lc_verify
import verify_reference as vr

Violation = vr.Violation
L2_SWITCH_S = 630.0
FACTORS = ('E2', 'EVF', 'PD', 'RC', 'HG')
CHAIN = ('RC', 'PD', 'E2', 'HG')
MODULES = {'RC': 'rc_verify', 'PD': 'pd_verify', 'E2': 'e2_verify', 'HG': 'hg_verify'}
ARMS = {'RC': 'RCL', 'PD': 'PDL', 'E2': 'E2L', 'HG': 'HGL'}
_COPIES = {}


def _copy(factor):
    if factor not in _COPIES:
        name = MODULES[factor]
        spec = importlib.util.spec_from_file_location('lch_chain_' + name, HERE / (name + '.py'))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        if module.l2_verify is not l2_verify or module.L2_SWITCH_S != L2_SWITCH_S or module.Violation is not Violation:
            raise RuntimeError('unexpected verifier layout: ' + name)
        _COPIES[factor] = module
    return _COPIES[factor]


class _Next(lc_verify._Next):
    """lc_verify._Next に、check_match 以外の名前（hg_verify が使う l2_verify._assigned・_boundary などの純粋な補助）を本物の l2_verify から渡すことを足したもの。"""

    def __getattr__(self, name):
        if name.startswith('__'):
            raise AttributeError(name)
        return getattr(l2_verify, name)


def check_match(rows, nn_rnorms, nn_missiles):
    """1試合ぶんの LCH の deploy の行を検査する。違反があれば Violation。nn_rnorms・nn_missiles は lc_verify と同じ。"""
    rows = list(rows)
    for row in rows:
        if row.get('kind', 'deploy') != 'deploy':
            raise Violation('only deploy rows are expected in the LCH chain')
        decision = row['decision']
        for key in ('e1', 'pd', 'rc', 'hg'):
            if key not in decision:
                raise Violation('%s record missing in the LCH arm (t=%r own=%r)' % (key, row['input'].get('t'), row['input'].get('own')))
        if any(k in decision for k in ('ev1', 't1')) or decision.get('s3') is not None:
            raise Violation('EV1/T1/S3 record in the LCH arm')
    extras = {'RC': nn_rnorms, 'PD': nn_missiles}

    def call(i, current):
        if i == len(CHAIN):
            return l2_verify.check_match(current, 'L2', L2_SWITCH_S)
        factor = CHAIN[i]
        module = _copy(factor)
        collected = {}

        def onward(next_rows):
            collected['next'] = call(i + 1, next_rows)
            return {}

        module.l2_verify = _Next(onward)
        try:
            if factor == 'E2':
                own = module.check_match(current, ARMS[factor])
            elif factor == 'HG':
                own = module.check_match(current, ARMS[factor])
            else:
                own = module.check_match(current, ARMS[factor], extras[factor])
        finally:
            module.l2_verify = l2_verify
        if 'next' not in collected:
            raise Violation('the %s verifier did not hand rows on' % factor)
        return lc_verify._merge(collected['next'], own, factor)

    return call(0, rows)
