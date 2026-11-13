"""Kaggle専用。新版wheelの全bytes・指定版import・固定重みを確認。Rayは起動しない。"""
import importlib
from importlib.metadata import version
import json
from pathlib import Path
import re
import subprocess
import sys

from distribution import verify_installed_wheels


def main():
    assert sys.version_info[:2] == (3, 10)
    expected = {'tensorflow': '2.13.0', 'torch': '2.7.0+cpu', 'ray': '2.46.0', 'numpy': '1.26.4',
                'pandas': '2.1.4', 'scikit-learn': '1.6.1', 'lightgbm': '4.5.0',
                'timeout-decorator': '0.5.0', 'opencv-python-headless': '4.11.0.86',
                'protobuf': '4.25.8', 'typing-extensions': '4.15.0'}
    versions = {key: version(key) for key in expected}
    assert versions == expected, versions
    checked = subprocess.run([sys.executable, '-m', 'pip', 'check'], capture_output=True, text=True, timeout=120)
    lines = [s for s in checked.stdout.splitlines() if s]
    allowed = [r'tensorflow 2\.13\.0 has requirement numpy.*but you have numpy 1\.26\.4\.',
               r'tensorflow 2\.13\.0 has requirement typing-extensions.*but you have typing-extensions 4\.15\.0\.']
    assert checked.returncode == 1 and len(lines) == 2 and not checked.stderr.strip(), checked.stdout + checked.stderr
    assert all(sum(bool(re.fullmatch(p, s)) for s in lines) == 1 for p in allowed), lines
    manifest = json.loads(Path(sys.argv[2]).read_text())
    installed = verify_installed_wheels(sys.argv[3], manifest)
    import tensorflow as tf
    import torch
    from ASRCAISim1.core import CoordinateType
    import pandas, sklearn, lightgbm, cv2, timeout_decorator, matplotlib
    assert hasattr(CoordinateType, 'FREE_VECTOR')
    assert not torch.cuda.is_available() and not tf.config.list_physical_devices('GPU')
    assert matplotlib.get_backend().lower() == 'agg'
    assert tf.reduce_sum(tf.constant([1.0, 2.0])).numpy() == 3.0
    assert torch.tensor([1.0, 2.0]).sum().item() == 3.0
    for name in ('SubmissionAgent', 'H4', 'Agents.BenchMark'):
        agent = importlib.import_module(name)
        for function in ('getUserAgentClass', 'getUserAgentModelConfig', 'isUserAgentSingleAsset', 'getUserPolicy'):
            assert callable(getattr(agent, function))
    agent = importlib.import_module('SubmissionAgent')
    policy = agent.getUserPolicy({})
    assert policy.model is None, '初回行動前にモデルをwarm upしてはいけません'
    weight = torch.load(Path(agent.__file__).parent / 'model.pth', map_location='cpu', weights_only=True)
    assert weight and all(isinstance(v, torch.Tensor) and bool(torch.isfinite(v).all()) for v in weight.values())
    report = dict(status='new_wheels_checked_with_known_metadata_conflicts', distribution_version=manifest['distribution_version'],
                  versions=versions, installed_wheels=installed, FREE_VECTOR=True,
                  finite_weight_tensors=len(weight), policy_model_loaded=False,
                  strict_model_load='pending_first_action', known_dependency_conflicts=lines,
                  note='重みのCPU読込みと有限値のみ。strictモデルロード・行動空間・3秒は実対戦で確認。')
    Path(sys.argv[1]).write_text(json.dumps(report, indent=2, allow_nan=False) + '\n')


if __name__ == '__main__':
    main()
