"""Agents/RuleBasedV1 の Policy ロジックの単体テスト。

Policy は observation を見て action を返すだけの純粋な Python なので、
ASRCAISim1 を入れられないローカル環境(Intel Mac)でも検証できる。
`StandalonePolicy` だけをスタブして読み込む。

    .venv/bin/python tests/test_rulebased_v1_policy.py

Kaggle で対戦を回す前にここを通しておくこと。1回の対戦検証に数十分かかるので、
条件分岐の取り違えはローカルで潰しておく方が圧倒的に速い。
"""

import importlib.util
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
TURN_TABLE = [-180.0, -150.0, -120.0, -90.0, -60.0, -30.0,
              0.0, 30.0, 60.0, 90.0, 120.0, 150.0]


class _Discrete:
    def __init__(self, n):
        self.n = n


ACTION_SPACE = {"turn": _Discrete(len(TURN_TABLE)), "speed": _Discrete(3),
                "alt": _Discrete(4), "target": _Discrete(6)}


def make_obs(idx=1, x=0.0, y=0.0, marginSide=150.0, marginFront=150.0, marginBack=150.0,
             escorted=None, enemy=None, threatAz=None):
    """escorted / enemy は (方位deg, 距離km, targetとして指定する値) のタプル。"""
    own = np.zeros(11)
    own[0], own[1] = x, y
    own[5], own[6], own[7] = marginSide, marginFront, marginBack
    own[8] = idx
    e = np.zeros(5)
    if escorted:
        e[0] = 1.0
        e[1], e[2], e[4] = escorted
    n = np.zeros(5)
    if enemy:
        n[0] = 1.0
        n[1], n[2], n[4] = enemy
    t = np.zeros(2)
    if threatAz is not None:
        t[0] = 1.0
        t[1] = threatAz
    return {"own": own, "escorted": e, "enemy": n, "threat": t}


def act(policy, obs):
    a = policy.step(obs, 0.0, False, {}, "dummy", None, ACTION_SPACE)
    return {"az": TURN_TABLE[a["turn"]], "speed": a["speed"],
            "alt": a["alt"], "target": a["target"]}


def same_az(a, b):
    """方位の一致判定。turnTable には -180 しか無いので ±180 を同一とみなす。"""
    return abs(((a - b) + 180.0) % 360.0 - 180.0) < 1e-6


FAILURES = []


def check(cond, msg):
    print(("  OK   " if cond else "  FAIL ") + msg)
    if not cond:
        FAILURES.append(msg)


def main():
    pol = rb.RoleBasedPolicy({"numAttackers": 3})

    print("― 役割分担 (numAttackers=3) ―")
    for i in (1, 2, 3):
        a = act(pol, make_obs(idx=i, escorted=(30.0, 30.0, 2)))
        check(a["target"] == 2 and same_az(a["az"], 30.0),
              f"{i}号機はアタッカー: 護衛対象機へ向かい撃つ {a}")
    a = act(pol, make_obs(idx=4, escorted=(30.0, 30.0, 2)))
    check(a["target"] == 0, f"4号機はディフェンダー: 護衛対象機は撃たない {a}")

    print("― アタッカーの射撃距離 (既定 40km) ―")
    check(act(pol, make_obs(idx=1, escorted=(0.0, 50.0, 2)))["target"] == 0,
          "50km では撃たない")
    check(act(pol, make_obs(idx=1, escorted=(0.0, 35.0, 2)))["target"] == 2,
          "35km では撃つ")

    print("― 迂回 (既定 60km より遠ければ 25度ずらす) ―")
    a = act(pol, make_obs(idx=1, y=-10.0, escorted=(0.0, 100.0, 2)))
    check(same_az(a["az"], 30.0), f"遠距離では中央側へ迂回する {a}")
    a = act(pol, make_obs(idx=1, y=-10.0, escorted=(0.0, 50.0, 2)))
    check(same_az(a["az"], 0.0), f"近距離では直進する {a}")

    print("― 被弾警報は役割より優先 ―")
    for i in (1, 4):
        a = act(pol, make_obs(idx=i, escorted=(0.0, 20.0, 2), threatAz=0.0))
        check(same_az(a["az"], 180.0) and a["alt"] == 0 and a["target"] == 0,
              f"{i}号機: 背を向けて降下し、撃たない {a}")

    print("― 場外対策は最優先 ―")
    a = act(pol, make_obs(idx=1, y=140.0, marginSide=10.0, escorted=(0.0, 20.0, 2)))
    check(same_az(a["az"], -60.0), f"横に出過ぎ → 中央側へ {a}")
    a = act(pol, make_obs(idx=1, marginFront=10.0, escorted=(0.0, 20.0, 2)))
    check(abs(a["az"]) == 90.0, f"前方に出過ぎ → 横に流す {a}")
    a = act(pol, make_obs(idx=1, marginBack=10.0))
    check(same_az(a["az"], 0.0), f"後方に下がり過ぎ → 敵陣方向へ {a}")
    a = act(pol, make_obs(idx=1, y=140.0, marginSide=10.0, threatAz=0.0))
    check(same_az(a["az"], -60.0), f"被弾警報中でも場外対策が優先される {a}")

    print("― ディフェンダー ―")
    a = act(pol, make_obs(idx=4, x=0.0))
    check(same_az(a["az"], 180.0), f"持ち場(-60km)より前なら下がる {a}")
    a = act(pol, make_obs(idx=4, x=-100.0))
    check(same_az(a["az"], 0.0), f"持ち場より後ろなら前へ {a}")
    a = act(pol, make_obs(idx=4, x=-60.0, enemy=(45.0, 50.0, 1)))
    check(a["target"] == 1 and same_az(a["az"], 60.0), f"敵が来たら迎撃する {a}")

    print("― numAttackers の掃引が効くこと ―")
    for na in (0, 1, 2, 3, 4):
        p = rb.RoleBasedPolicy({"numAttackers": na})
        roles = "".join(
            "A" if act(p, make_obs(idx=i, escorted=(0.0, 30.0, 2)))["target"] == 2 else "D"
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
