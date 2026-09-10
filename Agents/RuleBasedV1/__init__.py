"""RuleBasedV1: 提出フォーマットの実体 (S方式)

戦術の判断はこのファイルの RoleBasedPolicy にある。判断に使える情報と実行できる行動の
定義は agent.py 側（教材 §4 の「どちらのファイルを変更するか」に従った分担）。

## 初版(2026-09-10)の失敗と、そこからの設計変更

初版は「得点が動くのは敵護衛対象機の撃破だけだから、敵戦闘機は無視して護衛対象機だけ狙う」
という設計だった。BenchMark に 500戦で3勝482敗15分、自軍生存は平均0.1〜0.3機（5機中）。
1試合のログを追ったところ、次のことが分かった。

- 高度9kmを保ったまま **12秒間で3機が連続撃墜**（墜落ではない）
- その直前まで **被弾警報は0**。撃たれたことに気づかないまま落ちている
- 射撃要求は **405ステップ中15回(3.7%)** しか出していない

つまり BVR(視程外)から一方的に撃たれて全滅していた。以下3点を直した。

1. **射程のしきい値を大きくする。** 初版は護衛対象機40km/戦闘機60kmだったが、教材が
   「しきい値は大きめにして `isLaunchableAt` の判定に任せる。小さすぎると近づく前に
   撃墜されて一発も撃てない(30kmでは射撃要求が0回だった)」と明記していた罠をそのまま
   踏んでいた。80km にして機体側の判定に委ねる。
2. **役割で「撃たない」を作らない。** 初版のアタッカーは護衛対象機以外を撃たなかったため、
   道中の敵戦闘機に一方的に撃たれ続けた。撃ち返すこと自体が相手を回避行動に追い込む
   防御になる。役割は「何を優先して狙うか」と「どこに位置取るか」だけに留め、
   **どの役割でも撃てるものは撃つ**。
3. **警報を待たずに機動する。** 警報が出てから避けるのでは遅い(実測で警報0のまま全滅)。
   撃った直後は進路を大きく振り(クランク)、平時も一定周期で蛇行して直線飛行を避ける。

役割の配分(numAttackers)は args.json から変えられるが、初版の掃引では 0〜4 のどれでも
平均スコアが 0.234〜0.276 でほとんど動かなかった。まず上記3点で生存できるようになって
から改めて掃引する。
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
    """射撃判断と進路判断を分けて決める。

    優先順位:
        1. 場外対策(進路を上書き。範囲外は0.01点/km/秒の独立ペナルティで得点相殺不可、
           10km×100秒の逸脱で失格になり、生き残っていても負ける)
        2. 被弾警報が出ていれば回避(背を向けて降下。降下は旋回速度を稼ぐため)
        3. それ以外は役割に応じた進路 + クランク/蛇行

    射撃は進路とは独立に毎ステップ判断する。実際に撃てるかどうかは agent.py の
    `deploy` が `parent.isLaunchableAt()` で機体に判定させるので、ここでは
    「撃ちたい対象」を広めに指定してよい。

    Policy インスタンスは4機で共有されるため、機体ごとの状態は agentFullName で引く。
    """

    def __init__(self, args={}):
        super().__init__()
        args = args if args is not None else {}

        # --- 役割の配分。「何を優先して狙うか」と「どこに位置取るか」だけを決める ---
        self.numAttackers = int(args.get("numAttackers", 3))

        # --- 射撃のしきい値[km] ---
        # 教材の指示どおり大きめにして isLaunchableAt に任せる。小さくすると
        # 近づく前に撃墜されて一発も撃てない(初版の失敗)。
        self.fireRangeEscortedKm = float(args.get("fireRangeEscortedKm", 80.0))
        self.fireRangeFighterKm = float(args.get("fireRangeFighterKm", 80.0))

        # --- 場外マージン[km] ---
        self.marginKm = float(args.get("marginKm", 30.0))

        # --- ディフェンダーの持ち場。自陣側(負)の敵陣方向座標[km] ---
        self.defendLineKm = float(args.get("defendLineKm", -60.0))
        self.interceptKm = float(args.get("interceptKm", 80.0))

        # --- クランク: 撃った直後に進路を大きく振って被弾を避ける ---
        # 誘導弾を撃った後まっすぐ飛び続けると、相手の誘導弾に正面から入る。
        self.crankDeg = float(args.get("crankDeg", 50.0))
        self.crankSteps = int(args.get("crankSteps", 6))

        # --- 蛇行: 平時も直線飛行を避ける ---
        self.weaveDeg = float(args.get("weaveDeg", 20.0))
        self.weavePeriod = int(args.get("weavePeriod", 8))

        # --- 高度(altTable の index) ---
        self.cruiseAltIndex = int(args.get("cruiseAltIndex", 2))
        self.evadeAltIndex = int(args.get("evadeAltIndex", 0))

        # --- 機体ごとの状態(agentFullName で引く) ---
        self._sinceFire = {}   # 最後に射撃要求を出してからのステップ数
        self._tick = {}        # 蛇行の位相に使うステップ数
        self._crankSign = {}   # クランクの向き(左右)

    def step(self, observation, reward, done, info,
             agentFullName, observation_space, action_space):
        own = np.asarray(observation["own"], dtype=np.float64)
        escorted = np.asarray(observation["escorted"], dtype=np.float64)
        enemy = np.asarray(observation["enemy"], dtype=np.float64)
        threat = np.asarray(observation["threat"], dtype=np.float64)

        numTurn = int(action_space["turn"].n)
        numSpeed = int(action_space["speed"].n)
        numAlt = int(action_space["alt"].n)

        tick = self._tick.get(agentFullName, 0) + 1
        self._tick[agentFullName] = tick
        sinceFire = self._sinceFire.get(agentFullName, 10 ** 6)

        isAttacker = int(own[8]) <= self.numAttackers

        # ------------------------------------------------------------------
        # 1) 射撃判断（進路とは独立に決める）
        # ------------------------------------------------------------------
        targetIndex = 0
        if threat[0] < 0.5:
            # 回避中は撃たない(回避機動と射撃姿勢が両立しないため)
            cands = []
            if isAttacker:
                # アタッカーは護衛対象機を優先。撃てなければ敵戦闘機を撃つ。
                if escorted[0] > 0.5 and escorted[2] <= self.fireRangeEscortedKm:
                    cands.append(int(escorted[4]))
                if enemy[0] > 0.5 and enemy[2] <= self.fireRangeFighterKm:
                    cands.append(int(enemy[4]))
            else:
                # ディフェンダーは近づいてくる敵戦闘機を優先
                if enemy[0] > 0.5 and enemy[2] <= self.fireRangeFighterKm:
                    cands.append(int(enemy[4]))
                if escorted[0] > 0.5 and escorted[2] <= self.fireRangeEscortedKm:
                    cands.append(int(escorted[4]))
            for c in cands:
                if c > 0:
                    targetIndex = c
                    break

        if targetIndex > 0:
            self._sinceFire[agentFullName] = 0
            self._crankSign[agentFullName] = 1.0 if own[1] < 0.0 else -1.0
            sinceFire = 0
        else:
            self._sinceFire[agentFullName] = min(sinceFire + 1, 10 ** 6)

        # ------------------------------------------------------------------
        # 2) 進路判断
        # ------------------------------------------------------------------
        speedIndex = numSpeed // 2
        altIndex = min(self.cruiseAltIndex, numAlt - 1)

        if threat[0] > 0.5:
            # 被弾警報: 背を向けて降下し、全速で振り切る
            desiredAz = threat[1] + 180.0
            speedIndex = numSpeed - 1
            altIndex = min(self.evadeAltIndex, numAlt - 1)

        else:
            if isAttacker:
                if escorted[0] > 0.5:
                    desiredAz = escorted[1]
                elif enemy[0] > 0.5:
                    desiredAz = enemy[1]
                else:
                    desiredAz = 0.0     # まだ何も見えていない: 敵陣方向へ
            else:
                if enemy[0] > 0.5 and enemy[2] <= self.interceptKm:
                    desiredAz = enemy[1]
                else:
                    desiredAz = 180.0 if own[0] > self.defendLineKm else 0.0

            if sinceFire < self.crankSteps:
                # クランク: 撃った直後は進路を大きく振る。まっすぐ飛び続けると
                # 相手の誘導弾に正面から入るため。
                desiredAz += self.crankDeg * self._crankSign.get(agentFullName, 1.0)
                speedIndex = numSpeed - 1
            elif self.weaveDeg > 0.0 and self.weavePeriod > 0:
                # 蛇行: 平時も直線飛行を避ける。警報が出てから避けるのでは遅い。
                phase = 1.0 if (tick // self.weavePeriod) % 2 == 0 else -1.0
                desiredAz += self.weaveDeg * phase

        # ------------------------------------------------------------------
        # 3) 場外対策（最優先。上で決めた方位を上書きする）
        # ------------------------------------------------------------------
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
