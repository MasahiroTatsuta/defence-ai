"""RuleBasedV1: 提出フォーマットの実体 (S方式)

戦術の判断はこのファイルの RoleBasedPolicy にある。判断に使える情報と実行できる行動の
定義は agent.py 側（教材 §4 の「どちらのファイルを変更するか」に従った分担）。

## 実測に基づく設計の変遷

### 第1版(2026-09-10): 敵戦闘機を無視して護衛対象機だけ狙う
500戦で3勝482敗15分、平均スコア 0.258。自軍生存 0.1〜0.3機（5機中）。
ログ診断で「高度9kmを保ったまま12秒で3機が連続撃墜」「その直前まで被弾警報0」
「射撃要求は405ステップ中15回(3.7%)」と判明。BVRから一方的に撃たれて全滅していた。

### 第2版(2026-09-10): 撃てるようにした → 平均スコア 0.319 (+4.6 SE)
1. **射程を 40/60km → 80km。** 教材が「しきい値は大きめにして `isLaunchableAt` の判定に
   任せる。小さすぎると近づく前に撃墜されて一発も撃てない」と明記していた罠を踏んでいた
2. **役割で「撃たない」を作らない。** 撃ち返すこと自体が相手を回避行動に追い込む防御になる
3. **クランクと蛇行**で直線飛行を避ける

射撃数 4.1→18.3発、命中率 0.007→0.036（BenchMark同士の0.033を上回る）。
ただし勝利ゼロのままで、交換比は約6.7倍悪いままだった。

### 第3版(2026-09-11): 目的地へ前進する ← いまここ
軌跡図（`kaggle_nb/plot_match.py`）で描いたところ、**4機とも x=-100km から
x=-42〜-63km までしか進まずに全滅、中心線(x=0)すら越えていない**ことが判明した。

1. **敵護衛対象機の位置を事前知識として使う。** 陣営座標系で x≈+120km を周回している
   （対戦ログの実測と `fight.py` の `initial_states` を突き合わせて確定）。一方レーダの
   実効距離は今年約60kmに半減しており、自陣側からは**原理的に見えない**。
   第2版までは「見えたら狙う」設計だったので、永遠に狙えなかった。
   → **見えなくても x≈+100km へ前進する。**
   あわせて agent.py 側で「深さ60km以上の航跡だけを護衛対象機の候補とする」ようにした
   （それまでは目の前の敵戦闘機を護衛対象機と誤認していた）
2. **回避を「真後ろへ逃げる」から「横へ抜ける」に変更。** 180度反転は前進を完全に捨てる。
   誘導弾の方位に対して概ね直角に抜け、左右のうち前進できる側を選ぶ
3. **回避高度を 3000m → 6000m。** 下げすぎると自分の誘導弾の射程も落ちる
   （実測で3kmに長時間張り付いていた）
4. **クランクの起点を「射撃要求」から「実際の発射」に変更。** 敵が射程内にいる間は
   要求が毎ステップ出続けるため（実測で18〜23ステップ連続）、要求を起点にすると交戦中
   ずっとクランクしたままになり、前進速度が cos(50度)=64% に落ちていた。
   発射は残弾数 `own[9]` の減少で検出する。
"""

import json
import math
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

        # --- 前進の目標地点[km]（陣営座標系）---
        # 敵護衛対象機は x≈+120km を周回しているが、レーダの実効距離は今年約60kmに
        # 半減しており、自陣側から見ることはできない。**見えなくてもそこへ向かう。**
        # x=+120 まで行くと場外マージン(dLine 150km - 120km = 30km)に引っかかるので、
        # 少し手前を目標にする。
        self.pushToXKm = float(args.get("pushToXKm", 100.0))
        self.pushToYKm = float(args.get("pushToYKm", 0.0))

        # --- ディフェンダーの持ち場。自陣側(負)の敵陣方向座標[km] ---
        self.defendLineKm = float(args.get("defendLineKm", -60.0))
        self.interceptKm = float(args.get("interceptKm", 80.0))

        # --- 回避: 誘導弾に対してどれだけ角度を付けて抜けるか[deg] ---
        # 180度(真後ろへ逃げる)は前進を完全に捨てるため、交戦が始まると前線が自陣側で
        # 膠着する(2026-09-11の軌跡図で判明。中心線すら越えられていなかった)。
        # 90度前後で横に抜ければ、後退せずに回避できる。
        self.evadeOffsetDeg = float(args.get("evadeOffsetDeg", 90.0))

        # --- クランク: 撃った直後に進路を大きく振って被弾を避ける ---
        # 誘導弾を撃った後まっすぐ飛び続けると、相手の誘導弾に正面から入る。
        self.crankDeg = float(args.get("crankDeg", 50.0))
        self.crankSteps = int(args.get("crankSteps", 6))

        # --- 蛇行: 平時も直線飛行を避ける ---
        self.weaveDeg = float(args.get("weaveDeg", 20.0))
        self.weavePeriod = int(args.get("weavePeriod", 8))

        # --- 高度(altTable の index) ---
        self.cruiseAltIndex = int(args.get("cruiseAltIndex", 2))
        # 回避時の高度。降下は旋回速度を稼ぐためだが、下げすぎると自分の誘導弾の射程も
        # 落ちる。実測で 3000m に長時間張り付いていたため、既定を一段上げてある。
        self.evadeAltIndex = int(args.get("evadeAltIndex", 1))

        # --- 機体ごとの状態(agentFullName で引く) ---
        self._sinceFire = {}   # 最後に「実際に発射した」ときからのステップ数
        self._tick = {}        # 蛇行の位相に使うステップ数
        self._crankSign = {}   # クランクの向き(左右)
        self._remMsls = {}     # 前ステップの残弾数(発射の検出に使う)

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

        # クランクの起点は「射撃要求を出した」ではなく「実際に発射した」でなければならない。
        # 要求を出しても `isLaunchableAt` が拒否すれば発射されないうえ、敵が射程内にいる間は
        # 要求が毎ステップ出続ける。要求を起点にすると交戦中ずっとクランクしたままになり、
        # 前進速度が cos(crankDeg) 倍に落ちる（実測で射撃要求が18〜23ステップ連続していた）。
        # 発射は残弾数 own[9] の減少で検出する。
        remMsls = float(own[9])
        prevRem = self._remMsls.get(agentFullName)
        launched = prevRem is not None and remMsls < prevRem - 1e-9
        self._remMsls[agentFullName] = remMsls

        if launched:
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
            # 被弾警報: 誘導弾に角度を付けて抜ける。
            # 真後ろ(180度)へ逃げると前進を捨てることになり、前線が自陣側で膠着する。
            # 左右2つの候補のうち、より前進できる方(x成分が大きい方)を選ぶ。
            evadeCands = (threat[1] + self.evadeOffsetDeg,
                          threat[1] - self.evadeOffsetDeg)
            desiredAz = max(evadeCands, key=lambda a: math.cos(math.radians(a)))
            speedIndex = numSpeed - 1
            altIndex = min(self.evadeAltIndex, numAlt - 1)

        else:
            if isAttacker:
                if escorted[0] > 0.5:
                    # 深い位置に護衛対象機を探知した(agent.py が深さで絞っている)
                    desiredAz = escorted[1]
                else:
                    # **見えていなくても敵護衛対象機の周回域へ前進する。**
                    # レーダの実効距離(約60km)ではそこまで行かないと探知できない。
                    desiredAz = math.degrees(math.atan2(self.pushToYKm - own[1],
                                                        self.pushToXKm - own[0]))
                speedIndex = numSpeed - 1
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
