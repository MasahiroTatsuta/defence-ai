"""回収済み重みを同梱したCPU検証Notebook。生成物はGit対象外。"""
import ast
import base64
import hashlib
import io
import json
from pathlib import Path
import zipfile

import yaml

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
SMOKE = ROOT/'experiments/2026-09-17_gpu-smoke'
RECOVERED = SMOKE/'recovered/gpu_smoke_20260918T022512Z_4862d4'
OUT = ROOT/'checkpoints/2026-09-18_cpu-checkpoint'

def build():
    summary = json.loads((RECOVERED/'summary.json').read_text())
    check = summary['checkpoint_check']
    weight = (RECOVERED/check['checkpoint']).read_bytes()
    assert hashlib.sha256(weight).hexdigest() == check['sha256']
    original = json.loads((RECOVERED/'defence-ai.ipynb').read_text())
    archive = None
    for cell in original['cells']:
        if cell['cell_type'] != 'code':
            continue
        for node in ast.parse(''.join(cell['source'])).body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id=='ARCHIVE_B64' for t in node.targets):
                archive = zipfile.ZipFile(io.BytesIO(base64.b64decode(ast.literal_eval(node.value))))
    assert archive is not None
    for name, digest in summary['source_sha256'].items():
        assert hashlib.sha256(archive.read(name)).hexdigest() == digest
    files = {}
    for name in ('R8ContestPyAgentSample01.py', 'PyVirtualSimulatorSample.py',
                 'R8ContestTorchNNSampleForHandyRL.py', 'GenericTorchModelUtil.py', 'SetTransformer.py'):
        files['eval/CpuCheckpoint/'+name] = archive.read('module/r8_contest_sample/'+name)
    factory = json.loads(archive.read('sample/configs/R8_contest_agent_ruler_reward_models.json'))
    agent = factory['Factory']['Agent']['MyAgentSample01S']
    assert agent['class'] == 'r8_contest_sample.R8ContestPyAgentSample01'
    config = yaml.safe_load((RECOVERED/'smoke_config.yaml').read_text())
    model = config['policy_config']['Learner']['model_config']
    assert model['use_lstm'] and agent['config']['maxParentNum'] == 1
    for name, obj in [('agent_config.json', agent['config']), ('model_config.json', model),
                      ('checkpoint.json', check), ('args.json', {})]:
        files['eval/CpuCheckpoint/'+name] = (json.dumps(obj, indent=2)+'\n').encode()
    files['eval/CpuCheckpoint/Learner-2.pth'] = weight
    files['eval/CpuCheckpoint/__init__.py'] = (HERE/'agent_init.py').read_bytes()
    files['eval/validate.py'] = (ROOT/'validate.py').read_bytes()
    for directory in ('src', 'common', 'Agents/BenchMark'):
        for p in sorted((ROOT/directory).rglob('*')):
            if p.suffix in ('.py', '.json') and '__pycache__' not in p.parts:
                files['eval/'+str(p.relative_to(ROOT))] = p.read_bytes()
    h4 = ROOT/'experiments/2026-09-15_h4-confirmation/recovered/h4_confirm_20260915T051504Z_c189c9/B_h4'
    for p in sorted(h4.iterdir()):
        if p.is_file() and p.suffix in ('.py', '.json'):
            files['eval/H4/'+p.name] = p.read_bytes()
    for name in ('runtime.py', 'find_distribution.py'):
        files['helpers/'+name] = (SMOKE/name).read_bytes()
    for name in ('check_environment.py', 'check_result.py', 'validate_instrumented.py'):
        files['helpers/'+name] = (HERE/name).read_bytes()
    files['setup.sh'] = archive.read('setup.sh')
    files['requirements.txt'] = archive.read('requirements.txt')
    hashes = {name:hashlib.sha256(data).hexdigest() for name,data in files.items()}
    blob = io.BytesIO()
    with zipfile.ZipFile(blob, 'w', compression=zipfile.ZIP_DEFLATED) as z:
        for name, data in files.items():
            info = zipfile.ZipInfo(name, date_time=(2026,9,18,0,0,0))
            info.compress_type = zipfile.ZIP_DEFLATED
            z.writestr(info, data)
    packed = base64.b64encode(blob.getvalue()).decode()
    cell1 = '''import base64, hashlib, io, json, os, sys, time, uuid, zipfile
from pathlib import Path
from datetime import datetime, timezone
STARTED = time.monotonic()
DEADLINE = STARTED + 3*3600
OUT = Path('/kaggle/working') / ('cpu_checkpoint_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '_' + uuid.uuid4().hex[:6])
OUT.mkdir()
PAYLOAD = OUT/'payload'
PAYLOAD.mkdir()
'''
    cell1 += f'ARCHIVE_B64 = {packed!r}\nSOURCE_HASHES = {hashes!r}\nWHEEL_HASHES = {summary["wheel_sha256"]!r}\n'
    cell1 += '''with zipfile.ZipFile(io.BytesIO(base64.b64decode(ARCHIVE_B64))) as z:
    assert set(z.namelist()) == set(SOURCE_HASHES)
    for name, digest in SOURCE_HASHES.items():
        data = z.read(name)
        assert hashlib.sha256(data).hexdigest() == digest, name
        dest = PAYLOAD/name
        assert dest.resolve().is_relative_to(PAYLOAD.resolve())
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
sys.path.insert(0, str(PAYLOAD/'helpers'))
from runtime import run, save
from find_distribution import select_distribution
from check_result import check_result
REPO = PAYLOAD/'eval'
state = dict(status='preparing', source_sha256=SOURCE_HASHES, wheel_sha256=WHEEL_HASHES,
             checkpoint=json.loads((REPO/'CpuCheckpoint/checkpoint.json').read_text()),
             planned_matches=8, matches=[])
save(OUT/'summary.json', state)
print('回収済み重みと評価コードを展開:', OUT)
'''
    cell2 = '''import tempfile
try:
    dist = select_distribution(Path('/kaggle/input'), WHEEL_HASHES, OUT/'distribution_scan.json')
    overlay = Path(tempfile.mkdtemp(prefix='cpu_checkpoint_dist_'))
    for name, digest in WHEEL_HASHES.items():
        assert hashlib.sha256((dist/name).read_bytes()).hexdigest() == digest
        (overlay/name).symlink_to(dist/name)
    (overlay/'requirements.txt').write_bytes((PAYLOAD/'requirements.txt').read_bytes())
    constraints = overlay/'constraints.txt'
    constraints.write_text('numpy==1.26.4\\ntorch==2.7.0\\npandas==2.1.4\\nscikit-learn==1.6.1\\nlightgbm==4.5.0\\nopencv-python-headless==4.11.0.86\\nray==2.46.0\\n')
    env = dict(os.environ, DIST_DIR=str(overlay), VENV_DIR='/tmp/cpu_checkpoint_venv310',
               REPO_DIR=str(REPO), PIP_CONSTRAINT=str(constraints), CUDA='0', CUDA_VISIBLE_DEVICES='',
               OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1',
               PYTHONPATH=os.pathsep.join([str(REPO), str(PAYLOAD/'helpers')]))
    run(['bash',str(PAYLOAD/'setup.sh'),'validate'], OUT/'setup.log',
        timeout=45*60, deadline=DEADLINE, cwd=REPO, env=env)
    PY = '/tmp/cpu_checkpoint_venv310/bin/python'
    # 同じ2.7.0のCUDAビルドが先に入った場合も、CPUビルドへ明示的に揃える。
    run([PY,'-m','pip','install','torch==2.7.0+cpu','--index-url','https://download.pytorch.org/whl/cpu'],
        OUT/'cpu_torch.log', timeout=10*60, deadline=DEADLINE, env=env)
    run([PY,'-m','pip','check'], OUT/'pip_check.log', timeout=120, deadline=DEADLINE, env=env)
    run([PY,'-m','pip','freeze'], OUT/'installed_packages.txt', timeout=120, deadline=DEADLINE, env=env)
    state['status']='environment_prepared'
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
'''
    cell3 = '''assert state['status']=='environment_prepared'
try:
    run([PY,str(PAYLOAD/'helpers/check_environment.py'),str(OUT/'environment_check.json')],
        OUT/'environment_check.log', timeout=300, deadline=DEADLINE, cwd=REPO, env=env)
    state['status']='ready_to_evaluate'
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
'''
    cell4 = '''assert state['status']=='ready_to_evaluate'
state['status']='evaluating'
save(OUT/'summary.json', state)
try:
    for repeat in range(2):
        for label, opponent in [('BenchMark','Agents/BenchMark'), ('H4','H4')]:
            for color in ('Red','Blue'):
                dest = OUT/'matches'/f'{repeat}_{label}_{color}'
                dest.mkdir(parents=True)
                state['active_match']=str(dest.relative_to(OUT))
                save(OUT/'summary.json', state)
                elapsed = run([PY,str(PAYLOAD/'helpers/validate_instrumented.py'),str(dest/'metrics.json'),
                    '--myagent-module-path','CpuCheckpoint','--opponent-module-path',opponent,
                    '--color',color,'--num-validation','1','--make-log','0',
                    '--time-out','3.0','--memory-limit','7.5','--result-dir',str(dest)],
                    dest/'match.log', timeout=10*60, deadline=DEADLINE, cwd=REPO, env=env)
                result = check_result(dest, color)
                result.update(opponent=label, repeat=repeat, elapsed_seconds=elapsed,
                              directory=str(dest.relative_to(OUT)))
                state['matches'].append(result)
                save(OUT/'summary.json', state)
                print('完走',len(state['matches']),'/ 8:',label,color,
                      'score=',round(result['score'],4),
                      '行動最大秒=',round(result['max_team_action_seconds'],4))
    assert len(state['matches']) == state['planned_matches']
    state.update(status='passed',note='CPU対戦疎通のみ。8戦では強さや採用を判断しない。オフライン最終検査は未実施。')
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    state['elapsed_seconds']=time.monotonic()-STARTED
    save(OUT/'summary.json', state)
    print('結果:',state['status'],'完走:',len(state['matches']),'保存先:',OUT)
'''
    intro = (HERE/'plan.md').read_text()
    nb = dict(nbformat=4, nbformat_minor=4, metadata={'kernelspec': {'display_name':'Python 3', 'language':'python', 'name':'python3'}},
              cells=[dict(cell_type='markdown', metadata={}, source=intro.splitlines(True))])
    md = intro
    for i, code in enumerate((cell1,cell2,cell3,cell4),1):
        compile(code, f'cell{i}', 'exec')
        nb['cells'].append(dict(cell_type='code', metadata={}, execution_count=None, outputs=[], source=code.splitlines(True)))
        md += f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT/'cpu_checkpoint_eval.ipynb').write_text(json.dumps(nb, ensure_ascii=False, indent=1)+'\n')
    (OUT/'cpu_checkpoint_eval_cells.md').write_text(md)
    (HERE/'payload_manifest.json').write_text(json.dumps(dict(source_sha256=hashes, wheel_sha256=summary['wheel_sha256'],
        source_run=RECOVERED.name, checkpoint_sha256=check['sha256']), indent=2)+'\n')
    print('Generated', OUT, 'payload bytes', len(blob.getvalue()), 'files',len(files))
    return nb, files

if __name__ == '__main__':
    build()
