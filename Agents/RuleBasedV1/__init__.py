"""RuleBasedV1: 提出フォーマットの実体 (S方式)

戦術の判断はこのファイルの RoleBasedPolicy にある。判断に使える情報と実行できる行動の
定義は agent.py 側(教材 §4 の「どちらのファイルを変更するか」に従った分担)。

基本方針は「敵の護衛対象機を落とすことに全リソースを向け、敵戦闘機との交戦は
自軍護衛対象機を守るために必要な最小限に留める」。根拠は docs/decision_log.md の
2026-09-10「勝敗条件の解明」を参照。

役割の配分(numAttackers)は args.json から変えられる。最適値は当てずっぽうでは決められない
ため、kaggle_nb/run_sweep.py で 0〜4 を掃引して実測で決める。
"""

import json
import os

import numpy as np

from ASRCAISim1.policy import StandalonePolicy  # type: ignore


# ======================================================================
# 提出に必須の4関数
# ======================================================================

def getUserAgentClass(args={}):
    from .agent import RuleBasedV1Agent
    return RuleBasedV1Agent


def getUserAgentModelConfig(args={}):
    with open(os.path.join(os.path.dirname(__file__), "config.json"), "r") as f:
        return json.load(f)


def isUserAgentSingleAsset(args={}):
    """S方式(1機に1エージェント)。昨年の上位入賞者はほぼ分散型だった。"""
    return True


def getUserPolicy(args={}):
    return RoleBasedPolicy(args)


# ======================================================================
# Policy
# ======================================================================

class RoleBasedPolicy(StandalonePolicy):
    """編隊内番号で役割を割り振り、役割ごとに異なる戦術で動く。

    S方式では機体間で直接通信できないため、役割は observation に入っている
    編隊内番号(own[8], 1始まり)から決定論的に決める。

        番号 <= numAttackers  → アタッカー: 敵護衛対象機に向かい、近づいて撃つ
        それ以外              → ディフェンダー: 自陣側に留まり、侵入してきた敵を迎撃する

    場外対策はどの役割よりも優先する。範囲外は 0.01点/km/秒 の独立ペナルティ(得点相殺
    不可)で、10km×100秒の逸脱で失格になり、生き残っていても負けるため。
    """

    def __init__(self, args={}):
        super().__init__()
        args = args if args is not None else {}

        # --- 役割の配分。掃引して最適値を決めるので既定値に意味は持たせない ---
        self.numAttackers = int(args.get("numAttackers", 3))

        # --- 射撃のしきい値 ---
        # 護衛対象機は反撃してこないので、十分近づいてから撃った方が命中率が上がる
        # (セミナー 48:33)。戦闘機相手は引きつけすぎると先に撃たれるので別値にする。
        self.fireRangeEscortedKm = float(args.get("fireRangeEscortedKm", 40.0))
        self.fireRangeFighterKm = float(args.get("fireRangeFighterKm", 60.0))

        # --- 場外マージン[km] ---
        self.marginKm = float(args.get("marginKm", 30.0))

        # --- ディフェンダーの持ち場。自陣側(負)の敵陣方向座標[km] ---
        self.defendLineKm = float(args.get("defendLineKm", -60.0))
        # この距離[km]以内に敵が来たら迎撃に向かう
        self.interceptKm = float(args.get("interceptKm", 80.0))

        # --- アタッカーの迂回。護衛対象機へ真っ直ぐ向かわず横にずらす角度[deg] ---
        # 敵戦闘機の正面を避けて接近するため(セミナー スライド9「少し迂回しながら接近」)。
        self.detourDeg = float(args.get("detourDeg", 25.0))
        # 護衛対象機までこの距離[km]以内になったら迂回をやめて直進する
        self.detourUntilKm = float(args.get("detourUntilKm", 60.0))

        # --- 高度 ---
        self.cruiseAltIndex = int(args.get("cruiseAltIndex", 2))
        self.evadeAltIndex = int(args.get("evadeAltIndex", 0))

    def step(self, observation, reward, done, info,
             agentFullName, observation_space, action_space):
        own = np.asarray(observation["own"], dtype=np.float64)
        escorted = np.asarray(observation["escorted"], dtype=np.float64)
        enemy = np.asarray(observation["enemy"], dtype=np.float64)
        threat = np.asarray(observation["threat"], dtype=np.float64)

        numTurn = int(action_space["turn"].n)
        numSpeed = int(action_space["speed"].n)
        numAlt = int(action_space["alt"].n)

        myIndex = int(own[8])
        isAttacker = myIndex <= self.numAttackers

        # 既定値
        desiredAz = 0.0
        speedIndex = numSpeed // 2
        altIndex = min(self.cruiseAltIndex, numAlt - 1)
        targetIndex = 0

        if threat[0] > 0.5:
            # ---- 被弾警報: 何よりも優先して回避する ----
            # 誘導弾に背を向けつつ降下する。降下は旋回速度を稼ぐため
            # (セミナー スライド9「回避行動には必ず降下を入れる」)。
            desiredAz = threat[1] + 180.0
            speedIndex = numSpeed - 1
            altIndex = min(self.evadeAltIndex, numAlt - 1)

        elif isAttacker:
            # ---- アタッカー: 敵護衛対象機を狙う ----
            if escorted[0] > 0.5:
                desiredAz = escorted[1]
                # 遠いうちは横にずらして接近し、敵戦闘機の正面を避ける
                if escorted[2] > self.detourUntilKm:
                    # 戦域中央から遠い側へ回り込む(場外に寄せないため中央側へ曲げる)
                    desiredAz += self.detourDeg if own[1] < 0.0 else -self.detourDeg
                    speedIndex = numSpeed - 1
                else:
                    speedIndex = numSpeed - 1
                # 十分近ければ撃つ。反撃してこない相手なので引きつけて確実に当てる。
                if escorted[2] <= self.fireRangeEscortedKm and escorted[4] > 0.5:
                    targetIndex = int(escorted[4])
            else:
                # まだ見えていない: 敵陣方向へ前進して探す
                desiredAz = 0.0
                speedIndex = numSpeed - 1

        else:
            # ---- ディフェンダー: 自陣側で待ち構える ----
            if enemy[0] > 0.5 and enemy[2] <= self.interceptKm:
                desiredAz = enemy[1]
                speedIndex = numSpeed - 1
                if enemy[2] <= self.fireRangeFighterKm and enemy[4] > 0.5:
                    targetIndex = int(enemy[4])
            else:
                # 持ち場へ戻る。own[0] が持ち場より敵陣側なら下がる。
                desiredAz = 180.0 if own[0] > self.defendLineKm else 0.0
                speedIndex = numSpeed // 2

        # ---- 場外対策(最優先。上で決めた方位を上書きする) ----
        marginSide, marginFront, marginBack = own[5], own[6], own[7]
        if marginFront < self.marginKm:
            desiredAz = 90.0 if own[1] < 0.0 else -90.0
        elif marginBack < self.marginKm:
            desiredAz = 0.0
        if marginSide < self.marginKm:
            desiredAz = -60.0 if own[1] > 0.0 else 60.0

        return {
            "turn": self._nearestTurnIndex(desiredAz, numTurn),
            "speed": speedIndex,
            "alt": altIndex,
            "target": targetIndex,
        }

    def _nearestTurnIndex(self, desiredAz, numTurn):
        """turnTable の選択肢のうち desiredAz に最も近いものの index を返す。

        Policy 側は turnTable の中身を知らないので、選択肢が -180 度から等間隔に
        並んでいると仮定して逆算している(config.json の turnTable を変える場合は
        ここも見直すこと)。
        """
        az = (desiredAz + 180.0) % 360.0 - 180.0
        step = 360.0 / numTurn
        return int(round((az + 180.0) / step)) % numTurn
