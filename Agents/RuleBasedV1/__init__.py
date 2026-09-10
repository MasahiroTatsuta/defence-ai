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

第3版の結果は 到達最前線 x=-34km（中心線 x=0 にも届かない）。軌跡図では4機が
幅10km以内に密集したまま一直線に前進し、12秒でまとめて撃墜されていた。

### 第4版(2026-09-11): 誘導弾の射程包絡線で判断する ← いまここ
BenchMark の実装（`BasicAACRuleBasedAgent01.cpp`）を読んだところ、決定的な差が
射程包絡線の扱いにあった。BenchMark は毎ステップ自分と相手の双方について
誘導弾の射程を計算し、**RTail を0・RHead を1に正規化した距離**で判断している。

1. **射撃を距離から正規化射程へ。** `calcRNorm <= shotThreshold`（BenchMark は
   `kShoot=0.25`、つまり包絡線の25%まで近づいてから撃つ）。第3版までの
   「水平距離80km以下なら撃つ」では、ほぼ常に最大射程で撃っていて当たらない
2. **相手の包絡線に入ったら離脱する。** `calcRNormE <= breakThreshold`
   （BenchMark は `kBreak=0.15`）。**被弾警報(MWS)が出るのは全ステップの3%程度しか
   なく、警報を待つ設計では間に合わない**（実測で警報0のまま全滅していた）。
   警報より先にここで気づく
3. **編隊を横に散開させる。** 機体番号ごとに y 方向へオフセット（既定30km間隔）
4. `turnTable` を30度刻みから**15度刻み**へ。30度刻みでは散開の12度程度の
   進路差が丸めで消えてしまう。`maxSimulShot` は BenchMark と同じ2に戻した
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

        # --- 射撃の判断: 正規化射程 (RTail=0, RHead=1) ---
        # 平坦な距離しきい値ではほぼ常に最大射程で撃つことになり、当たらない。
        # BenchMark は kShoot=0.25、つまり包絡線の25%まで近づいてから撃つ。
        self.shotThreshold = float(args.get("shotThreshold", 0.25))
        # 距離のしきい値は保険として残す(正規化射程が取れなかった場合の上限)。
        self.fireRangeEscortedKm = float(args.get("fireRangeEscortedKm", 80.0))
        self.fireRangeFighterKm = float(args.get("fireRangeFighterKm", 80.0))

        # --- 離脱の判断: 相手の包絡線での正規化距離 ---
        # 相手が自分を撃てる状況に深く入ったら離脱する。BenchMark は kBreak=0.15。
        # 被弾警報(MWS)が出るのは全ステップの3%程度しかなく、警報を待つ設計では
        # 間に合わない(実測で警報0のまま全滅していた)。**警報より先にここで気づく。**
        self.breakThreshold = float(args.get("breakThreshold", 0.15))

        # --- 場外マージン[km] ---
        self.marginKm = float(args.get("marginKm", 30.0))

        # --- 前進の目標地点[km]（陣営座標系）---
        # 敵護衛対象機は x≈+120km を周回しているが、レーダの実効距離は今年約60kmに
        # 半減しており、自陣側から見ることはできない。**見えなくてもそこへ向かう。**
        # x=+120 まで行くと場外マージン(dLine 150km - 120km = 30km)に引っかかるので、
        # 少し手前を目標にする。
        self.pushToXKm = float(args.get("pushToXKm", 100.0))
        self.pushToYKm = float(args.get("pushToYKm", 0.0))
        # 編隊の横方向の散開幅[km]。実測で4機が幅10km以内に密集し、同じ脅威に同時に
        # さらされてまとめて撃墜されていた。機体番号ごとに y をずらす。
        self.spreadKm = float(args.get("spreadKm", 30.0))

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

        # --- 前進時の速度(speedTable の index) ---
        # `getRmax` は射手と目標の速度を取る。正面から高速で接近する目標は射手にとって
        # 最も射程が伸びるため、最大速度で真っ直ぐ向かうと「撃たれやすさ」が最大になる
        # 疑いがある(実測で rNormE の中央値が0.11で張り付いていた)。
        # 既定は最大速度(-1 = speedTable の末尾)。掃引で検証する。
        self.cruiseSpeedIndex = int(args.get("cruiseSpeedIndex", -1))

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
        # 相手の包絡線に深く入っているか(警報より先に気づくための指標)
        minRNormE = float(own[11])
        inEnemyEnvelope = minRNormE <= self.breakThreshold
        underThreat = threat[0] > 0.5 or inEnemyEnvelope

        def shootable(o, rangeKm):
            """撃つべき相手か。正規化射程が主、距離は保険。"""
            if o[0] <= 0.5 or int(o[4]) <= 0:
                return False
            return o[5] <= self.shotThreshold and o[2] <= rangeKm

        # **射撃と離脱は独立に判断する。**
        # BenchMark も chkConditionForShoot と chkConditionForBreak を別々に評価している。
        # 第4版の初回実装では「離脱中は撃たない」としたが、相手の包絡線に入ると
        # underThreat が真になり続けるため、**1試合で射撃要求が0回**になった
        # (2026-09-11の実測。t≈190で離脱モードに入りそのまま終了)。
        # 相手の包絡線にいるときこそ撃ち返すべきで、抑制してよいのは
        # 誘導弾が実際に飛来しているとき(MWS)だけ。
        targetIndex = 0
        if threat[0] < 0.5:
            cands = []
            if isAttacker:
                # アタッカーは護衛対象機を優先。撃てなければ敵戦闘機を撃つ。
                if shootable(escorted, self.fireRangeEscortedKm):
                    cands.append(int(escorted[4]))
                if shootable(enemy, self.fireRangeFighterKm):
                    cands.append(int(enemy[4]))
            else:
                # ディフェンダーは近づいてくる敵戦闘機を優先
                if shootable(enemy, self.fireRangeFighterKm):
                    cands.append(int(enemy[4]))
                if shootable(escorted, self.fireRangeEscortedKm):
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

        if underThreat:
            # 離脱: 脅威に角度を付けて抜ける。
            # 真後ろ(180度)へ逃げると前進を捨てることになり、前線が自陣側で膠着する。
            # 左右2つの候補のうち、より前進できる方(x成分が大きい方)を選ぶ。
            # 脅威の方位は、被弾警報が出ていればその方位、出ていなければ
            # 「相手の包絡線に最も深く入っている相手」の方位を使う。
            threatAz = threat[1] if threat[0] > 0.5 else own[12]
            evadeCands = (threatAz + self.evadeOffsetDeg,
                          threatAz - self.evadeOffsetDeg)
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
                    # 機体番号ごとに y をずらし、編隊を横に散開させる。
                    targetY = self.pushToYKm + self._spreadOffset(int(own[8]))
                    desiredAz = math.degrees(math.atan2(targetY - own[1],
                                                        self.pushToXKm - own[0]))
                speedIndex = self._speedIndex(numSpeed)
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

    def _speedIndex(self, numSpeed):
        """前進時の速度。負値は末尾からの指定(-1 = 最大速度)。"""
        i = self.cruiseSpeedIndex
        if i < 0:
            i = numSpeed + i
        return max(0, min(numSpeed - 1, i))

    def _spreadOffset(self, idx):
        """編隊内番号から横方向のオフセット[km]を返す。1〜4号機を左右に散開させる。

        実測で4機が幅10km以内に密集して同じ脅威に同時にさらされ、12秒でまとめて
        撃墜されていた。spreadKm=30 なら -45/-15/+15/+45km に展開する。
        """
        return (idx - 2.5) * self.spreadKm

    def _nearestTurnIndex(self, desiredAz, numTurn):
        """turnTable の選択肢のうち desiredAz に最も近いものの index を返す。

        Policy 側は turnTable の中身を知らないので、選択肢が -180 度から等間隔に
        並んでいると仮定して逆算している(config.json の turnTable を変える場合は
        ここも見直すこと)。
        """
        az = (desiredAz + 180.0) % 360.0 - 180.0
        step = 360.0 / numTurn
        return int(round((az + 180.0) / step)) % numTurn
