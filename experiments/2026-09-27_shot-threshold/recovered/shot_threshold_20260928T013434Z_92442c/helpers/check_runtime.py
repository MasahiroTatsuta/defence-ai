"""指定版の実importと必須4関数を検査。既知の依存metadata矛盾は明示して保存。"""
import importlib
from importlib.metadata import version
import json
from pathlib import Path
import re
import subprocess
import sys


def check_dependencies():
    checked = subprocess.run([sys.executable, '-m', 'pip', 'check'], capture_output=True, text=True, timeout=120)
    lines = [line for line in checked.stdout.splitlines() if line]
    allowed = [r'tensorflow 2\.13\.0 has requirement numpy.*but you have numpy 1\.26\.4\.',
               r'tensorflow 2\.13\.0 has requirement typing-extensions.*but you have typing-extensions 4\.15\.0\.']
    assert checked.returncode == 1 and len(lines) == 2 and not checked.stderr.strip(), checked.stdout+checked.stderr
    assert all(sum(bool(re.fullmatch(pattern, line)) for line in lines) == 1 for pattern in allowed), lines
    return lines


def main():
    assert sys.version_info[:2] == (3, 10)
    expected = {'tensorflow': '2.13.0', 'torch': '2.7.0+cpu', 'ray': '2.46.0', 'numpy': '1.26.4',
                'pandas': '2.1.4', 'scikit-learn': '1.6.1', 'lightgbm': '4.5.0',
                'timeout-decorator': '0.5.0', 'opencv-python-headless': '4.11.0.86',
                'protobuf': '4.25.8', 'typing-extensions': '4.15.0'}
    versions = {key: version(key) for key in expected}
    assert versions == expected, versions
    lines = check_dependencies()
    import tensorflow as tf
    import torch
    import ASRCAISim1
    import pandas
    import sklearn
    import lightgbm
    import matplotlib
    import cv2
    import timeout_decorator
    assert matplotlib.get_backend().lower() == 'agg'
    assert not torch.cuda.is_available() and not tf.config.list_physical_devices('GPU')
    assert tf.reduce_sum(tf.constant([1.0, 2.0])).numpy() == 3.0
    assert torch.tensor([1.0, 2.0]).sum().item() == 3.0
    agent = importlib.import_module('SubmissionAgent')
    for name in ('getUserAgentClass', 'getUserAgentModelConfig', 'isUserAgentSingleAsset', 'getUserPolicy'):
        assert callable(getattr(agent, name))
    assert agent.isUserAgentSingleAsset({})
    assert agent.getUserAgentClass({}).__name__ == 'R8ContestPyAgentSample01'
    assert agent.getUserAgentModelConfig({}) == json.loads((Path(agent.__file__).parent/'config.json').read_text())
    policy = agent.getUserPolicy({})
    assert policy.model_config['use_lstm'] and policy.model is None
    Path(sys.argv[1]).write_text(json.dumps(dict(status='passed_with_known_metadata_conflicts', versions=versions,
        cuda_visible=False, matplotlib_backend=matplotlib.get_backend(), known_dependency_conflicts=lines,
        note='指定版importと4関数を確認。strict重みロードと実行時間は対戦時に検査。'), indent=2)+'\n')


if __name__ == '__main__':
    main()
