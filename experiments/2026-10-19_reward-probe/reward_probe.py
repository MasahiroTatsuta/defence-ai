"""Kaggle専用のR0 callback接続。native wheel・報酬係数を書き換えない。"""
import copy
import hashlib
import importlib
from pathlib import Path

from reward_ast import instrument
from reward_ledger import Ledger, finite


def actors(callback):
    result = []
    for ref in callback.manager.agentsToAct.values():
        agent = ref()
        result.append((agent.getFullName(), agent.getTeam()))
    return result


def ruler_point(ruler, kind, team, model):
    """getPHit/Crash/Aliveは非公開。元C++と同じ公開helperへ同じ引数を渡す。"""
    selected = (ruler.eastSider if team == ruler.westSider else ruler.westSider) if kind == 'Hit' else team
    return ruler._getPDownImpl(getattr(ruler, 'p' + kind + 'Scale'), getattr(ruler, 'p' + kind), selected, model)


def validate_native_alive(ruler, assets, fighter_type):
    """元C++の終局alive枝と同じ対象だけ照会。対象外modelのscaleは存在しない。"""
    for ref in assets:
        asset = ref()
        if isinstance(asset, fighter_type) and asset.isAlive():
            team, model = asset.getTeam(), asset.getFactoryModelName()
            if ruler.isToBeConsideredForElimination(team, model) and ruler_point(ruler, 'Alive', team, model) != 0:
                raise ValueError('nonzero native terminal alive reward unsupported')


class Probe:
    def __init__(self, detailed, common, details, binding):
        self.detailed, self.common, self.details, self.binding = detailed, common, details, binding
        self.ledgers, self.frames, self.receipts = {}, 0, 0

    def emit(self, row):
        self.receipts += 1
        self.details.write(dict(kind='component_reward', **row))

    def ledger(self, callback):
        return self.ledgers[id(callback)]

    def begin_episode(self, callback, model, team):
        self.ledgers[id(callback)] = Ledger(model, team, callback.target, dict(callback.reward),
                                              dict(callback.totalReward), self.emit)

    def tap(self, callback, key, operand, operation, label, before, after):
        self.ledger(callback).add(key, operand, operation, label, before, after)

    def finish_callback(self, callback):
        self.ledger(callback).end(dict(callback.reward), dict(callback.totalReward), actors(callback),
                                  float(callback.manager.getElapsedTime()))

    def register(self):
        """両群で同じR0を有効化。詳細群だけclassの実装を計測subclassにする。"""
        from ASRCAISim1.common import addPythonClass
        from ASRCAISim1.core import SimPhase, Fighter
        import BasicAirToAirCombatModels01 as basic
        overlay = dict(Factory=dict(Reward=copy.deepcopy(self.binding['reward_models'])),
                       Manager=dict(Rewards=copy.deepcopy(self.binding['active_order'])))
        expected = self.binding['python_sources']
        for model, cls_name, is_team in [('MyRewardSample01', 'R8ContestPyRewardSample01', True),
                                         ('MyReward02', 'R8ContestPyRewardSample02', False)]:
            module = importlib.import_module('r8_contest_sample.' + cls_name)
            raw = Path(module.__file__).read_bytes()
            if hashlib.sha256(raw).hexdigest() != expected[cls_name]:
                raise ValueError('installed Python reward source differs')
            if not self.detailed:
                continue
            original = getattr(module, cls_name)
            methods, labels = instrument(raw.decode(), cls_name, expected[cls_name], original, module.__dict__, self.tap)
            expected_count = 7 if is_team else 8
            if len(labels) != expected_count:
                raise ValueError('Python reward write coverage changed: ' + cls_name)
            self._install_class(addPythonClass, overlay, model, original, methods, is_team)
        if self.detailed:
            original = basic.BasicAACReward01
            probe = self

            def onEpisodeBegin(cb):
                original.onEpisodeBegin(cb)
                ruler = cb.manager.getRuler()()
                # R0でゼロとなる枝は、その前提を実値で検査する。
                for name in ('pAdv', 'pBreak'):
                    if finite(getattr(ruler, name)) != 0:
                        raise ValueError('unsupported nonzero native ruler term: ' + name)
                if ruler.considerFuelConsumption:
                    raise ValueError('fuel/returnability regime changed')
                validate_native_alive(ruler, cb.manager.getAssets(), Fighter)
                probe.begin_episode(cb, 'MyReward01-1', True)

            def onInnerStepEnd(cb):
                ledger, ruler = probe.ledger(cb), cb.manager.getRuler()()
                for team in cb.target:
                    other = next(t for t in cb.target if t != team)
                    for model, count in ruler.hitCount[team].items():
                        ledger.add(team, count * ruler_point(ruler, 'Hit', team, model) * (1 + cb.rHitRatio), '+', 'native.hit_score')
                        ledger.add(team, count * cb.getRHit(team, model), '+', 'native.hit_extra')
                        ledger.add(other, count * cb.getRHitE(other, model), '+', 'native.hit_enemy_extra')
                    for model, count in ruler.crashCount[team].items():
                        ledger.add(team, count * ruler_point(ruler, 'Crash', team, model) * (1 + cb.rCrashRatio), '-', 'native.crash_score')
                        ledger.add(team, count * cb.getRCrash(team, model), '+', 'native.crash_extra')
                        ledger.add(other, count * cb.getRCrashE(other, model), '+', 'native.crash_enemy_extra')
                    value = (ruler.outDist[team] / 1000.) * ruler.pOut
                    value *= cb.interval[SimPhase.ON_INNERSTEP_END]
                    value *= cb.manager.getBaseTimeStep()
                    value *= 1 + cb.rOutRatio
                    ledger.add(team, value, '-', 'native.out')
                original.onInnerStepEnd(cb)  # original native callbackは1回。
                ledger.check_reward(dict(cb.reward))

            def onStepEnd(cb):
                ledger = probe.ledger(cb)
                if cb.adjustZerosum:
                    before = {t: ledger.reward[t] for t in cb.target}
                    for team in cb.target:
                        other = next(t for t in cb.target if t != team)
                        ledger.add(team, before[other], '-', 'native.zero_sum')
                original.onStepEnd(cb)
                probe.finish_callback(cb)

            def onStepBegin(cb):
                original.onStepBegin(cb)
                probe.ledger(cb).begin(dict(cb.reward), dict(cb.totalReward))

            name = 'D0BasicReward'
            measured = type(name, (original,), dict(onEpisodeBegin=onEpisodeBegin, onInnerStepEnd=onInnerStepEnd,
                                                    onStepEnd=onStepEnd, onStepBegin=onStepBegin))
            addPythonClass('Reward', name, measured)
            overlay['Factory']['Reward']['MyReward01-1']['class'] = name
        return overlay

    def _install_class(self, register, overlay, model, original, methods, team):
        probe = self

        def onEpisodeBegin(cb):
            original.onEpisodeBegin(cb)
            probe.begin_episode(cb, model, team)

        def onStepBegin(cb):
            original.onStepBegin(cb)
            probe.ledger(cb).begin(dict(cb.reward), dict(cb.totalReward))

        original_end = methods.get('onStepEnd', original.onStepEnd)

        def onStepEnd(cb):
            original_end(cb)
            probe.finish_callback(cb)

        measured = type('D0' + original.__name__, (original,),
                        dict(methods, onEpisodeBegin=onEpisodeBegin, onStepBegin=onStepBegin, onStepEnd=onStepEnd))
        register('Reward', measured.__name__, measured)
        overlay['Factory']['Reward'][model]['class'] = measured.__name__

    def step(self, manager, reward):
        callbacks = [ref() for ref in manager.getRewardGenerators()]
        names = [c.getFactoryModelName() for c in callbacks]
        if names != [entry['model'] for entry in self.binding['active_order']]:
            raise ValueError('reward callback order differs')
        records = []
        for name, value in reward.items():
            if isinstance(value, dict):
                if set(value) != {'Default'}:
                    raise ValueError('unexpected structured reward')
                value = value['Default']
            parts = [finite(c.getReward(name)) for c in callbacks]
            expected = 0.
            for part in parts:
                expected += part
            if finite(value) != expected:
                raise ValueError('Manager reward != callback sum')
            records.append(dict(agent=name, reward=finite(value), callbacks=dict(zip(names, parts))))
        self.common.write(dict(kind='reward_step', frame=self.frames, time=float(manager.getElapsedTime()), agents=records))
        self.frames += 1


def validate_binding(binding):
    """未対応の係数を、ゼロ枝の省略で成功へ変換しない。"""
    raw = binding['reward_models']['MyReward01-1']['config']
    for name in ('rElim', 'rElimE', 'rBreakRatio', 'rBreak', 'rBreakE', 'rTimeup', 'rDisq', 'rDisqE',
                 'rHitRatio', 'rAdvRatio', 'rCrashRatio', 'rAliveRatio', 'rOutRatio'):
        if finite(raw[name]) != 0:
            raise ValueError('unsupported native coefficient: ' + name)
    for name in ('rHitE', 'rCrash', 'rCrashE', 'rAlive', 'rAliveE'):
        if any(finite(v) != 0 for v in raw[name].values()):
            raise ValueError('unsupported native model coefficient: ' + name)
    if binding['gamma'] != .997 or binding['seed'] != 26110100:
        raise ValueError('D0 seed/gamma changed')
