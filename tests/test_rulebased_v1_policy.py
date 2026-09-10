"""Agents/RuleBasedV1 の Policy ロジックの単体テスト。

Policy は observation を見て action を返すだけの純粋な Python なので、
ASRCAISim1 を入れられないローカル環境(Intel Mac)でも検証できる。
`StandalonePolicy` だけをスタブして読み込む。

    .venv/bin/python tests/test_rulebased_v1_policy.py

Kaggle で対戦を回す前にここを通しておくこと。1回の対戦検証に数十分かかるので、
条件分岐の取り違えはローカルで潰しておく方が圧倒的に速い。
"""

import importlib.util
import math
import os
import sys
import types

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# --- ASRCAISim1.policy.StandalonePolicy をスタブする ---
_m = types.ModuleType("ASRCAISim1")
_p = types.ModuleType("ASRCAISim1.policy")


class _StandalonePolicy:
    def __init__(self):
        pass


_p.StandalonePolicy = _StandalonePolicy
sys.modules.setdefault("ASRCAISim1", _m)
sys.modules.setdefault("ASRCAISim1.policy", _p)

_spec = importlib.util.spec_from_file_location(
    "rulebased_v1", os.path.join(ROOT, "Agents", "RuleBasedV1", "__init__.py"))
rb = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(rb)


# --- config.json の turnTable と揃えること ---
# 15度刻み。30度刻みでは細かい進路指定(散開の12度など)が丸めで消えてしまう。
# _nearestTurnIndex が等間隔を前提に index を逆算しているので、等間隔を保つこと。
TURN_TABLE = [-180.0 + 15.0 * i for i in range(24)]


class _Discrete:
    def __init__(self, n):
        self.n = n


ACTION_SPACE = {"turn": _Discrete(len(TURN_TABLE)), "speed": _Discrete(3),
                "alt": _Discrete(4), "target": _Discrete(6)}


def make_obs(idx=1, x=0.0, y=0.0, marginSide=150.0, marginFront=150.0, marginBack=150.0,
             escorted=None, enemy=None, threatAz=None, remMsls=8.0,
             minRNormE=1.0e3, worstAz=0.0):
    """escorted / enemy は (方位deg, 距離km, targetとして指定する値, 正規化射程) のタプル。

    正規化射程は RTail=0 / RHead=1。省略時は 0.1（十分近い）とする。
    minRNormE は「相手の包絡線での正規化距離の最小値」。小さいほど危険。
    """
    own = np.zeros(13)
    own[0], own[1] = x, y
    own[5], own[6], own[7] = marginSide, marginFront, marginBack
    own[8] = idx
    own[9] = remMsls
    own[11], own[12] = minRNormE, worstAz
    e = np.zeros(6)
    if escorted:
        e[0] = 1.0
        e[1], e[2], e[4] = escorted[:3]
        e[5] = escorted[3] if len(escorted) > 3 else 0.1
    n = np.zeros(6)
    if enemy:
        n[0] = 1.0
        n[1], n[2], n[4] = enemy[:3]
        n[5] = enemy[3] if len(enemy) > 3 else 0.1
    t = np.zeros(2)
    if threatAz is not None:
        t[0] = 1.0
        t[1] = threatAz
    return {"own": own, "escorted": e, "enemy": n, "threat": t}


def act(policy, obs, name="dummy"):
    a = policy.step(obs, 0.0, False, {}, name, None, ACTION_SPACE)
    return {"az": TURN_TABLE[a["turn"]], "speed": a["speed"],
            "alt": a["alt"], "target": a["target"]}


def fresh(**kw):
    """蛇行・クランクの状態を持ち越さないよう、毎回新しい Policy を作る。

    蛇行と散開は既定で切る。どちらも目標方位に角度を上乗せするので、
    切っておかないと「どの分岐に入ったか」を方位から読み取れなくなる。
    それぞれ専用のテストで明示的に有効化して検証する。
    """
    args = {"weaveDeg": 0.0, "spreadKm": 0.0}
    args.update(kw)
    return rb.RoleBasedPolicy(args)


def same_az(a, b):
    """方位の一致判定。turnTable には -180 しか無いので ±180 を同一とみなす。"""
    return abs(((a - b) + 180.0) % 360.0 - 180.0) < 1e-6


def angle_between(a, b):
    """2つの方位の差[deg]（0〜180）。"""
    return abs(((a - b) + 180.0) % 360.0 - 180.0)


def is_forward(az):
    """前進成分があるか（±90度未満）。turnTable が30度刻みで量子化されるため、
    厳密な角度ではなく「前進しているか」で判定する。"""
    return math.cos(math.radians(az)) > 1e-9


FAILURES = []


def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        FAILURES.append(msg)


def main():
    print("― 射撃: どの役割でも撃てるものは撃つ（初版の最大の失敗を防ぐ） ―")
    pol = fresh()
    # アタッカーは護衛対象機を優先
    a = act(pol, make_obs(idx=1, escorted=(30.0, 60.0, 2), enemy=(10.0, 50.0, 1)), "f1")
    check(a["target"] == 2, f"アタッカーは護衛対象機を優先する {a}")
    # 護衛対象機が射程外なら敵戦闘機を撃つ（初版はここで撃たずに全滅した）
    pol = fresh()
    a = act(pol, make_obs(idx=1, escorted=(30.0, 120.0, 2), enemy=(10.0, 50.0, 1)), "f1")
    check(a["target"] == 1, f"アタッカーも敵戦闘機を撃つ {a}")
    # 護衛対象機が見えていなくても敵戦闘機を撃つ
    pol = fresh()
    a = act(pol, make_obs(idx=1, enemy=(10.0, 50.0, 1)), "f1")
    check(a["target"] == 1, f"護衛対象機が見えなくても敵戦闘機を撃つ {a}")
    # ディフェンダーは敵戦闘機を優先
    pol = fresh()
    a = act(pol, make_obs(idx=4, escorted=(30.0, 60.0, 2), enemy=(10.0, 50.0, 1)), "f4")
    check(a["target"] == 1, f"ディフェンダーは敵戦闘機を優先する {a}")
    # ディフェンダーも護衛対象機を撃てるなら撃つ
    pol = fresh()
    a = act(pol, make_obs(idx=4, escorted=(30.0, 60.0, 2)), "f4")
    check(a["target"] == 2, f"ディフェンダーも護衛対象機を撃つ {a}")

    print("― 射撃は正規化射程で判断する（BenchMark と同じ kShoot=0.25） ―")
    # 平坦な距離しきい値ではほぼ常に最大射程で撃つことになり当たらない。
    pol = fresh()
    check(act(pol, make_obs(idx=1, escorted=(0.0, 60.0, 2, 0.20)), "f1")["target"] == 2,
          "正規化射程 0.20 (<=0.25) なら撃つ")
    pol = fresh()
    check(act(pol, make_obs(idx=1, escorted=(0.0, 60.0, 2, 0.40)), "f1")["target"] == 0,
          "正規化射程 0.40 では、距離が近くても撃たない")
    pol = fresh()
    check(act(pol, make_obs(idx=1, escorted=(0.0, 85.0, 2, 0.10)), "f1")["target"] == 0,
          "正規化射程が良くても距離の保険(80km)を超えたら撃たない")

    print("― 離脱: 相手の包絡線に入ったら、警報が無くても離脱する ―")
    # 被弾警報(MWS)が出るのは全ステップの3%程度しかなく、警報を待つ設計では
    # 間に合わない(実測で警報0のまま全滅していた)。
    pol = fresh()
    a = act(pol, make_obs(idx=1, x=-100.0, escorted=(0.0, 60.0, 2, 0.10),
                          minRNormE=0.10, worstAz=0.0), "f1")
    check(abs(a["az"]) == 90.0, f"包絡線に深く入った(0.10<=0.15) → 離脱機動 {a}")

    print("― 射撃と離脱は独立（ここを結合させて射撃0回になった） ―")
    # 第4版の初回実装では「離脱中は撃たない」としたため、相手の包絡線に入ると
    # 撃てなくなり、1試合で射撃要求が0回になった。相手の包絡線にいるときこそ
    # 撃ち返すべきで、抑制してよいのは誘導弾が実際に飛来しているとき(MWS)だけ。
    check(a["target"] == 2, f"離脱機動中でも、撃てるなら撃つ {a}")
    pol = fresh()
    a = act(pol, make_obs(idx=1, x=-100.0, escorted=(0.0, 60.0, 2, 0.10),
                          minRNormE=0.10, worstAz=0.0, threatAz=0.0), "f1")
    check(a["target"] == 0, f"誘導弾が飛来しているとき(MWS)だけは撃たない {a}")

    print("― クランク: 「実際に発射した」ときだけ発動する ―")
    # 敵が射程内にいる間は射撃要求が毎ステップ出続けるので、要求を起点にすると
    # 交戦中ずっとクランクしたままになる(実測で18〜23ステップ連続していた)。
    # 発射は残弾数の減少で検出する。
    pol = fresh(crankDeg=50.0, crankSteps=3)
    for _ in range(3):
        a = act(pol, make_obs(idx=1, x=-100.0, y=0.0, escorted=(0.0, 60.0, 2),
                              remMsls=8.0), "f1")
    check(a["target"] == 2 and same_az(a["az"], 0.0),
          f"射撃要求を出し続けても、残弾が減らなければクランクしない {a}")
    a = act(pol, make_obs(idx=1, x=-100.0, y=0.0, escorted=(0.0, 60.0, 2),
                          remMsls=7.0), "f1")   # 残弾が減った = 発射した
    check(abs(a["az"]) >= 30.0, f"発射した直後はクランクする {a}")
    for _ in range(4):
        a = act(pol, make_obs(idx=1, x=-100.0, y=0.0, remMsls=7.0), "f1")
    check(same_az(a["az"], 0.0), f"クランク終了後は前進方向に戻る {a}")

    print("― 蛇行: 平時も直線飛行を避ける ―")
    pol = rb.RoleBasedPolicy({"weaveDeg": 20.0, "weavePeriod": 2})
    azs = [act(pol, make_obs(idx=1, x=-100.0, y=0.0), "f1")["az"] for _ in range(8)]
    check(len(set(azs)) > 1, f"進路が振れている {azs}")

    print("― 前進: 護衛対象機が見えなくても周回域(x=+100km)へ向かう ―")
    # 敵護衛対象機は x≈+120km を周回しており、レーダ実効距離(約60km)では自陣側から
    # 見えない。「見えたら狙う」設計では永遠に狙えないので、見えなくても前進する。
    pol = fresh()
    a = act(pol, make_obs(idx=1, x=-100.0, y=0.0), "f1")
    check(same_az(a["az"], 0.0), f"正面にいるときは真っ直ぐ前進 {a}")
    pol = fresh()
    a = act(pol, make_obs(idx=1, x=-100.0, y=100.0), "f1")
    check(a["az"] < 0.0, f"横にずれていたら中央へ寄せながら前進 {a}")
    pol = fresh()
    a = act(pol, make_obs(idx=1, x=-100.0, y=-100.0), "f1")
    check(a["az"] > 0.0, f"逆側も同様 {a}")
    # 敵戦闘機が見えていても、護衛対象機が未探知なら前進を優先する（撃ちはする）
    pol = fresh()
    a = act(pol, make_obs(idx=1, x=-100.0, y=0.0, enemy=(150.0, 50.0, 1)), "f1")
    # 射撃した直後なのでクランク(進路を50度振る)が乗る。厳密な方位ではなく
    # 「後方の敵(150度)に向き直っていない」「前進成分がある」ことで判定する。
    check(is_forward(a["az"]) and angle_between(a["az"], 150.0) > 90.0 and a["target"] == 1,
          f"後方の敵に向き直らず、前進しながら撃つ {a}")

    print("― 前進速度は指定できる（撃たれやすさの検証用） ―")
    # 正面から高速で接近する目標は射手にとって最も射程が伸びるため、最大速度で
    # 真っ直ぐ向かうと「撃たれやすさ」が最大になる疑いがある。掃引で検証する。
    for ci, expected in ((-1, 2), (1, 1), (0, 0)):
        pol = fresh(cruiseSpeedIndex=ci)
        a = act(pol, make_obs(idx=1, x=-100.0, y=0.0), "f1")
        check(a["speed"] == expected, f"cruiseSpeedIndex={ci} → speed index {a['speed']}")
    # 離脱時は指定によらず最大速度
    pol = fresh(cruiseSpeedIndex=0)
    a = act(pol, make_obs(idx=1, x=-100.0, threatAz=45.0), "f1")
    check(a["speed"] == 2, f"離脱時は指定によらず全速 {a}")

    print("― 散開: 機体番号ごとに横方向へ展開する ―")
    # 実測で4機が幅10km以内に密集し、同じ脅威に同時にさらされて12秒でまとめて
    # 撃墜されていた。spreadKm=30 なら -45/-15/+15/+45km に展開する。
    azs = []
    for i in (1, 2, 3, 4):
        pol = fresh(numAttackers=4, spreadKm=30.0)
        azs.append(act(pol, make_obs(idx=i, x=-100.0, y=0.0), f"f{i}")["az"])
    check(azs[0] < azs[1] <= azs[2] < azs[3],
          f"1号機は左、4号機は右へ向かう {azs}")
    check(len(set(azs)) >= 3, f"進路が機体ごとに分かれている {azs}")

    print("― 回避: 真後ろではなく横へ抜ける（前進を捨てない） ―")
    # turnTable は30度刻みなので、狙った角度ちょうどには行かない。
    # 「脅威に対して概ね直角」かつ「前進成分がある」ことで判定する。
    for thr in (45.0, -45.0, 20.0, -20.0):
        pol = fresh()
        a = act(pol, make_obs(idx=1, threatAz=thr), "f1")
        ang = angle_between(a["az"], thr)
        check(60.0 <= ang <= 120.0 and is_forward(a["az"]),
              f"脅威{thr:+.0f}° → {a['az']:+.0f}° (脅威との角度{ang:.0f}°, 前進成分あり)")
    pol = fresh()
    a = act(pol, make_obs(idx=1, threatAz=180.0), "f1")
    check(abs(a["az"]) == 90.0 and not same_az(a["az"], 180.0),
          f"真後ろからの脅威 → 横へ抜ける(後退しない) {a}")

    print("― 被弾警報: 撃たず、高度を一段下げる ―")
    for i in (1, 4):
        pol = fresh()
        a = act(pol, make_obs(idx=i, escorted=(0.0, 20.0, 2), enemy=(0.0, 20.0, 1),
                              threatAz=45.0), f"f{i}")
        check(a["alt"] == 1 and a["target"] == 0,
              f"{i}号機: 高度index=1(6000m)へ降下し、撃たない {a}")

    print("― 場外対策は最優先 ―")
    pol = fresh()
    a = act(pol, make_obs(idx=1, y=140.0, marginSide=10.0, escorted=(0.0, 20.0, 2)), "f1")
    check(same_az(a["az"], -60.0), f"横に出過ぎ → 中央側へ {a}")
    pol = fresh()
    a = act(pol, make_obs(idx=1, marginFront=10.0, escorted=(0.0, 20.0, 2)), "f1")
    check(abs(a["az"]) == 90.0, f"前方に出過ぎ → 横に流す {a}")
    pol = fresh()
    a = act(pol, make_obs(idx=1, marginBack=10.0), "f1")
    check(same_az(a["az"], 0.0), f"後方に下がり過ぎ → 敵陣方向へ {a}")
    pol = fresh()
    a = act(pol, make_obs(idx=1, y=140.0, marginSide=10.0, threatAz=0.0), "f1")
    check(same_az(a["az"], -60.0), f"被弾警報中でも場外対策が優先される {a}")

    print("― ディフェンダーの位置取り ―")
    pol = fresh()
    check(same_az(act(pol, make_obs(idx=4, x=0.0), "f4")["az"], 180.0),
          "持ち場(-60km)より前なら下がる")
    pol = fresh()
    check(same_az(act(pol, make_obs(idx=4, x=-100.0), "f4")["az"], 0.0),
          "持ち場より後ろなら前へ")

    print("― 機体ごとに状態が独立していること ―")
    pol = fresh(crankDeg=50.0, crankSteps=3)
    act(pol, make_obs(idx=1, escorted=(0.0, 60.0, 2)), "f1")      # f1 だけ射撃
    a = act(pol, make_obs(idx=2, x=-100.0, y=0.0), "f2")
    check(same_az(a["az"], 0.0), f"f1 のクランクが f2 に漏れていない {a}")

    print("― numAttackers の掃引が効くこと（狙う優先順位が変わる） ―")
    for na in (0, 2, 4):
        p = fresh(numAttackers=na)
        # 護衛対象機と敵戦闘機の両方が射程内。アタッカーは護衛(2)、ディフェンダーは敵機(1)
        roles = "".join(
            "A" if act(p, make_obs(idx=i, escorted=(0.0, 60.0, 2), enemy=(0.0, 50.0, 1)),
                       f"n{na}f{i}")["target"] == 2 else "D"
            for i in (1, 2, 3, 4))
        check(roles.count("A") == na, f"numAttackers={na} → {roles}")

    print()
    if FAILURES:
        print(f"NG: {len(FAILURES)} 件失敗")
        return 1
    print("全て通過")
    return 0


if __name__ == "__main__":
    sys.exit(main())
