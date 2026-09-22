"""実回収物を使うセル連結fixture。シミュレータ・torch・Rayは起動しない。"""
import json
from pathlib import Path
import shutil
import tempfile
import time
from build_notebook import build, CPU, GPU, ROOT

codes, files = build()
with tempfile.TemporaryDirectory() as temp:
    temp = Path(temp)
    inputs = temp/'input'
    inputs.mkdir()
    # 必要なInputは重みだけ。clone・H4・payloadがなくても成功する。
    short = CPU/'payload/eval/CpuCheckpoint/Learner-2.pth'
    long_check = json.loads((GPU/'checkpoint_check.json').read_text())
    long = GPU/long_check['checkpoint']
    (inputs/'long').mkdir()
    (inputs/'long/Learner-50.pth').symlink_to(long)
    (inputs/'short').mkdir()
    (inputs/'short/Learner-2.pth').symlink_to(short)
    (inputs/'alias').symlink_to(inputs/'long',target_is_directory=True)
    (inputs/'loop').symlink_to(inputs,target_is_directory=True)
    working = temp/'working'
    working.mkdir()
    first = codes[0].replace("os.walk('/kaggle/input',",f"os.walk({str(inputs)!r},").replace("OUT = Path('/kaggle/working')",f"OUT = Path({str(working)!r})")
    ns = {}
    exec(first,ns)
    assert len(ns['state']['checkpoint_sources'])==2
    for model in ('CpuCheckpoint','CpuShort'):
        folder = ns['REPO']/model
        spec = json.loads((folder/'checkpoint.json').read_text())
        assert ns['hashlib'].sha256((folder/'model.pth').read_bytes()).hexdigest()==spec['sha256']
        for p in folder.glob('*.py'):
            compile(p.read_text(),str(p),'exec')
    calls = []
    def setup_run(command, logfile, **kwargs):
        calls.append(command)
        logfile.write_text('fixture only\n')
        return 0.1
    ns['run'] = setup_run
    def distribution(*args):
        dist = temp/'dist'
        dist.mkdir(exist_ok=True)
        return dist
    ns['select_distribution'] = distribution
    original_wheels = ns['WHEEL_HASHES']
    ns['WHEEL_HASHES'] = {}  # wheel検証本体は既存実装を維持。ここではインストール呼出しのみ検証。
    exec(codes[1],ns)
    ns['WHEEL_HASHES'] = original_wheels
    exec(codes[2],ns)
    assert ns['state']['status']=='ready_to_evaluate'
    assert any('torch==2.7.0+cpu' in c for c in calls)
    assert {c[-1] for c in calls if 'check_environment.py' in c[1]}=={'CpuCheckpoint','CpuShort'}
    def match_run(command, logfile, **kwargs):
        assert kwargs['timeout']==600
        assert command[command.index('--time-out')+1]=='3.0'
        assert command[command.index('--memory-limit')+1]=='7.5'
        color = command[command.index('--color')+1]
        opponent = command[command.index('--opponent-module-path')+1].split('/')[-1]
        source = CPU/'matches'/f'0_{opponent}_{color}'
        dest = logfile.parent
        shutil.copytree(source/'0',dest/'0')
        shutil.copy2(source/'metrics.json',dest/'metrics.json')
        shutil.copy2(source/'match.log',logfile)
        return 0.1
    ns['run'] = match_run
    exec(codes[3],ns)
    assert ns['state']['status']=='passed' and len(ns['state']['matches'])==80
    report = json.loads((ns['OUT']/'aggregate.json').read_text())
    assert all(v['n']==20 for k,v in report['groups'].items() if k.endswith('/all'))
    assert all(v['delta']==0 for v in report['comparisons'].values())
    # 時間不足は0戦でも成功にならない。
    ns['state'].update(status='ready_to_evaluate',matches=[])
    ns['DEADLINE'] = time.monotonic()+60
    exec(codes[3],ns)
    assert ns['state']['status']=='budget_exhausted'
    # 途中例外を握りつぶさず、既完走結果は保存する。
    ns['state'].update(status='ready_to_evaluate',matches=[])
    ns['DEADLINE'] = time.monotonic()+3600
    ns['OUT'] = temp/'failure'
    ns['OUT'].mkdir()
    def failing(*args,**kwargs):
        if len(ns['state']['matches'])==1:
            raise TimeoutError('fixture timeout')
        return match_run(*args,**kwargs)
    ns['run'] = failing
    try:
        exec(codes[3],ns)
        raise AssertionError('exception swallowed')
    except TimeoutError:
        pass
    assert ns['state']['status']=='failed' and len(ns['state']['matches'])==1
    # 欠落/不一致重みは準備段階で拒否。
    (inputs/'long/Learner-50.pth').unlink()
    for corrupt in (False,True):
        if corrupt:
            (inputs/'long/Learner-50.pth').write_bytes(b'wrong weight')
        bad = {}
        try:
            exec(first,bad)
            raise AssertionError('missing/corrupt accepted')
        except FileNotFoundError:
            assert bad['state']['status']=='failed'
    # 実回収ログを使う検査器の異常拒否。
    broken = temp/'broken'
    shutil.copytree(CPU/'matches/0_H4_Red',broken)
    with (broken/'match.log').open('a') as f:
        f.write('\nTimeOut\n')
    try:
        ns['check_result'](broken,'Red')
        raise AssertionError('timeout accepted')
    except ValueError:
        pass
assert (ROOT/'kaggle_nb/notebooks/cpu_duration_eval.ipynb').stat().st_size < 1_000_000
print('PASS: actual input weights, aliases/cycle, missing/corrupt rejection, four cells, 80 balanced matches, budget/failure retention, timeout rejection')
