
"""H-4の最小試作。コピーしたRuleBasedV1内で__init__.pyとして使う。"""
import math

from .baseline_policy import (
    RoleBasedPolicy, getUserAgentClass, getUserAgentModelConfig,
    isUserAgentSingleAsset,
)


class H4Policy(RoleBasedPolicy):
    def __init__(self, args=None):
        super().__init__(args)
        self.nearInitialLane = bool((args or {}).get("nearInitialLane", False))
        self.initial_lanes = {}
        self.flanked = set()
        self.last_time = {}

    def step(self, observation, reward, done, info,
             agentFullName, observation_space, action_space):
        action = super().step(observation, reward, done, info,
                              agentFullName, observation_space, action_space)
        own = observation["own"]
        idx = int(own[8])
        # 2・3号機は元のアタッカーのまま。敵を引きつける効果は実測で確かめる。
        if idx not in (1, 4):
            return action
        now = float(own[10])
        if done or now < self.last_time.get(agentFullName, -1):
            self.flanked.discard(agentFullName)
            self.initial_lanes.pop(agentFullName, None)
        self.last_time[agentFullName] = now
        # 初回観測で側を確定し、警報や中央線横断でも変更しない。
        default_lane = -90.0 if idx == 1 else 90.0
        if agentFullName not in self.initial_lanes:
            y = float(own[1])
            self.initial_lanes[agentFullName] = -90.0 if y < 0 else (90.0 if y > 0 else default_lane)
        # MWS回避・場外対策は基底方策をそのまま使う。
        if observation["threat"][0] > 0.5 or min(own[5:8]) < self.marginKm:
            return action
        # 経由点は維持。ONなら初期位置側、OFFなら確定H4と同じ番号割当。
        lane = self.initial_lanes[agentFullName] if self.nearInitialLane else default_lane
        if math.hypot(own[0] + 40.0, own[1] - lane) <= 10.0:
            self.flanked.add(agentFullName)
        escorted = observation["escorted"]
        if agentFullName not in self.flanked:
            az = math.degrees(math.atan2(lane - own[1], -40.0 - own[0]))
        elif escorted[0] > 0.5:
            az = float(escorted[1])
        else:
            az = math.degrees(math.atan2(lane - own[1], 100.0 - own[0]))
        # 外側2機は包絡線だけでの後退とクランクを進出へ置換。射撃判断は共通。
        # Discrete.nはnp.int64の場合がある。基底方策と同じくPython intへ揃える。
        action["turn"] = self._nearestTurnIndex(az, int(action_space["turn"].n))
        action["speed"] = self._speedIndex(int(action_space["speed"].n))
        action["alt"] = min(self.cruiseAltIndex, int(action_space["alt"].n) - 1)
        return action


def getUserPolicy(args=None):
    return H4Policy(args)
