"""回収した実Environment.__init__でnljson整数加算の失敗を再現する。実ASRCは起動しない。"""
import ast
import collections
import copy
import hashlib
import json
import os
import types
from build_notebook import HERE, SEED_SOURCE, SEED_PATCH


class JsonValue:
    """C++ nljsonの参照/代入/()展開だけ再現。数値の直接加算は許さない。"""
    def __init__(self, value):
        self.value = value

    def __contains__(self, key):
        return key in self.value

    def __getitem__(self, key):
        return JsonValue(self.value[key])

    def __setitem__(self, key, value):
        self.value[key] = value

    def __call__(self):
        return copy.deepcopy(self.value)


def exercise(source, boxed, seed, worker_id):
    tree = ast.parse(source)
    cls = next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == 'Environment')
    init = next(n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == '__init__')
    seen = []

    class Gym:
        def __init__(self, context):
            config = copy.deepcopy(context['config'][0])
            self.result = context['overrider'](JsonValue(config) if boxed else config,
                                               context['worker_index'], context['vector_index'])
            if boxed:
                self.result = self.result()
        def getManagerConfig(self):
            return lambda: self.result['Manager']
        def getFactoryModelConfig(self):
            return lambda: self.result['Factory']

    ns = dict(os=os, copy=copy, collections=collections, nljson=JsonValue,
              BaseEnvironment=object, GymManager=Gym,
              wrapEnvForTwoTeamCombatMatchMaking=lambda cls: cls)
    test_cls = ast.ClassDef(name='Environment', bases=[ast.Name(id='BaseEnvironment', ctx=ast.Load())],
                           keywords=[], body=[init], decorator_list=[])
    exec(compile(ast.fix_missing_locations(ast.Module(body=[test_cls], type_ignores=[])), 'real_environment_init', 'exec'), ns)
    ns['Environment']._policySetup = lambda self: None

    def original_override(config, worker, vector):
        seen.append((config() if boxed else copy.deepcopy(config), worker, vector))
        return config

    manager = dict(untouched='keep')
    if seed is not None:
        manager['seed'] = seed
    args = dict(id=worker_id, teams=['Blue','Red'], policy_config={},
                env_config=dict(config=[dict(Manager=manager, Factory={})], overrider=original_override))
    before = copy.deepcopy(args)
    result = ns['Environment'](args).env.result
    assert args == before and len(seen) == 1
    worker = worker_id + 1
    expected = dict(manager)
    if seed is not None:
        expected['seed'] = seed + worker + (0 if worker > 0 else -2048)
    assert result == dict(Manager=expected, Factory={})
    assert seen[0] == (result, worker, 0 if worker > 0 else -2)


def main():
    run = HERE/'recovered/gpu_h4_smoke_20260928T065825Z_130291'
    source = (run/'payload'/SEED_SOURCE).read_text()
    summary = json.loads((run/'summary.json').read_text())
    assert hashlib.sha256(source.encode()).hexdigest() == summary['source_sha256'][SEED_SOURCE]
    assert source.count(SEED_PATCH[0]) == 1
    try:
        exercise(source, True, 26092801, 0)
    except TypeError as exc:
        assert 'unsupported operand type' in str(exc)
    else:
        raise AssertionError('original nljson seed failure not reproduced')
    fixed = source.replace(*SEED_PATCH)
    assert fixed.replace(SEED_PATCH[1], SEED_PATCH[0]) == source
    for boxed in (False, True):
        for seed in (None, 26092801, 26092802):
            for worker in (0, 3, -1):
                exercise(fixed, boxed, seed, worker)
    print('PASS: recovered Environment constructor reproduces seed TypeError; 18 fixed cases, integer seed offsets, original override, unchanged inputs.')


if __name__ == '__main__':
    main()
