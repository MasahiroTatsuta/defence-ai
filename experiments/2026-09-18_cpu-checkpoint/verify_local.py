"""シミュレータ/torch実行はせず、同梱・セル連結・判定・アダプタを検証。"""
import ast
import contextlib
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import re
import sys
import tempfile
import types
from unittest.mock import patch

import numpy as np
import yaml
from build_notebook import build, RECOVERED, HERE
from check_result import check_result
import validate_instrumented

nb, files = build()
for name, data in files.items():
    if name.endswith('.py'):
        compile(data, name, 'exec')
training = yaml.safe_load((RECOVERED/'smoke_config.yaml').read_text())
assert json.loads(files['eval/CpuCheckpoint/model_config.json']) == training['policy_config']['Learner']['model_config']
assert json.loads(files['eval/CpuCheckpoint/agent_config.json'])['maxParentNum'] == 1
assert hashlib.sha256(files['eval/CpuCheckpoint/Learner-2.pth']).hexdigest() == json.loads((RECOVERED/'checkpoint_check.json').read_text())['sha256']
codes = [''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
lean_text = (Path(__file__).resolve().parents[2]/'checkpoints/2026-09-18_cpu-checkpoint/cpu_checkpoint_eval_cells.md').read_text()
lean_codes = re.findall(r'```python\n(.*?)\n```', lean_text, flags=re.S)
assert len(lean_codes) == 4 and [c.rstrip() for c in lean_codes[1:]] == [c.rstrip() for c in codes[1:]]
assert len(lean_text.encode()) < 100_000
assert 'SOURCE_HASHES =' not in lean_text and lean_text.count('SHA256 =') == 2
thin_path = Path(__file__).resolve().parents[2]/'checkpoints/2026-09-18_cpu-checkpoint/cpu_checkpoint_eval.ipynb'
thin = json.loads(thin_path.read_text())
thin_codes = [''.join(c['source']) for c in thin['cells'] if c['cell_type']=='code']
assert thin_codes == [c+'\n' if not c.endswith('\n') else c for c in lean_codes]
assert thin_path.stat().st_size < 1_000_000
assert 'PAYLOAD_B64' not in json.dumps(thin)

def write_match(dest, color):
    dest.mkdir(parents=True, exist_ok=True)
    (dest/'0').mkdir(exist_ok=True)
    result = dict(status='success', own=color, win=0, loss=0, draw=1,
                  details={'0':dict(error=False, red_error_message='', blue_error_message='',
                                    scores={'Red':0.5,'Blue':0.5}, endReason='TIMEUP')})
    metrics = dict(peak_rss_bytes=600*1024**2, team_action_seconds={'Red':[0.2,0.01],'Blue':[0.1,0.01]})
    (dest/'0/validation_results.json').write_text(json.dumps(result))
    (dest/'metrics.json').write_text(json.dumps(metrics))
    (dest/'match.log').write_text('winner= Draw\n')

with tempfile.TemporaryDirectory() as td:
    root = Path(td)
    ctx = {}
    exec(compile(codes[0].replace("Path('/kaggle/working')", f'Path({td!r})'), 'cell1', 'exec'), ctx)
    assert {str(p.relative_to(ctx['PAYLOAD'])):p.read_bytes() for p in ctx['PAYLOAD'].rglob('*') if p.is_file() and '__pycache__' not in p.parts} == files
    dist = root/'input/linux'
    dist.mkdir(parents=True)
    for name in ctx['WHEEL_HASHES']:
        (dist/name).write_bytes(name.encode())
    ctx['WHEEL_HASHES'] = {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in dist.iterdir()}
    (dist/'requirements.txt').write_text('fixture')
    calls = []
    def fake_run(command, logfile, **kwargs):
        calls.append(command)
        assert kwargs['deadline'] == ctx['DEADLINE']
        if 'validate_instrumented.py' in command[1]:
            assert command[command.index('--time-out')+1] == '3.0'
            assert command[command.index('--memory-limit')+1] == '7.5'
            assert kwargs['env']['CUDA_VISIBLE_DEVICES'] == ''
            assert kwargs['timeout'] == 600
            write_match(Path(logfile).parent, command[command.index('--color')+1])
        else:
            Path(logfile).write_text('fixture\n')
        return 1.0
    ctx['run'] = fake_run
    exec(compile(codes[1].replace("Path('/kaggle/input')", f'Path({str(root/"input")!r})'), 'cell2', 'exec'), ctx)
    assert ctx['state']['status'] == 'environment_prepared'
    assert calls[0][-1] == 'validate'
    exec(compile(codes[2], 'cell3', 'exec'), ctx)
    exec(compile(codes[3], 'cell4', 'exec'), ctx)
    assert ctx['state']['status'] == 'passed' and len(ctx['state']['matches']) == 8
    assert {(r['opponent'],r['color'],r['repeat']) for r in ctx['state']['matches']} == {(o,c,r) for o in ('BenchMark','H4') for c in ('Red','Blue') for r in range(2)}
    # 途中失敗時は既完走結果を保存し、passedにしない。
    ctx['state'].update(status='ready_to_evaluate', matches=[])
    original_out = ctx['OUT']
    ctx['OUT'] = root/'failure'
    ctx['OUT'].mkdir()
    count = [0]
    def failing_run(command, logfile, **kwargs):
        count[0] += 1
        if count[0] == 2:
            raise TimeoutError('fixture timeout')
        return fake_run(command, logfile, **kwargs)
    ctx['run'] = failing_run
    try:
        exec(compile(codes[3], 'cell4_failure', 'exec'), ctx)
        raise AssertionError('failure expected')
    except TimeoutError:
        pass
    saved = json.loads((ctx['OUT']/'summary.json').read_text())
    assert saved['status'] == 'failed' and len(saved['matches']) == 1

    # 終了コード0でもログ/結果が不正なら失敗にする。
    dest = root/'invalid'
    for mode in ('timeout','agent_error','nan','slow','rss','missing'):
        write_match(dest, 'Red')
        rp, mp = dest/'0/validation_results.json', dest/'metrics.json'
        result, metrics = json.loads(rp.read_text()), json.loads(mp.read_text())
        if mode=='timeout': (dest/'match.log').write_text('TimeOut\n')
        if mode=='agent_error': result['details']['0']['blue_error_message']='error'
        if mode=='nan': result['details']['0']['scores']['Red']=float('nan')
        if mode=='slow': metrics['team_action_seconds']['Red']=[3.0]
        if mode=='rss': metrics['peak_rss_bytes']=8*1024**3
        rp.write_text(json.dumps(result))
        mp.write_text(json.dumps(metrics))
        if mode=='missing': rp.unlink()
        try:
            check_result(dest, 'Red')
            raise AssertionError('invalid result accepted: '+mode)
        except (ValueError, FileNotFoundError):
            pass

    # CPUポリシーの型変換・行動検査・重みの厳格な選択を実Gym/スタブ基底で確認。
    package = original_out/'payload/eval/CpuCheckpoint'
    class Base:
        def __init__(self, *args): self.args=args
        def step(self, *args): return None if args[2] else ({'turn':np.int64(2)},)
    torch = types.ModuleType('torch')
    torch.no_grad = contextlib.nullcontext
    torch.cuda = types.SimpleNamespace(is_available=lambda:False)
    torch.set_num_threads = lambda n: None
    standalone = types.ModuleType('ASRCAISim1.plugins.HandyRLUtility.StandaloneHandyRLPolicy')
    standalone.StandaloneHandyRLPolicy = Base
    distribution = types.ModuleType('ASRCAISim1.plugins.HandyRLUtility.distribution')
    distribution.getActionDistributionClass = lambda x: x
    model = types.ModuleType('CpuCheckpoint.R8ContestTorchNNSampleForHandyRL')
    model.R8ContestTorchNNSampleForHandyRL = object
    fake = {'torch':torch, standalone.__name__:standalone, distribution.__name__:distribution, model.__name__:model}
    spec = importlib.util.spec_from_file_location('CpuCheckpoint', package/'__init__.py', submodule_search_locations=[str(package)])
    module = importlib.util.module_from_spec(spec)
    fake['CpuCheckpoint'] = module
    with patch.dict(sys.modules, fake):
        spec.loader.exec_module(module)
        policy = module.getUserPolicy()
        class TurnSpace:
            def __init__(self, n): self.n=n
            def contains(self, value):
                return (isinstance(value, tuple) and len(value)==1 and
                        isinstance(value[0], dict) and type(value[0].get('turn')) is int and
                        0 <= value[0]['turn'] < self.n)
        space = TurnSpace(3)
        result = policy.step(None,0,False,None,'Red1',None,space)
        assert type(result[0]['turn']) is int and json.loads(json.dumps(result))[0]['turn']==2
        assert policy.step(None,0,True,None,'Red1',None,space) is None
        tiny = TurnSpace(1)
        try:
            policy.step(None,0,False,None,'Red1',None,tiny)
            raise AssertionError('invalid action accepted')
        except ValueError:
            pass
        weight_path = package/'Learner-2.pth'
        weight_path.write_bytes(b'wrong')
        try:
            module.getUserPolicy()
            raise AssertionError('wrong checkpoint accepted')
        except ValueError:
            pass
        weight_path.unlink()
        try:
            module.getUserPolicy()
            raise AssertionError('missing checkpoint accepted')
        except FileNotFoundError:
            pass

    # 貼付版は保存版30のInputから一致重みだけを選び、重みなしなら明示停止する。
    lean_root = root/'lean'
    lean_input = lean_root/'input/notebook-output/gpu_smoke_fixture/training/run/policies/checkpoints'
    lean_input.mkdir(parents=True)
    (lean_input/'Learner-2.pth').write_bytes(files['eval/CpuCheckpoint/Learner-2.pth'])
    gpu_root = lean_input.parents[3]
    source_root = gpu_root/'payload'
    repo_source = gpu_root.parent/'defence-ai'
    for name in ('R8ContestPyAgentSample01.py','PyVirtualSimulatorSample.py',
                 'R8ContestTorchNNSampleForHandyRL.py','GenericTorchModelUtil.py','SetTransformer.py'):
        dest = source_root/'module/r8_contest_sample'/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(files['eval/CpuCheckpoint/'+name])
    for name in ('runtime.py','find_distribution.py'):
        dest = source_root/'helpers'/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(files['helpers/'+name])
    for name in ('setup.sh','requirements.txt'):
        dest = source_root/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(files[name])
    factory_src = Path(__file__).resolve().parents[2]/'simulator/sample/scripts/R8Contest/HandyRLSample/configs/R8_contest_agent_ruler_reward_models.json'
    factory_dest = source_root/'sample/configs/R8_contest_agent_ruler_reward_models.json'
    factory_dest.parent.mkdir(parents=True, exist_ok=True)
    factory_dest.write_bytes(factory_src.read_bytes())
    for relative, data in files.items():
        if relative == 'eval/validate.py' or relative.startswith(('eval/src/','eval/common/','eval/Agents/BenchMark/')):
            dest = repo_source/relative.removeprefix('eval/')
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        # H4は実際の保存版30 repoには無い。セル内同梱だけで復元できることを検証する。
    for name in ('smoke_config.yaml','checkpoint_check.json','summary.json'):
        (gpu_root/name).write_bytes((RECOVERED/name).read_bytes())
    lean_ctx = {}
    patched = lean_codes[0].replace("Path('/kaggle/working')", f'Path({str(lean_root)!r})').replace(
        "Path('/kaggle/input')", f'Path({str(lean_root/"input")!r})')
    exec(compile(patched, 'lean_cell1', 'exec'), lean_ctx)
    assert (lean_ctx['REPO']/'CpuCheckpoint/Learner-2.pth').read_bytes() == files['eval/CpuCheckpoint/Learner-2.pth']
    assert {(p.name, p.read_bytes()) for p in (lean_ctx['REPO']/'H4').iterdir()} == {
        (Path(name).name, data) for name,data in files.items() if name.startswith('eval/H4/')}
    assert len(json.loads((lean_ctx['OUT']/'checkpoint_scan.json').read_text())['candidates']) == 1
    no_weight = lean_root/'empty_input'
    no_weight.mkdir()
    try:
        exec(compile(patched.replace(str(lean_root/'input'), str(no_weight)), 'lean_cell1_missing', 'exec'), {})
        raise AssertionError('lean cell accepted missing checkpoint')
    except FileNotFoundError as exc:
        assert '保存版30' in str(exc)

    # 計測ラッパーが評価呼出し・チーム・3秒指定を変えず例外時にも出力する。
    metrics_path = root/'instrumentation.json'
    fight = types.ModuleType('src.fight')
    def original_action(args, time_out):
        assert time_out == 3.0
        return {'action':args[-1]}
    fight.wrap_get_action_from_obs = original_action
    src = types.ModuleType('src')
    src.fight = fight
    affinity_changes = []
    def fake_validate(path, run_name):
        assert path == 'validate.py' and run_name == '__main__'
        assert sys.argv == ['validate.py','--time-out','3.0']
        for team in ('Red','Blue'):
            assert fight.wrap_get_action_from_obs((team,), 3.0) == {'action':team}
        raise RuntimeError('fixture validation error')
    with patch.dict(sys.modules, {'src':src, 'src.fight':fight}), \
         patch.object(sys, 'argv', ['validate_instrumented.py', str(metrics_path),'--time-out','3.0']), \
         patch.object(validate_instrumented.os, 'sched_getaffinity', return_value={0,1,2,3}, create=True), \
         patch.object(validate_instrumented.os, 'sched_setaffinity', side_effect=lambda pid,cores: affinity_changes.append(cores), create=True), \
         patch.object(validate_instrumented.runpy, 'run_path', side_effect=fake_validate):
        try:
            validate_instrumented.main()
            raise AssertionError('validation exception swallowed')
        except RuntimeError as exc:
            assert str(exc) == 'fixture validation error'
    metrics = json.loads(metrics_path.read_text())
    assert affinity_changes == [[0,1,2,3]]
    assert all(len(metrics['team_action_seconds'][c])==1 for c in ('Red','Blue'))
    assert metrics['includes_first_model_load'] and metrics['peak_rss_bytes'] > 0
print('PASS: payload/config provenance; compact paste cells and external checkpoint; 4 cells with fixtures; 8 matches; partial failure; 6 invalid results; native actions; strict checkpoint. Real simulator/torch inference remains for Kaggle.')
