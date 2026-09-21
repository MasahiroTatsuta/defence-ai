"""実Rayを起動せず、入力・4セル・設定差分・時間切れ判定を検証する。"""
import ast
import base64
import copy
import io
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch
import zipfile
import yaml

from build_notebook import build, OLD, ROOT
from verify_duration import check_duration

nb = build()
codes = [''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
old = json.loads((OLD/'defence-ai.ipynb').read_text())
packed = None
for cell in old['cells']:
    if cell['cell_type'] != 'code': continue
    for node in ast.parse(''.join(cell['source'])).body:
        if isinstance(node,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='ARCHIVE_B64' for t in node.targets):
            packed = ast.literal_eval(node.value)
assert packed
with tempfile.TemporaryDirectory() as td:
    root = Path(td)
    source = root/'input/notebook_output'/OLD.name
    payload = source/'payload'
    payload.mkdir(parents=True)
    with zipfile.ZipFile(io.BytesIO(base64.b64decode(packed))) as z:
        z.extractall(payload)
    (source/'summary.json').write_bytes((OLD/'summary.json').read_bytes())
    (root/'input/alias').symlink_to(source.parent, target_is_directory=True)
    (root/'input/simulator').symlink_to(ROOT/'dist', target_is_directory=True)
    scope = {}
    first = codes[0].replace("Path('/kaggle/working')",f'Path({td!r})').replace("'/kaggle/input'",repr(str(root/'input')))
    with patch('subprocess.run'):
        exec(compile(first,'cell1','exec'),scope)
    assert scope['SOURCE_HASHES'] != scope['BASE_SOURCE_HASHES']
    assert len(scope['BASE_SOURCE_HASHES']) == 46
    sys.path.insert(0,str(scope['PAYLOAD']/'helpers'))
    # 呼出し順・実設定生成を通し、インストール/シミュレータ/torchだけを置換。
    from smoke_config import make_config
    base = yaml.safe_load((scope['PAYLOAD']/'sample/R8_contest_open_sample_S_phase2.yaml').read_text())
    original = copy.deepcopy(base)
    calls = []
    def fake_run(command, logfile, **kwargs):
        calls.append((command, kwargs))
        logfile.write_text('fixture\n')
        if 'prepare_training.py' in str(command):
            script = scope['PAYLOAD']/'helpers/prepare_training.py'
            namespace = {'__name__':'fixture'}
            exec(compile(script.read_text(),str(script),'exec'),namespace)
            config = namespace['prepare'](scope['OUT'],scope['PAYLOAD']/'sample')
            expected = make_config(base, scope['OUT']/'training')
            expected['train_args']['Learner'].update(epochs=-1,time_limit=21600)
            assert config==expected and base==original
        if 'launch_training.py' in str(command):
            assert kwargs['timeout']==25200 and kwargs['deadline']==scope['SMOKE_DEADLINE']-300
            assert scope['SMOKE_DEADLINE']-scope['SMOKE_STARTED']==28800
            assert Path(command[-1]).name=='training_config.yaml' and Path(command[-1]).exists()
            logfile.write_text('elapsedTime 21650.0 sec.\nTime limit reached.\n')
            dest = scope['OUT']/'training/fixture/policies/checkpoints/Learner-30.pth'
            dest.parent.mkdir(parents=True)
            dest.write_bytes(b'fixture, not real torch')
        if 'verify_duration.py' in str(command):
            assert kwargs['env']['CUDA_VISIBLE_DEVICES']==''
            result = check_duration((scope['OUT']/'training.log').read_text(),
                                    dict(status='passed',epoch=30,generated_matches=130,optimizer_updates=12345))
            (scope['OUT']/'checkpoint_check.json').write_text(json.dumps(result))
        return 0.1
    scope['run'] = fake_run
    second = codes[1].replace("Path('/kaggle/input')", f'Path({str(root/"input")!r})')
    for i,code in enumerate((second,codes[2],codes[3]),2):
        exec(compile(code,f'cell{i}','exec'),scope)
    assert scope['state']['status']=='passed' and len(scope['state']['saved_checkpoints'])==1
    assert len(calls)==7
    # 学習プロセス時間切れを成功にせず、既存checkpoint一覧と理由を残す。
    scope['state']['status']='ready_to_train'
    def timeout(*args,**kwargs): raise TimeoutError('fixture watchdog timeout')
    scope['run']=timeout
    try:
        exec(compile(codes[3],'timeout_cell4','exec'),scope)
        raise AssertionError('timeout swallowed')
    except TimeoutError:
        pass
    saved = json.loads((scope['OUT']/'summary.json').read_text())
    assert saved['status']=='failed' and saved['saved_checkpoints'] and 'timeout' in saved['reason']
    # 入力欠落とソース破損を環境構築前に拒否。
    empty = root/'empty'
    empty.mkdir()
    with patch('subprocess.run'):
        try:
            exec(compile(first.replace(repr(str(root/'input')),repr(str(empty))),'missing','exec'),{})
            raise AssertionError('missing input accepted')
        except FileNotFoundError:
            pass
        (payload/'helpers/runtime.py').write_text('corrupt')
        try:
            exec(compile(first,'corrupt','exec'),{})
            raise RuntimeError('corrupt source accepted')
        except AssertionError as exc:
            assert str(exc)=='helpers/runtime.py'

for log, epoch, matches in [('',30,130),('elapsedTime 100.0 sec.\nTime limit reached.',30,130),
                            ('elapsedTime 21601.0 sec.\nTime limit reached.',2,130),
                            ('elapsedTime 21601.0 sec.\nTime limit reached.',30,14)]:
    try:
        check_duration(log,dict(epoch=epoch,generated_matches=matches))
        raise AssertionError('incomplete training accepted')
    except ValueError:
        pass
print('PASS: 4-cell fixtures, exact two-setting change, 8h budget, checkpoint retention on timeout, input integrity, duration checks. Real GPU run pending.')
