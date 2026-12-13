"""LC（L2＋探索を通った因子の組み合わせ、experiments/2026-12-06_lc-design）の deploy の行の規則の全行再計算。

各因子の検査器（rc_verify・pd_verify・e2_verify。どれも各探索で使ったものと同一bytes、このファイルは変えない）は、
自分の記録を純粋な参照で再計算して照合し、自分の変えた項目を戻して記録を除いた行を、最後に l2_verify.check_match(·,'L2',630.0) へ渡す。
LC ではこの「最後の呼び先」を、adapter の段の逆順（RC → PD → E2 → L2）の次の因子の検査器へつなぐ。
- RC：射撃閾値を NN の値へ戻し、rc の記録を除く（RC は E2 の後の最後の target を見るので、最初に検査する）。
- PD：turn を PD の前の値へ戻し、pd の記録を除く（PD は turn だけを変え、target・射撃閾値を見ない）。
- E2：target を E2 の前の値（Q1 の後の target）へ戻し、e1 の記録を除く。
- L2：l2_verify.check_match(·,'L2',630.0)（D2・W1・W2・Q1・切り替え630秒のL2の守り役）。
つなぎ方：選んだ因子ごとに検査器のモジュールを別名で読み直し（元のモジュールと bytes は変えない）、その写しの中の名前 l2_verify を
「次の因子の検査器を呼ぶ小さな物（_Next）」に差し替える。_Next は呼ばれた引数が ('L2', 630.0) であることを確かめてから次へ渡す。
EVF は deploy の行動・判断を変えないので、この連鎖には入らない（control の行は evf_verify.check_match で別に検査する）。
戻り値は、各検査器の集計（rc_・pd_・e2_ を頭に付けた数など）と L2 の集計を合わせたもの。同じ名前の数が2つの検査器から来たら止まる。"""
import importlib.util
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

import l2_verify
import verify_reference as vr

Violation = vr.Violation
L2_SWITCH_S = 630.0
FACTORS = ('E2', 'EVF', 'PD', 'RC')
CHAIN = ('RC', 'PD', 'E2')          # 戻す順（adapter の段の逆順）
MODULES = {'RC': 'rc_verify', 'PD': 'pd_verify', 'E2': 'e2_verify'}
ARMS = {'RC': 'RCL', 'PD': 'PDL', 'E2': 'E2L'}
_COPIES = {}


def _copy(factor):
    """因子の検査器を別名で読み直した写し（1回だけ作る）。元のモジュール（sys.modules の rc_verify など）は変えない。"""
    if factor not in _COPIES:
        name = MODULES[factor]
        spec = importlib.util.spec_from_file_location('lc_chain_' + name, HERE / (name + '.py'))
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        if module.l2_verify is not l2_verify or module.L2_SWITCH_S != L2_SWITCH_S or module.Violation is not Violation:
            raise RuntimeError('unexpected verifier layout: ' + name)
        _COPIES[factor] = module
    return _COPIES[factor]


class _Next:
    """検査器の写しの中の l2_verify の代わり。check_match(rows, 'L2', 630.0) を次の因子の検査器へ渡す（それ以外の名前は使わせない）。"""

    def __init__(self, call):
        self._call = call

    def check_match(self, rows, arm, switch):
        if arm != 'L2' or switch != L2_SWITCH_S:
            raise Violation('the chained verifier must hand rows to the L2 check (got %r, %r)' % (arm, switch))
        return self._call(rows)


def _merge(base, extra, factor):
    clash = sorted(set(base) & set(extra))
    if clash:
        raise RuntimeError('counter names clash at %s: %r' % (factor, clash))
    out = dict(base)
    out.update(extra)
    return out


def check_match(rows, chosen, nn_rnorms=None, nn_missiles=None):
    """1試合ぶんの LC の deploy の行を検査する。違反があれば Violation。
    chosen：選んだ因子（FACTORS の部分集合。EVF は deploy の行を変えないのでここでは使わない）。
    nn_rnorms：RC の照合用（rc_verify.nn_own_rnorms の並び）か None。nn_missiles：PD の照合用（pd_verify.nn_friend_missiles の並び）か None。"""
    chosen = tuple(chosen)
    unknown = [f for f in chosen if f not in FACTORS]
    if unknown:
        raise ValueError(unknown)
    steps = [f for f in CHAIN if f in chosen]
    extras = {'RC': nn_rnorms, 'PD': nn_missiles}
    rows = list(rows)
    for row in rows:
        if row.get('kind', 'deploy') != 'deploy':
            raise Violation('only deploy rows are expected in the LC chain')
        decision = row['decision']
        for factor, key in (('E2', 'e1'), ('PD', 'pd'), ('RC', 'rc')):
            if (key in decision) != (factor in chosen):
                raise Violation('%s record %s in the LC arm (chosen %r, t=%r own=%r)' % (key, 'present' if key in decision else 'missing', chosen,
                                                                                            row['input'].get('t'), row['input'].get('own')))
        if any(k in decision for k in ('ev1', 't1')) or decision.get('s3') is not None or decision.get('g2') is not None:
            raise Violation('EV1/T1/S3/G2H record in the LC arm')

    def call(i, current):
        if i == len(steps):
            return l2_verify.check_match(current, 'L2', L2_SWITCH_S)
        factor = steps[i]
        module = _copy(factor)
        collected = {}

        def onward(next_rows):
            collected['next'] = call(i + 1, next_rows)
            return {}

        module.l2_verify = _Next(onward)
        try:
            extra = extras.get(factor)
            if factor == 'E2':
                own = module.check_match(current, ARMS[factor])
            else:
                own = module.check_match(current, ARMS[factor], extra)
        finally:
            module.l2_verify = l2_verify
        if 'next' not in collected:
            raise Violation('the %s verifier did not hand rows on' % factor)
        return _merge(collected['next'], own, factor)

    return call(0, rows)
