"""stdlibのみ。実Python報酬ASTをstubで動かす回帰。native成功の代用ではない。"""
import ast
import copy
from decimal import Decimal, localcontext
import gzip
import hashlib
import json
import math
from pathlib import Path
from types import SimpleNamespace
import types
import sys
import unittest
import tempfile
from unittest.mock import patch

from reward_ast import instrument
from reward_ledger import Ledger, returns
from reward_probe import Probe, validate_binding, ruler_point, validate_native_alive
from verify_neutrality import checked_stream, components, normalized_config

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


class Vector(list):
    def __sub__(self, other): return Vector(a-b for a, b in zip(self, other))
    def __truediv__(self, scalar): return Vector(v/scalar for v in self)
    def __itruediv__(self, scalar): return self / scalar


def norm(v): return math.sqrt(sum(x*x for x in v))


class Asset:
    @staticmethod
    def from_json_weakref(value): return lambda: value


class Fighter:
    def __init__(self, name, x):
        self.name, self.x = name, x
        self.observables = {'sensor': {'track': []}}
        self.motion = SimpleNamespace(relPtoH=lambda *a: [1., 2., 3.], vel=lambda *a: Vector([1., 0., 0.]),
                                      pos=lambda *a: Vector([self.x, 0., 0.]))
    def getFullName(self): return self.name
    def getTeam(self): return 'Red' if self.name.startswith('R') else 'Blue'
    def isSame(self, other): return self.name == other.name
    def isAlive(self): return True
    def pos(self, *a): return Vector([self.x, 0., -10000.])
    def vel(self): return Vector([200., 0., 0.])
    def omega(self): return Vector([.01, 0., 0.])
    def getHeight(self): return 10000.


class Base:
    def onStepEnd(self): self.base_calls = getattr(self, 'base_calls', 0) + 1


class Missile:
    Mode = SimpleNamespace(SELF=1, MEMORY=2)


def original_class(name):
    path = ROOT / 'simulator/sample/modules/r8_contest_sample/r8_contest_sample' / (name + '.py')
    source = path.read_text()
    tree = ast.parse(source)
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef))
    namespace = dict(TeamReward=Base, AgentReward=Base, Fighter=Fighter, PhysicalAsset=Asset,
                     gravity=9.8, Track3D=lambda x: x, acos=math.acos, cos=math.cos,
                     Missile=Missile,
                     SimPhase=SimpleNamespace(ON_INNERSTEP_END=1),
                     np=SimpleNamespace(linalg=SimpleNamespace(norm=norm), dot=lambda a,b: sum(x*y for x,y in zip(a,b))))
    exec(compile(ast.Module(body=[cls], type_ignores=[]), str(path), 'exec'), namespace)
    return source, namespace[name], namespace


class Tests(unittest.TestCase):
    def test_actual_team_reward_methods(self):
        source, cls, ns = original_class('R8ContestPyRewardSample01')
        normal = cls()
        red, blue = Fighter('R1', 50000.), Fighter('B1', -50000.)
        red.observables['sensor']['track'] = [blue]
        blue.observables['sensor']['track'] = [red]
        missile = lambda mode: SimpleNamespace(hasLaunched=True, isAlive=lambda: True, mode=mode)
        normal.__dict__.update(target=['Red', 'Blue'], reward={'Red': 0., 'Blue': 0.},
            pBite=.05, pMemT=.02, pDetect=.002, pVel=.01, pOmega=.02, pLine=1e-5, pEnergy=0.,
            interval={1: 1}, manager=SimpleNamespace(getRuler=lambda: lambda: SimpleNamespace(getLocalCRS=lambda: None), getBaseTimeStep=lambda: .1),
            friends={'Red': [red], 'Blue': [blue]}, enemies={'Red': [blue], 'Blue': [red]},
            friendMsls={t: [missile(1), missile(2)] for t in ['Red', 'Blue']},
            biteFlag={t: [False, False] for t in ['Red', 'Blue']}, memoryTrackFlag={t: [False, False] for t in ['Red', 'Blue']},
            leadRangePrev={'Red': 0., 'Blue': 0.}, leadRange={}, totalEnergy={'Red': 0., 'Blue': 0.},
            forwardAx={'Red': [1., 0.], 'Blue': [-1., 0.]}, dLine=150000., pLineAsPeak=True)
        recorded = copy.deepcopy(normal)
        ledger = Ledger('team', True, normal.target, normal.reward, dict(normal.reward), lambda r: None)
        tap = lambda cb, *args: ledger.add(*args)
        methods, labels = instrument(source, cls.__name__, hashlib.sha256(source.encode()).hexdigest(), cls, ns, tap)
        self.assertEqual(len(labels), 7)
        for peak in [True, False]:
            normal.pLineAsPeak = recorded.pLineAsPeak = peak
            cls.onInnerStepEnd(normal)
            methods['onInnerStepEnd'](recorded)
            self.assertEqual(normal.reward, recorded.reward)
            ledger.check_reward(recorded.reward)
            self.assertEqual(normal.leadRangePrev, recorded.leadRangePrev)
            self.assertEqual(normal.biteFlag, recorded.biteFlag)

    def test_actual_agent_events_and_super_once(self):
        source, cls, ns = original_class('R8ContestPyRewardSample02')
        normal = cls()
        normal.__dict__.update(reward={'R1': 0., 'B1': 0.}, pCrash=-.5, pHit_head=.1, pHit_tail=.2,
            pHitE_head=-.1, pHitE_tail=-.2, pAlive=.2, deadFighters=[], assetToTargetAgent={'R1': 'R1', 'B1': 'B1'})
        red, blue = Fighter('R1', 0.), Fighter('B1', 1.)
        weapon = SimpleNamespace(motion=SimpleNamespace(pos=lambda *a: Vector([2., 0., 0.])), parent=lambda: red)
        ruler = SimpleNamespace(endReason=1, EndReason=SimpleNamespace(NOTYET=0), isReturnableToBase=lambda a: a is red)
        normal.manager = SimpleNamespace(getRootCRS=lambda: None, getRuler=lambda: lambda: ruler, getAssets=lambda: [lambda: red, lambda: blue])
        recorded = copy.deepcopy(normal)
        ledger = Ledger('agent', False, list(normal.reward), normal.reward, dict(normal.reward), lambda r: None)
        methods, labels = instrument(source, cls.__name__, hashlib.sha256(source.encode()).hexdigest(), cls, ns,
                                     lambda cb, *args: ledger.add(*args))
        self.assertEqual(len(labels), 8)
        args = {'wpn': weapon, 'tgt': blue}
        for name, arg in [('onHit', args), ('onHit', args), ('onCrash', red), ('onCrash', red)]:
            getattr(cls, name)(normal, arg)
            methods[name](recorded, arg)
            self.assertEqual(normal.reward, recorded.reward)
            self.assertEqual(normal.deadFighters, recorded.deadFighters)
        cls.onStepEnd(normal)
        methods['onStepEnd'](recorded)
        self.assertEqual(normal.reward, recorded.reward)
        self.assertEqual(normal.base_calls, 1)
        self.assertEqual(recorded.base_calls, 1)
        ledger.check_reward(recorded.reward)

    def test_eval_order_and_rhs_exactly_once(self):
        source = 'class Example:\n def onHit(self, args):\n  self.reward[self.key()] += self.rhs()\n'
        class Mapping(dict):
            def __getitem__(self, k): events.append('get'); return super().__getitem__(k)
            def __setitem__(self, k,v): events.append('set'); super().__setitem__(k,v)
        class Example:
            @property
            def reward(self): events.append('map'); return mapping
            def key(self): events.append('key'); return 'a'
            def rhs(self): events.append('rhs'); return .25
        events, mapping = [], Mapping(a=.5)
        methods, _ = instrument(source, 'Example', hashlib.sha256(source.encode()).hexdigest(), Example, {}, lambda *a: events.append('tap'))
        methods['onHit'](Example(), None)
        self.assertEqual(events, ['map', 'key', 'get', 'rhs', 'set', 'tap'])
        self.assertEqual(dict(mapping), {'a': .75})

    def test_hash_and_unknown_write_rejected(self):
        source = 'class X:\n def onHit(self, x):\n  self.reward[x] *= 2\n'
        with self.assertRaises(ValueError): instrument(source, 'X', 'bad', object, {}, None)
        with self.assertRaises(ValueError): instrument(source, 'X', hashlib.sha256(source.encode()).hexdigest(), object, {}, None)

    def test_delayed_team_delivery_and_rounding(self):
        rows = []
        reward = {'Red': 0., 'A': 0., 'B': 0.}
        ledger = Ledger('team', True, ['Red'], reward, dict(reward), rows.append)
        ledger.add('Red', .1, '+', 'detect')
        ledger.end({'Red': .1, 'A': .1, 'B': 0.}, {'Red': .1, 'A': .1, 'B': 0.}, [('A', 'Red')], 1.)
        ledger.begin({'Red': 0., 'A': 0., 'B': 0.}, ledger.total)
        ledger.add('Red', .2, '+', 'line')
        total = .1 + .2
        ledger.end({'Red': .2, 'A': total-.1, 'B': total}, {'Red': total, 'A': total, 'B': total}, [('A', 'Red'), ('B', 'Red')], 2.)
        self.assertEqual(len(rows), 3)
        self.assertIn('detect', rows[-1]['terms'])
        self.assertIn('line', rows[-1]['terms'])

    def test_mutation_nonfinite_and_unexplained_rejected(self):
        ledger = Ledger('x', False, ['a'], {'a': 0.}, {'a': 0.}, lambda x: None)
        with self.assertRaises(ValueError): ledger.add('a', float('nan'), '+', 'x')
        with self.assertRaises(ValueError): ledger.add('a', 1, '+', 'x', before=2)
        with self.assertRaises(ValueError): ledger.end({'a': 3.}, {'a': 3.}, [('a', 'Red')], 1.)

    def test_components_require_full_callback_coverage(self):
        rows = [dict(kind='reward_step', frame=0, time=1., agents=[dict(agent='a', reward=.2, callbacks={'x': .2})])]
        exact = str(Decimal.from_float(.2))
        with localcontext() as ctx:
            ctx.prec = 80
            bound = str(Decimal.from_float(math.ulp(1.)) * 16)
        receipt = dict(kind='component_reward', model='x', agent='a', time=1., reward=.2, terms={'alive': exact},
                       arithmetic_rounding='0', rounding_bound=bound,
                       arithmetic_scale=1., arithmetic_operations=1, ordered_replay_equal=True)
        self.assertEqual(components(rows, [receipt], ['x']), 1)
        for bad in [[], [receipt, receipt], [dict(receipt, reward=.3)], [dict(receipt, terms={'alive': 'NaN'})]]:
            with self.assertRaises((ValueError, ArithmeticError)): components(rows, bad, ['x'])

    def test_native_zero_sum_order_and_unsupported_binding(self):
        ledger = Ledger('native', True, ['Red', 'Blue'], {'Red': .0, 'Blue': .0}, {'Red': .0, 'Blue': .0}, lambda r: None)
        ledger.add('Red', 1.2, '+', 'hit')
        ledger.add('Blue', .2, '+', 'hit')
        original = dict(ledger.reward)
        ledger.add('Red', original['Blue'], '-', 'zero_sum')
        ledger.add('Blue', original['Red'], '-', 'zero_sum')
        self.assertEqual(ledger.reward, {'Red': 1., 'Blue': -1.})
        binding = json.loads((HERE / 'binding.json').read_bytes())
        validate_binding(binding)
        binding['reward_models']['MyReward01-1']['config']['rAdvRatio'] = .1
        with self.assertRaises(ValueError): validate_binding(binding)

    def test_return_recurrence(self):
        self.assertEqual(returns([{'reward': 1.}, {'reward': 2.}], .5), [2., 2.])
        with self.assertRaises(ValueError): returns([])

    def test_actual_agent_inner_avoid_out_and_fuel(self):
        source, cls, ns = original_class('R8ContestPyRewardSample02')
        normal = cls()
        red = Fighter('R1', 200000.)
        red.optCruiseFuelFlowRatePerDistance = 1.
        red.fuelRemaining = 0.
        missile = Missile()
        missile.getFullName = lambda: 'm'
        missile.hasLaunched = True
        missile.isAlive = lambda: False
        missile.target = SimpleNamespace(isSame=lambda p: p.name == 'R1')
        ruler = SimpleNamespace(getLocalCRS=lambda: None)
        normal.__dict__.update(reward={'R1': 0.}, target=['R1'], checked={'m': False}, parents={'R1': [red]},
            assetToTargetAgent={'R1': 'R1'}, pAvoid=.1, pOut=-.01, pFuelShortage=-.02,
            regardDefenseLineAsPenaltyLine=True, dOut=150000., dLine=150000., fuelMargin=0.,
            distanceFromBase={'Red': 0.}, sideAx={'Red': [0., 1.]}, forwardAx={'Red': [1., 0.]}, interval={1: 1},
            manager=SimpleNamespace(getRuler=lambda: lambda: ruler, getAssets=lambda: [lambda: missile, lambda: red], getBaseTimeStep=lambda: .1))
        recorded = copy.deepcopy(normal)
        ledger = Ledger('agent', False, ['R1'], normal.reward, dict(normal.reward), lambda row: None)
        methods, _ = instrument(source, cls.__name__, hashlib.sha256(source.encode()).hexdigest(), cls, ns,
                                lambda cb, *args: ledger.add(*args))
        cls.onInnerStepEnd(normal)
        methods['onInnerStepEnd'](recorded)
        self.assertEqual(normal.reward, recorded.reward)
        ledger.check_reward(recorded.reward)
        self.assertTrue(recorded.checked['m'])

    def test_stream_truncation_and_config_allowlist(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            line = b'{"value":1}\n'
            receipt = dict(file='r.gz', bytes=len(line), rows=1, sha256=hashlib.sha256(line).hexdigest())
            with gzip.open(root/'r.gz', 'wb') as f: f.write(line)
            self.assertEqual(checked_stream(root, receipt), [{'value': 1}])
            with self.assertRaises(ValueError): checked_stream(root, dict(receipt, rows=2))
            raw = (root/'r.gz').read_bytes()
            (root/'r.gz').write_bytes(raw[:-5])
            with self.assertRaises((ValueError, EOFError)): checked_stream(root, receipt)
        binding = json.loads((HERE/'binding.json').read_bytes())
        normal = dict(manager={'seed': binding['seed']}, factory={'Reward': copy.deepcopy(binding['reward_models'])})
        detail = copy.deepcopy(normal)
        for model, name in [('MyReward01-1','D0BasicReward'), ('MyRewardSample01','D0R8ContestPyRewardSample01'), ('MyReward02','D0R8ContestPyRewardSample02')]:
            detail['factory']['Reward'][model]['class'] = name
        self.assertEqual(normalized_config(normal, False, binding['reward_models']), normalized_config(detail, True, binding['reward_models']))
        detail['factory']['Reward']['MyReward02']['config']['pAlive'] = .3
        with self.assertRaises(ValueError): normalized_config(detail, True, binding['reward_models'])

    def test_native_wrapper_fixture_original_once(self):
        """C++本体はstub。実Python接続/照合を実行し、元callback二重呼出しを拒否する。"""
        binding = json.loads((HERE/'binding.json').read_bytes())
        registry, modules = {}, {}
        for short in ['R8ContestPyRewardSample01', 'R8ContestPyRewardSample02']:
            _, original, namespace = original_class(short)
            module = types.ModuleType('r8_contest_sample.'+short)
            module.__dict__.update(namespace)
            module.__file__ = str(ROOT/'simulator/sample/modules/r8_contest_sample/r8_contest_sample'/(short+'.py'))
            modules[module.__name__] = module
        class Native:
            def onEpisodeBegin(cb):
                cb.target = ['Red','Blue']
                cb.reward = dict(Red=0., Blue=0., R1=0., B1=0.)
                cb.totalReward = dict(cb.reward)
            def onStepBegin(cb): cb.reward = dict.fromkeys(cb.reward, 0.)
            def getRHit(cb, team, model): return .2
            def getRHitE(cb, team, model): return 0.
            def getRCrash(cb, team, model): return 0.
            def getRCrashE(cb, team, model): return 0.
            def onInnerStepEnd(cb):
                cb.inner_calls = getattr(cb,'inner_calls',0)+1
                cb.reward['Red'] += .2
                cb.reward['Blue'] += 1.
                cb.reward['Blue'] += .2
            def onStepEnd(cb):
                cb.end_calls = getattr(cb,'end_calls',0)+1
                before = dict(cb.reward)
                cb.reward['Red'] -= before['Blue']
                cb.reward['Blue'] -= before['Red']
                for team in cb.target: cb.totalReward[team] += cb.reward[team]
                for name, team in [('R1','Red'),('B1','Blue')]:
                    cb.reward[name] = cb.totalReward[team]-cb.totalReward[name]
                    cb.totalReward[name] = cb.totalReward[team]
        common, core, basic = types.ModuleType('ASRCAISim1.common'), types.ModuleType('ASRCAISim1.core'), types.ModuleType('BasicAirToAirCombatModels01')
        common.addPythonClass = lambda base, name, cls: registry.setdefault(name,cls)
        core.SimPhase = SimpleNamespace(ON_INNERSTEP_END=1)
        core.Fighter = Fighter
        basic.BasicAACReward01 = Native
        modules.update({'ASRCAISim1':types.ModuleType('ASRCAISim1'),'ASRCAISim1.common':common,'ASRCAISim1.core':core,'BasicAirToAirCombatModels01':basic})
        rows = []
        sink = SimpleNamespace(write=rows.append)
        with patch.dict(sys.modules,modules):
            probe = Probe(True,sink,sink,binding)
            overlay = probe.register()
            self.assertEqual(overlay['Manager']['Rewards'],binding['active_order'])
            callback = registry['D0BasicReward']()
            ruler = SimpleNamespace(pAdv=0.,pBreak=0.,considerFuelConsumption=False,pOut=.01,
                westSider='Red',eastSider='Blue',pAlive={},pAliveScale={},pHit={},pHitScale={},pCrash={},pCrashScale={},
                _getPDownImpl=lambda scale,config,t,m: 1. if m=='escort' else 0.,
                hitCount={'Red':{'fighter':1},'Blue':{'escort':1}},crashCount={'Red':{},'Blue':{}},outDist={'Red':0.,'Blue':0.})
            callback.manager = SimpleNamespace(getRuler=lambda:lambda:ruler,getAssets=lambda:[],getElapsedTime=lambda:3.,getBaseTimeStep=lambda:.1,
                agentsToAct={0:lambda:SimpleNamespace(getFullName=lambda:'R1',getTeam=lambda:'Red'),1:lambda:SimpleNamespace(getFullName=lambda:'B1',getTeam=lambda:'Blue')})
            callback.rHitRatio = callback.rCrashRatio = callback.rOutRatio = 0.
            callback.interval, callback.adjustZerosum = {1:1}, True
            callback.onEpisodeBegin(); callback.onStepBegin(); callback.onInnerStepEnd(); callback.onStepEnd()
            self.assertEqual((callback.inner_calls,callback.end_calls),(1,1))
            self.assertEqual(callback.reward['R1'],-1.)
            self.assertEqual(callback.reward['B1'],1.)
            self.assertEqual(len(rows),2)
            self.assertTrue(all(r['ordered_replay_equal'] for r in rows))

    def test_native_public_point_helper_matches_cpp_contract(self):
        source=(ROOT/'simulator/user_plugins/BasicAirToAirCombatModels01/src/BasicAACRuler01.cpp').read_text()
        self.assertIn('DEF_FUNC(BasicAACRuler01,_getPDownImpl)',source)
        for kind in ('Hit','Crash','Alive'):
            self.assertNotIn('DEF_FUNC(BasicAACRuler01,getP'+kind+')',source)
        calls=[]
        ruler=SimpleNamespace(westSider='Red',eastSider='Blue',_getPDownImpl=lambda *args:calls.append(args) or 0.)
        for kind in ('Hit','Crash','Alive'):
            setattr(ruler,'p'+kind,kind+'-config');setattr(ruler,'p'+kind+'Scale',kind+'-scale')
            for team in ('Red','Blue'):
                ruler_point(ruler,kind,team,'fighter')
                expected=('Blue' if team=='Red' else 'Red') if kind=='Hit' else team
                self.assertEqual(calls[-1],(kind+'-scale',kind+'-config',expected,'fighter'))

    def test_alive_guard_uses_native_elimination_filter(self):
        class GuardFighter:
            def __init__(self,model,alive=True):self.model,self.alive=model,alive
            def isAlive(self):return self.alive
            def getTeam(self):return 'Red'
            def getFactoryModelName(self):return self.model
        calls=[]
        def point(scale,config,team,model):
            calls.append((team,model));return scale[team][model]*config[model]
        ruler=SimpleNamespace(westSider='Red',eastSider='Blue',pAlive={'Escorted':0.},
            pAliveScale={'Red':{'Escorted':1.}},_getPDownImpl=point,
            isToBeConsideredForElimination=lambda t,m:m=='Escorted')
        assets=[GuardFighter('regular'),GuardFighter('Escorted'),GuardFighter('Escorted',False)]
        validate_native_alive(ruler,[lambda a=a:a for a in assets],GuardFighter)
        self.assertEqual(calls,[('Red','Escorted')])
        ruler.pAlive['Escorted']=.1
        with self.assertRaises(ValueError):validate_native_alive(ruler,[lambda:assets[1]],GuardFighter)

    def test_local_native_start_refused(self):
        from run_d0 import run
        with tempfile.TemporaryDirectory() as tmp, patch('sys.platform','darwin'):
            output=Path(tmp)/'not_created'
            with self.assertRaises(RuntimeError): run(Path(tmp),output,'first_pair')
            self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
