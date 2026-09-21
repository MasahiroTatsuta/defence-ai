# 6時間GPU学習：学習時間延長の試験

GPU2 epoch疎通とCPU8戦完走を確認済み。次は学習時間を6時間へ延長する。
疎通と同じ初期設定（seed 0、初期重みなし）から開始。以前の2 epochの続きの再開ではない。
モデル・観測・報酬・ワーカー2・バッチ4・更新周期4・リプレイ容量は疎通と同じ。
この試験では時間の効果を見て、その後に学習設定を検討する。H4は引き続き比較基準。

1. `defence-ai2` にこのNotebookをインポート、またはコード4セルを全置換。
2. AcceleratorはGPU T4（T4×2でも使用は1基）、InternetはOn。
3. Inputは `masahirotatsuta/asrc-simulator-dist` と `masahirotatsuta/defence-ai` 保存版30 Output。
4. Save & Run All。GitHub Token・push不要。

学習内部の時間目標は6時間。終了判定は更新時なので少し超過する。
学習プロセスの監視上限7時間、Notebook全体8時間、環境構築45分上限。
ユーザーの9時間制限に1時間の余裕を取り、停止時は子孫プロセスも終了する。
Kaggle自体による強制終了・切断まで防げるものではない。

1 epochごとに番号付き重みを保存。最後にCPUで重みの有限値・実更新・学習ログを検査する。
6時間の正常終了、epoch 3以上、生成試合14超、有限loss・重みが揃った場合だけpassedとする。
失敗や時間切れはfailedとして理由と保存済みcheckpoint一覧をsummary.jsonへ記録する。
生成先は `gpu_duration_<日時>_<識別子>/`。成功後にCPUでBenchMark/H4との対戦評価を行う。
GPU学習中の自己対戦スコアを、評価用スコアやH4に対する強さとは扱わない。

## セル1

```python
import hashlib, json, os, shutil, subprocess, sys, tempfile, time, uuid
from pathlib import Path
from datetime import datetime, timezone
SMOKE_STARTED = time.monotonic()
SMOKE_DEADLINE = SMOKE_STARTED + 8*3600
subprocess.run(['nvidia-smi','--query-gpu=name','--format=csv,noheader'], check=True, timeout=30)
OUT = Path('/kaggle/working') / ('gpu_duration_' + datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '_' + uuid.uuid4().hex[:6])
OUT.mkdir()
PAYLOAD = OUT/'payload'
PAYLOAD.mkdir()
MANIFEST_SHA256 = 'f088874291f1c4d3a9302d2672821445977a5ad5cc3d85573f56a1dbef3caf6b'
HELPERS = {'prepare_training.py': '"""実行済み疎通設定から学習時間だけを延長する。"""\nimport json\nfrom pathlib import Path\nimport sys\nimport yaml\nfrom smoke_config import make_config\n\ndef prepare(out, sample):\n    base = yaml.safe_load((sample/\'R8_contest_open_sample_S_phase2.yaml\').read_text())\n    config = make_config(base, out/\'training\')\n    config[\'train_args\'][\'Learner\'].update(epochs=-1, time_limit=6*3600)\n    (out/\'training_config.yaml\').write_text(yaml.safe_dump(config, sort_keys=False))\n    (out/\'experiment.json\').write_text(json.dumps(dict(\n        experiment=\'six_hour_duration\', starts_from=\'fresh initialization; seed 0\',\n        changes_from_smoke={\'epochs\':-1,\'time_limit\':21600},\n        training_target_seconds=21600, training_watchdog_seconds=25200,\n        notebook_budget_seconds=28800, checkpoint_interval_epochs=1,\n        note=\'学習時間延長の試験。バッチ4・更新周期4を維持。性能は次のCPU評価で確認する。\'),\n        ensure_ascii=False, indent=2))\n    return config\n\nif __name__ == \'__main__\':\n    prepare(Path(sys.argv[1]).resolve(), Path.cwd())\n', 'verify_duration.py': '"""正常な6時間終了・実更新・保存重みを照合する。"""\nimport json\nfrom pathlib import Path\nimport re\nimport sys\n\ndef check_duration(log, report):\n    elapsed = [float(x) for x in re.findall(r\'elapsedTime ([0-9.]+) sec\\.\', log)]\n    if \'Time limit reached.\' not in log or not elapsed or max(elapsed) < 21600:\n        raise ValueError(\'6時間の学習完了を確認できません。途中保存重みは残っています。\')\n    if report[\'epoch\'] < 3 or report[\'generated_matches\'] <= 14:\n        raise ValueError(\'疎通時より多い学習エポック・試合生成を確認できません。\')\n    return dict(report, target_epochs=None, reached_target=True,\n                training_elapsed_seconds=max(elapsed), target_training_seconds=21600,\n                note=\'6時間学習の終了・有限重み確認。CPU対戦性能は未評価。\')\n\ndef main():\n    from verify_checkpoint import verify\n    out = Path(sys.argv[1]).resolve()\n    try:\n        report = check_duration((out/\'training.log\').read_text(), verify(out))\n    except Exception as exc:\n        (out/\'checkpoint_check.json\').write_text(json.dumps(dict(status=\'failed\', reason=str(exc)), ensure_ascii=False, indent=2))\n        raise\n    (out/\'checkpoint_check.json\').write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False))\n    print(json.dumps(report, ensure_ascii=False, indent=2))\n\nif __name__ == \'__main__\':\n    main()\n'}
# Inputの別名・symlinkを辿り、同一実体の循環を防ぐ。
seen, candidates = set(), []
for directory, subdirs, names in os.walk('/kaggle/input', followlinks=True):
    stat = os.stat(directory)
    identity = (stat.st_dev, stat.st_ino)
    if identity in seen:
        subdirs[:] = []
        continue
    seen.add(identity)
    if Path(directory).name == 'gpu_smoke_20260918T022512Z_4862d4' and 'summary.json' in names:
        candidates.append(Path(directory))
source = None
for candidate in sorted(candidates):
    data = json.loads((candidate/'summary.json').read_text())
    manifest = {k:data[k] for k in ('source_sha256','wheel_sha256')}
    if data['status']=='passed' and hashlib.sha256(json.dumps(manifest,sort_keys=True,separators=(',',':')).encode()).hexdigest()==MANIFEST_SHA256:
        source = candidate
        break
if source is None:
    raise FileNotFoundError('Inputにdefence-aiの保存版30 Outputを追加してください。固定ソースを確認できません。')
SOURCE_HASHES, WHEEL_HASHES = manifest['source_sha256'], manifest['wheel_sha256']
for name, digest in SOURCE_HASHES.items():
    src, dest = source/'payload'/name, PAYLOAD/name
    assert src.resolve().is_relative_to((source/'payload').resolve())
    assert dest.resolve().is_relative_to(PAYLOAD.resolve())
    content = src.read_bytes()
    assert hashlib.sha256(content).hexdigest()==digest, name
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(content)
BASE_SOURCE_HASHES = dict(SOURCE_HASHES)
for name, content in HELPERS.items():
    (PAYLOAD/'helpers'/name).write_text(content)
    SOURCE_HASHES['helpers/'+name] = hashlib.sha256(content.encode()).hexdigest()
sys.path.insert(0, str(PAYLOAD/'helpers'))
from runtime import run, save
from find_distribution import select_distribution
REPO = PAYLOAD/'sample'
state = dict(status='preparing', source_run=source.name, base_manifest_sha256=MANIFEST_SHA256,
             base_source_sha256=BASE_SOURCE_HASHES, source_sha256=SOURCE_HASHES, wheel_sha256=WHEEL_HASHES,
             training_target_seconds=21600, notebook_budget_seconds=28800)
save(OUT/'summary.json', state)
print('6時間学習の保存先:', OUT)
```

## セル2

```python
try:
    # 旧Datasetのwheelは同一。依存指定だけ更新版へ置換した一時ディレクトリを使用。
    dist = select_distribution(Path('/kaggle/input'), WHEEL_HASHES, OUT/'distribution_scan.json')
    save(OUT/'dataset_requirements.json',{'original':(dist/'requirements.txt').read_text(),
                                        'effective':(PAYLOAD/'requirements.txt').read_text()})
    overlay = Path(tempfile.mkdtemp(prefix='gpu_smoke_dist_'))
    for name,digest in WHEEL_HASHES.items():
        wheel = dist/name
        assert hashlib.sha256(wheel.read_bytes()).hexdigest()==digest, f'配布wheel不一致: {name}'
        (overlay/name).symlink_to(wheel)
    (overlay/'requirements.txt').write_bytes((PAYLOAD/'requirements.txt').read_bytes())
    constraints = overlay/'constraints.txt'
    constraints.write_text('numpy==1.26.4\ntorch==2.7.0\npandas==2.1.4\nscikit-learn==1.6.1\nlightgbm==4.5.0\nopencv-python-headless==4.11.0.86\nray==2.46.0\n')
    env = dict(os.environ, DIST_DIR=str(overlay), VENV_DIR='/tmp/gpu_duration_venv310',
               REPO_DIR=str(REPO), PIP_CONSTRAINT=str(constraints), CUDA='1',
               OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1')
    run(['bash',str(PAYLOAD/'setup.sh'),'train'],OUT/'setup.log',timeout=45*60,deadline=SMOKE_DEADLINE,cwd=REPO,env=env)
    PY = '/tmp/gpu_duration_venv310/bin/python'
    env['PYTHONPATH'] = os.pathsep.join(str(PAYLOAD/p) for p in ('sample','module','helpers'))
    run([PY,'-m','pip','check'],OUT/'pip_check.log',timeout=120,deadline=SMOKE_DEADLINE,env=env)
    run([PY,'-m','pip','freeze'],OUT/'installed_packages.txt',timeout=120,deadline=SMOKE_DEADLINE,env=env)
    state['status']='environment_prepared'
except Exception as exc:
    state.update(status='failed',reason=str(exc))
    raise
finally:
    save(OUT/'summary.json',state)
print('保存先:',OUT)
```

## セル3

```python
try:
    run([PY,str(PAYLOAD/'helpers/environment_check.py'),str(OUT)],OUT/'environment_check.log',
        timeout=300,deadline=SMOKE_DEADLINE,cwd=PAYLOAD/'sample',env=env)
    run([PY,str(PAYLOAD/'helpers/prepare_training.py'),str(OUT)],OUT/'prepare.log',
        timeout=120,deadline=SMOKE_DEADLINE,cwd=PAYLOAD/'sample',env=env)
    state['status']='ready_to_train'
except Exception as exc:
    state.update(status='failed',reason=str(exc))
    raise
finally:
    save(OUT/'summary.json',state)
```

## セル4

```python
assert state['status']=='ready_to_train'
state['status']='training'
save(OUT/'summary.json', state)
try:
    run([PY,'-u',str(PAYLOAD/'helpers/launch_training.py'),str(OUT/'training_config.yaml')],
        OUT/'training.log', timeout=7*3600, deadline=SMOKE_DEADLINE-5*60, cwd=PAYLOAD/'sample', env=env)
    cpu_env = dict(env, CUDA_VISIBLE_DEVICES='')
    run([PY,str(PAYLOAD/'helpers/verify_duration.py'),str(OUT)], OUT/'checkpoint_check.log',
        timeout=240, deadline=SMOKE_DEADLINE, cwd=PAYLOAD/'sample', env=cpu_env)
    report = json.loads((OUT/'checkpoint_check.json').read_text())
    assert report['status']=='passed' and report['reached_target']
    state.update(status='passed', checkpoint_check=report)
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    state['elapsed_seconds']=time.monotonic()-SMOKE_STARTED
    state['saved_checkpoints'] = sorted(str(p.relative_to(OUT)) for p in OUT.glob('training/*/policies/checkpoints/Learner-*.pth'))
    save(OUT/'summary.json', state)
    print('結果:',state['status'],'保存重み:',len(state['saved_checkpoints']),'保存先:',OUT)
```
