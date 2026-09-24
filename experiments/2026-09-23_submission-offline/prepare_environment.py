"""Notebook cell 2: 評価指定版を揃え、既知のmetadata矛盾は次セルで限定検査する。"""
import tempfile

assert state['status'] == 'zip_prepared'
try:
    assert Path('/usr/bin/python3.10').is_file()
    assert not VENV.exists(), '新しいCPUセッションで実行してください'
    # Notebookホストのinline表示用backendを、別venvへ持ち込まない。
    bootstrap = dict(os.environ, MPLBACKEND='Agg')
    bootstrap.pop('PIP_CONSTRAINT', None)
    bootstrap.pop('PIP_REQUIREMENT', None)
    run([sys.executable, '-m', 'pip', 'install', 'virtualenv'], OUT/'virtualenv_install.log',
        timeout=600, deadline=DEADLINE, env=bootstrap)
    run([sys.executable, '-m', 'virtualenv', '-p', '/usr/bin/python3.10', str(VENV)], OUT/'virtualenv.log',
        timeout=180, deadline=DEADLINE, env=bootstrap)
    PY = str(VENV/'bin/python')
    run([PY, '-m', 'pip', 'install', 'tensorflow==2.13.0', 'protobuf==4.25.8'], OUT/'tensorflow_install.log',
        timeout=30*60, deadline=DEADLINE, env=bootstrap)
    dist = select_distribution(Path('/kaggle/input'), SPEC['wheel_sha256'], OUT/'distribution_scan.json')
    overlay = Path(tempfile.mkdtemp(prefix='submission_dist_'))
    for name, expected in SPEC['wheel_sha256'].items():
        assert sha(dist/name) == expected
        (overlay/name).symlink_to(dist/name)
    (overlay/'requirements.txt').write_bytes((PAYLOAD/'requirements.txt').read_bytes())
    constraints = overlay/'constraints.txt'
    constraints.write_text('numpy==1.26.4\ntorch==2.7.0\npandas==2.1.4\nscikit-learn==1.6.1\n'
        'lightgbm==4.5.0\nopencv-python-headless==4.11.0.86\nray==2.46.0\n'
        'tensorflow==2.13.0\nprotobuf==4.25.8\ntyping-extensions==4.15.0\n')
    env = dict(bootstrap, DIST_DIR=str(overlay), VENV_DIR=str(VENV), REPO_DIR=str(REPO),
        PIP_CONSTRAINT=str(constraints), CUDA='0', CUDA_VISIBLE_DEVICES='', WITH_TF='0',
        OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1',
        PYTHONDONTWRITEBYTECODE='1', PYTHONPATH=os.pathsep.join([str(REPO), str(HELPERS)]))
    run(['bash', str(PAYLOAD/'setup.sh'), 'validate'], OUT/'setup.log',
        timeout=45*60, deadline=DEADLINE, env=env, cwd=REPO)
    run([PY, '-m', 'pip', 'install', 'torch==2.7.0+cpu', '--index-url', 'https://download.pytorch.org/whl/cpu'],
        OUT/'cpu_torch.log', timeout=600, deadline=DEADLINE, env=env)
    # installedのtypingが依存解決時に据え置かれる場合も、検査対象を固定する。
    run([PY, '-m', 'pip', 'install', 'typing-extensions==4.15.0', 'protobuf==4.25.8'],
        OUT/'dependency_pins.log', timeout=300, deadline=DEADLINE, env=env)
    run([PY, '-m', 'pip', 'freeze'], OUT/'installed_packages.txt', timeout=120, deadline=DEADLINE, env=env)
    state['status'] = 'environment_prepared'
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
