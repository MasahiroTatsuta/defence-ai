"""RuleBasedV1: 敵護衛対象機の撃破に特化したルールベースAgent (S方式)

設計の根拠は docs/rulebased_v1_design.md と docs/decision_log.md(2026-09-10)を参照。
要点は「得点が動くのは敵の護衛対象機(Escorted)を落とすときだけで、戦闘機を何機
落としても0点かつ試合も終わらない」こと(r8_contest_models/config/factory/ruler.json)。

このファイルの責務は「Policy が判断に使える情報(Observation)」と
「Policy が選べる行動(action_space)」を定義すること。戦術そのものは __init__.py 側にある。

tutorial/SimpleAgent を土台にしているが、以下を追加している。

    - 敵護衛対象機の推定 (Track3D は pos と vel しか公開しないため幾何的に推定する)
    - 高度の指令 (回避時に降下して旋回速度を稼ぐため。セミナー スライド9)
    - 自機の編隊内番号 (S方式では機体間で通信できないため、役割は番号から決める)
    - 残弾数と経過時間

【重要】commands は control で出すこと。基底クラスの Agent::control() が毎tick
commands をリセットするため、deploy だけで書くと機体が指令を読めずエラーになる。
"""

import re

import numpy as np
from math import atan2, cos, sin, sqrt, degrees, radians
from gymnasium import spaces

from ASRCAISim1.core import (  # type: ignore
    SingleAssetAgent,
    MotionState,
    Track3D,
    Track2D,
    AltitudeKeeper,
    getValueFromJsonKRD,
)
from BasicAgentUtility.util import (  # type: ignore
    TeamOrigin,
    sortTrack3DByDistance,
    calcRNorm,   # 自分→相手の正規化射程 (RTail=0, RHead=1)
    calcRNormE,  # 相手→自分の正規化射程
)


class RuleBasedV1Agent(SingleAssetAgent):
    """敵護衛対象機を最優先の標的として扱うルールベースAgent。"""

    # ------------------------------------------------------------------
    # 1) initialize : modelConfig から設定を読む
    # ------------------------------------------------------------------
    def initialize(self):
        super().initialize()
        self.own = self.getTeam()
        mc = self.modelConfig

        # --- 行動の選択肢 ---
        self.turnTable = np.array(
            getValueFromJsonKRD(mc, "turnTable", self.randomGen,
                                [-180.0, -150.0, -120.0, -90.0, -60.0, -30.0,
                                 0.0, 30.0, 60.0, 90.0, 120.0, 150.0]),
            dtype=np.float64)
        self.speedTable = np.array(
            getValueFromJsonKRD(mc, "speedTable", self.randomGen, [220.0, 280.0, 340.0]),
            dtype=np.float64)
        # 目標高度[m]の選択肢。SimpleAgent には無い次元で、回避時の降下に使う。
        self.altTable = np.array(
            getValueFromJsonKRD(mc, "altTable", self.randomGen,
                                [3000.0, 6000.0, 9000.0, 12000.0]),
            dtype=np.float64)
        self.maxEnemyNum = int(getValueFromJsonKRD(mc, "maxEnemyNum", self.randomGen, 5))

        # --- 飛行の制限 ---
        self.altMin = getValueFromJsonKRD(mc, "altMin", self.randomGen, 2000.0)
        self.altMax = getValueFromJsonKRD(mc, "altMax", self.randomGen, 15000.0)
        self.maxSimulShot = int(getValueFromJsonKRD(mc, "maxSimulShot", self.randomGen, 2))
        self.altitudeKeeper = AltitudeKeeper(mc().get("altitudeKeeper", {}))

        # --- 護衛対象機の推定 ---
        # 陣営座標系(+x が敵陣方向、原点が戦域中心)での実際の配置は以下(2026-09-11に
        # 対戦ログの実測値と fight.py の initial_states を突き合わせて確定):
        #   自軍戦闘機   : x≈-100km      敵戦闘機   : x≈+100km
        #   自軍護衛対象機: x≈-120km      敵護衛対象機: x≈+120km (y は -100..+100km を周回)
        # 護衛対象機は速度250前後で一定(maximum_speed のランダム化は 0.9〜1.1倍のみ)。
        self.escortedSpeed = getValueFromJsonKRD(mc, "escortedSpeed", self.randomGen, 250.0)
        self.escortedSpeedTol = getValueFromJsonKRD(mc, "escortedSpeedTol", self.randomGen, 100.0)
        self.wSpeed = getValueFromJsonKRD(mc, "wSpeed", self.randomGen, 30.0)
        # 護衛対象機と認めるための最低の深さ[km]。これを入れないと、単に「今見えている
        # 中でいちばん奥の敵戦闘機」を護衛対象機と誤認する(2026-09-11の軌跡図で判明。
        # x=0〜+30km の敵戦闘機を護衛対象機と推定していた)。
        self.escortedMinXKm = getValueFromJsonKRD(mc, "escortedMinXKm", self.randomGen, 60.0)

        # --- 受け渡し用 ---
        self.lastTrackInfo = []
        self.dstDir = np.array([1.0, 0.0, 0.0])
        self.dstV = float(self.speedTable[len(self.speedTable) // 2])
        self.dstAlt = float(self.altTable[len(self.altTable) // 2])
        self.launchFlag = False
        self.target = Track3D()

    # ------------------------------------------------------------------
    # 2) validate : 他の登場物に依存する初期化
    # ------------------------------------------------------------------
    def validate(self):
        rulerObs = self.manager.getRuler()().observables()
        self.dOut = rulerObs["dOut"]
        self.dLine = rulerObs["dLine"]
        self.maxTime = float(rulerObs.get("maxTime", 1800.0))
        self.teamOrigin = TeamOrigin(self.own == rulerObs["eastSider"], self.dLine)
        self.dstDir = self.teamOrigin.relBtoP(np.array([1.0, 0.0, 0.0]))

        # 編隊内での自機の番号(1始まり)。S方式では機体間で直接通信できないため、
        # 役割分担はこの番号から決定論的に決める(判断自体は __init__.py の Policy 側)。
        # parent の full name は "Red/RedF1" のような形なので末尾の数字を拾う。
        m = re.search(r"(\d+)\s*$", self.parent.getFullName())
        self.myIndex = int(m.group(1)) if m else 1

    # ------------------------------------------------------------------
    # 3) makeObs : observables -> Observation
    # ------------------------------------------------------------------
    def makeObs(self):
        parent = self.parent

        own = np.zeros([13], dtype=np.float32)
        escorted = np.zeros([6], dtype=np.float32)
        enemy = np.zeros([6], dtype=np.float32)
        threat = np.zeros([2], dtype=np.float32)
        self.lastTrackInfo = []

        # 撃墜されていても番号と経過時間は返す(Policy 側の分岐を単純にするため)
        own[8] = float(self.myIndex)
        own[10] = float(self.manager.getElapsedTime()) / max(self.maxTime, 1.0)
        own[11] = 1.0e3   # 相手の包絡線での正規化距離の最小値(小さいほど危険)。未探知なら大きな値

        if not parent.isAlive():
            return {"own": own, "escorted": escorted, "enemy": enemy, "threat": threat}

        # --- 自機 ---
        myMotion = MotionState(parent.observables["motion"]).transformTo(self.getLocalCRS())
        pos = self.teamOrigin.relPtoB(myMotion.pos())
        vel = self.teamOrigin.relPtoB(myMotion.vel())
        V = float(np.linalg.norm(vel))
        own[0] = pos[0] / 1000.0     # 敵陣方向の位置[km]
        own[1] = pos[1] / 1000.0     # 横方向の位置[km]
        own[2] = -pos[2] / 1000.0    # 高度[km]
        own[3] = V
        own[4] = degrees(atan2(vel[1], vel[0])) if V > 1e-5 else 0.0
        own[5] = (self.dOut - abs(pos[1])) / 1000.0   # 横方向の場外までの余裕[km]
        own[6] = (self.dLine - pos[0]) / 1000.0       # 前方の余裕[km]
        own[7] = (self.dLine + pos[0]) / 1000.0       # 後方の余裕[km]
        own[9] = float(self._countRemainingMissiles())

        # --- 彼機の航跡(味方全機ぶんがマージされている) ---
        self.lastTrackInfo = [
            Track3D(t).transformTo(self.getLocalCRS())
            for t in parent.observables.at_p("/sensor/track")
        ]
        sortTrack3DByDistance(self.lastTrackInfo, [myMotion], True)

        # --- 誘導弾の射程包絡線 ---
        # BenchMark(BasicAACRuleBasedAgent01)は、距離ではなく「RTailを0・RHeadを1として
        # 正規化した距離」で射撃と離脱を判断している(kShoot=0.25, kBreak=0.15)。
        # 平坦な距離しきい値では、ほぼ常に最大射程で撃ち(当たらない)、相手の射程に
        # 真っ直ぐ入ってしまう(撃たれる)。この2つの数値が交換比を決める。
        rNorms = [self._rNorm(myMotion, t) for t in self.lastTrackInfo]
        rNormEs = [self._rNormE(myMotion, t) for t in self.lastTrackInfo]

        # 最も切迫している相手(相手の包絡線に最も深く入っている相手)
        if rNormEs:
            worst = min(range(len(rNormEs)), key=lambda i: rNormEs[i])
            own[11] = rNormEs[worst]
            own[12] = self._relativeState(self.lastTrackInfo[worst], pos)[1]  # その方位[deg]

        # --- 護衛対象機の推定 ---
        escortedIdx = self._estimateEscorted(pos)
        if escortedIdx >= 0:
            escorted[:4] = self._relativeState(self.lastTrackInfo[escortedIdx], pos)
            # action["target"] にそのまま渡せる値(0=撃たない なので +1 する)
            escorted[4] = float(escortedIdx + 1)
            escorted[5] = rNorms[escortedIdx]

        # --- 最寄りの彼機(護衛対象機と推定したものは除く) ---
        for i, track in enumerate(self.lastTrackInfo):
            if i == escortedIdx:
                continue
            enemy[:4] = self._relativeState(track, pos)
            enemy[4] = float(i + 1)
            enemy[5] = rNorms[i]
            break

        # --- 被弾警報 ---
        if parent.observables.contains_p("/sensor/mws/track"):
            for mObs in parent.observables.at_p("/sensor/mws/track"):
                mwsTrack = Track2D(mObs).transformTo(self.getLocalCRS())
                d = self.teamOrigin.relPtoB(mwsTrack.dir())
                threat[0] = 1.0
                threat[1] = degrees(atan2(d[1], d[0]))
                break

        return {"own": own, "escorted": escorted, "enemy": enemy, "threat": threat}

    # ------------------------------------------------------------------
    # 4) observation_space / 5) action_space
    # ------------------------------------------------------------------
    def observation_space(self):
        low = np.finfo(np.float32).min
        high = np.finfo(np.float32).max
        return spaces.Dict({  # type: ignore
            # [0]敵陣方向位置km [1]横方向位置km [2]高度km [3]速さ [4]進行方位deg
            # [5]横の余裕km [6]前方の余裕km [7]後方の余裕km [8]編隊内番号 [9]残弾 [10]経過時間比
            # [11]相手の包絡線での正規化距離の最小値(小さいほど危険) [12]その相手の方位deg
            "own": spaces.Box(low, high, shape=[13], dtype=np.float32),
            # [0]推定できたか [1]方位deg [2]水平距離km [3]高度km [4]targetとして指定する値
            # [5]自分→相手の正規化射程(RTail=0, RHead=1。小さいほど当たりやすい)
            "escorted": spaces.Box(low, high, shape=[6], dtype=np.float32),
            "enemy": spaces.Box(low, high, shape=[6], dtype=np.float32),
            # [0]被弾警報の有無 [1]誘導弾が居る方位deg
            "threat": spaces.Box(low, high, shape=[2], dtype=np.float32),
        })

    def action_space(self):
        return spaces.Dict({  # type: ignore
            "turn": spaces.Discrete(len(self.turnTable)),
            "speed": spaces.Discrete(len(self.speedTable)),
            "alt": spaces.Discrete(len(self.altTable)),
            "target": spaces.Discrete(1 + self.maxEnemyNum),
        })

    # ------------------------------------------------------------------
    # 6) deploy : action を解釈する(1 step ごと)。commands はここでは書かない。
    # ------------------------------------------------------------------
    def deploy(self, action):
        parent = self.parent
        if not parent.isAlive():
            return

        az = radians(float(self.turnTable[int(action["turn"])]))
        self.dstDir = self.teamOrigin.relBtoP(np.array([cos(az), sin(az), 0.0]))
        self.dstV = float(self.speedTable[int(action["speed"])])
        self.dstAlt = float(self.altTable[int(action["alt"])])

        self.launchFlag = False
        self.target = Track3D()
        tIdx = int(action["target"]) - 1
        if 0 <= tIdx < len(self.lastTrackInfo):
            candidate = self.lastTrackInfo[tIdx]
            if parent.isLaunchableAt(candidate) and self._countFlyingMissiles() < self.maxSimulShot:
                self.launchFlag = True
                self.target = candidate

    # ------------------------------------------------------------------
    # 7) control : commands を出す(1 tick ごと)
    # ------------------------------------------------------------------
    def control(self):
        parent = self.parent
        if not parent.isAlive():
            return

        myMotion = MotionState(parent.observables["motion"]).transformTo(self.getLocalCRS())

        dstDir = np.array(self.dstDir, dtype=np.float64)
        n = sqrt(dstDir[0] * dstDir[0] + dstDir[1] * dstDir[1])
        if n < 1e-8:
            dstDir = self.teamOrigin.relBtoP(np.array([1.0, 0.0, 0.0]))
            n = sqrt(dstDir[0] * dstDir[0] + dstDir[1] * dstDir[1])

        # SimpleAgent は altMin/altMax で挟むだけだが、ここでは Policy が選んだ
        # 目標高度へ向かうピッチ角を作る(回避時に降下して旋回速度を稼ぐため)。
        dstAlt = min(max(self.dstAlt, self.altMin), self.altMax)
        cmd = self.altitudeKeeper(myMotion, dstDir, dstAlt)
        dstPitch = atan2(-cmd[2], sqrt(cmd[0] * cmd[0] + cmd[1] * cmd[1]))
        cs = cos(dstPitch)
        sn = sin(dstPitch)
        dstDir = np.array([dstDir[0] / n * cs, dstDir[1] / n * cs, -sn])

        originalMyMotion = MotionState(parent.observables["motion"])
        self.commands[parent.getFullName()] = {
            "motion": {
                "dstDir": originalMyMotion.dirAtoP(dstDir, myMotion.pos(), self.getLocalCRS()),
                "dstV": self.dstV,
            },
            "weapon": {
                "launch": self.launchFlag,
                "target": self.target.to_json(),
            },
        }
        # 立てたままにすると毎tick射撃要求が出続ける
        self.launchFlag = False

    # ------------------------------------------------------------------
    # 補助関数
    # ------------------------------------------------------------------
    def _relativeState(self, track, myPos):
        """航跡の相対状態 [探知フラグ, 方位deg, 水平距離km, 高度km] を返す。"""
        tPos = self.teamOrigin.relPtoB(track.pos())
        rel = tPos - myPos
        return np.array([
            1.0,
            degrees(atan2(rel[1], rel[0])),
            float(np.linalg.norm(rel[:2])) / 1000.0,
            -tPos[2] / 1000.0,
        ], dtype=np.float32)

    def _estimateEscorted(self, myPos):
        """護衛対象機と思われる航跡の index を返す。推定できなければ -1。

        Track3D は pos と vel しか公開しないので機種は分からない。幾何的に推定する。

        **必須条件: 敵陣方向に escortedMinXKm(既定60km)より深いこと。**
        初版はこの条件が無く、単に「今見えている中でいちばん奥の航跡」を選んでいたため、
        目の前の敵戦闘機を護衛対象機と誤認していた(2026-09-11の軌跡図で判明)。
        敵護衛対象機は x≈+120km を周回しており、そこまで前進しなければ探知範囲
        (今年は実効約60km)に入らない。条件を満たす航跡が無ければ「見えていない」と返す。

        条件を満たすものが複数あれば、速さが escortedSpeed(既定250)に近いものを選ぶ。
        推定が当たっているかは Observation に残るので対戦ログから検証できる。
        """
        best, bestScore = -1, -1e18
        for i, track in enumerate(self.lastTrackInfo):
            tPos = self.teamOrigin.relPtoB(track.pos())
            if tPos[0] / 1000.0 < self.escortedMinXKm:
                continue
            tVel = self.teamOrigin.relPtoB(track.vel())
            speed = float(np.linalg.norm(tVel))
            speedFit = max(0.0, 1.0 - abs(speed - self.escortedSpeed) / max(self.escortedSpeedTol, 1e-6))
            score = self.wSpeed * speedFit
            if score > bestScore:
                best, bestScore = i, score
        return best

    def _rNorm(self, myMotion, track):
        """自分がその航跡を撃つときの正規化射程。RTail=0, RHead=1。小さいほど有利。"""
        try:
            return float(calcRNorm(self.parent, myMotion, track, False))
        except Exception:
            return 1.0e3

    def _rNormE(self, myMotion, track):
        """その航跡が自分を撃つときの正規化射程。小さいほど危険。"""
        try:
            return float(calcRNormE(self.parent, myMotion, track, False))
        except Exception:
            return 1.0e3

    def _countFlyingMissiles(self):
        """自機が発射済みでまだ飛翔中の誘導弾の数。"""
        count = 0
        if self.parent.observables.contains_p("/weapon/missiles"):
            for msl in self.parent.observables.at_p("/weapon/missiles"):
                if msl.at("isAlive")() and msl.at("hasLaunched")():
                    count += 1
        return count

    def _countRemainingMissiles(self):
        """まだ発射していない誘導弾の数。

        `/weapon/missiles` を走査して `hasLaunched` を見る書き方は
        `KeyError: 'hasLaunched'` で落ちる。SimpleAgent の `_countFlyingMissiles` が
        `msl.at("isAlive")() and msl.at("hasLaunched")()` と書けているのは短絡評価の
        おかげで、isAlive が False の誘導弾には hasLaunched キー自体が存在しない。

        残弾数には専用のキーがあるのでそちらを使う
        (r8_contest_sample/R8ContestPyAgentSample01.py:1467 と同じ)。
        """
        if self.parent.observables.contains_p("/weapon/remMsls"):
            return int(self.parent.observables.at_p("/weapon/remMsls")())
        return 0
