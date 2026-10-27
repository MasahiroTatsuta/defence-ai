"""nativeをimportしない計測接続fixture。旧Environmentの返却メソッドは凍結実ソースを使う。"""
import ast
import copy
import hashlib
from pathlib import Path
import random
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
FROZEN = ROOT / "experiments/2026-10-20_reward-r1-main-retry2/job01/recovered/files/reward_r1_main_retry2_20261020T035154Z/repo/handyrl/envs/ASRC/ASRCAISim1.py"


def sha(value):
    return hashlib.sha256(repr(value).encode()).hexdigest()


class Fighter:
    def __init__(self, team, index):
        self.team, self.name = team, f"{team}/{'E' if index == 4 else 'F'}{index}"
        self.numMsls = self.remMsls = 0 if index == 4 else 2

    def getTeam(self):
        return self.team

    def getFullName(self):
        return self.name


class Manager:
    def __init__(self):
        self.ruler = SimpleNamespace(winner="", manager=self, getEndReason=lambda: self.reason)
        self.reset()

    def reset(self):
        self.callbacks = {}
        self.assets = [Fighter(team, i) for team in ("Red", "Blue") for i in range(5)]
        self.elapsed, self.reason = 0.0, "NOTYET"
        self.ruler.winner = ""
        self.scores = dict(Red=0.0, Blue=0.0)
        self.events = []

    def getAssets(self):
        return [lambda asset=asset: asset for asset in self.assets]

    def getRuler(self):
        return lambda: self.ruler

    def getElapsedTime(self):
        return self.elapsed

    def addEventHandler(self, name, callback):
        self.callbacks.setdefault(name, []).append(callback)

    def frame(self):
        return dict(time=self.elapsed, fighters={a.name: dict(team=a.team, remaining_missiles=a.remMsls) for a in self.assets})


class StubEnvironment:
    def __init__(self, args):
        self.env = SimpleNamespace(manager=Manager())
        self.player_list = list(range(8))
        self.teams = ["Red"] * 4 + ["Blue"] * 4
        self.rewards = {}
        self.fail = False

    def reset(self, args=None):
        self.env.manager.reset()
        self.all_done = False
        self.rewards = {}
        self.physics = [dict(kind="reset", state=self.env.manager.frame())]
        return None

    def step(self, actions):
        if self.fail:
            raise RuntimeError("original step failure")
        m = self.env.manager
        m.elapsed += 300.0
        if m.elapsed == 300:
            for a in (m.assets[0], m.assets[5]):
                a.remMsls -= 1
                m.events.append(dict(kind="Shot", team=a.team, time=m.elapsed))
        if m.elapsed == 600:
            m.events.append(dict(kind="Hit", team="Red", time=m.elapsed))
            weapon = SimpleNamespace(getTeam=lambda: "Red")
            for callback in m.callbacks.get("Hit", []):
                callback(dict(wpn=weapon, tgt="Blue/F0"))
            self.all_done = True
            m.ruler.winner, m.reason = "Red", "ELIMINATION"
            m.scores = dict(Red=1.0, Blue=0.0)
        self.rewards = {p: .1 for p in self.player_list}
        self.physics.append(dict(kind="step", actions=copy.deepcopy(actions), state=m.frame()))


# 返却メソッドを再実装して一致を作らず、実GPU294で使用された元の関数を使う。
tree = ast.parse(FROZEN.read_text())
body = next(n.body for n in tree.body if isinstance(n, ast.ClassDef) and n.name == "Environment")
for name in ("outcome", "score", "terminal", "players", "reward"):
    function = next(n for n in body if isinstance(n, ast.FunctionDef) and n.name == name)
    namespace = {}
    exec(compile(ast.Module(body=[function], type_ignores=[]), "frozen-Environment", "exec"), namespace)
    setattr(StubEnvironment, name, namespace[name])


class Generator:
    def __init__(self, env):
        self.env, self.calls, self.common = env, 0, []

    def execute(self):
        self.env.reset()
        self.common = [dict(kind="reset_rng", rng=sha(random.getstate()))]
        hidden = dict.fromkeys(self.env.players(), 0)
        while not self.env.terminal():
            actions = {}
            for p in self.env.players():
                before = sha(random.getstate())
                value = random.random()
                self.calls += 1
                prior = hidden[p]
                hidden[p] += 1
                actions[p] = dict(turn=value, shot=p == 0)
                self.common.extend([
                    dict(kind="observation", observation_sha256=sha((p, prior))),
                    dict(kind="policy_reward", reward_sha256=sha(.1)),
                    dict(kind="policy", policy_kind="L50", done=False,
                         action_sha256=sha(actions[p]), hidden_before=sha(prior), hidden_after=sha(hidden[p]),
                         observation_sha256=sha((p, prior)), rng_before=before, rng_after=sha(random.getstate()),
                         forward=dict(valid=True, hidden_elements=512, inputs=sha((p, prior)), output=sha(value),
                                      rng_before=before, rng_after=before,
                                      counts=dict(finite=32, nan=0, negative_inf=5, positive_inf=0))),
                    dict(kind="control", commands=copy.deepcopy(actions[p])),
                ])
            self.env.step(actions)
        self.episode = dict(outcome=self.env.outcome(), score=self.env.score(), reward_total=self.env.reward(),
                            hidden=hidden, steps=2)
        return self.episode
