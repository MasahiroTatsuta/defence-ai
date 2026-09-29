"""Kaggle専用。CPU数とGPU数を固定した専用Rayクラスタで比較の片条件を学習。"""
import json
import os
from pathlib import Path
import sys
import tempfile
import shutil

import ray
import torch
import yaml
from main import custom_classes
from h4_bridge import FrozenH4Model, register
from comparison_matchmaker import ComparisonMatchMaker
from strict_start import StrictStartModel
custom_classes = dict(custom_classes, FrozenH4Model=FrozenH4Model, ComparisonMatchMaker=ComparisonMatchMaker,
                      R8ContestTorchNNSampleForHandyRL=StrictStartModel)
from handyrl.train import train_main

def preserve_ray_logs(ray_tmp,out):
    """この実行が所有するRayのactor stderr/stdoutを、失敗時もOutputへ残す。"""
    dest=out/'ray_logs';dest.mkdir(parents=True,exist_ok=True)
    logs=Path(ray_tmp)/'session_latest/logs'
    for pattern in ('worker-*.out','worker-*.err','raylet.out','raylet.err'):
        for source in logs.glob(pattern):
            shutil.copy2(source,dest/source.name)

def initialize():
    import random
    import numpy as np
    from prepare_pair import SEED
    random.seed(SEED);np.random.seed(SEED);torch.manual_seed(SEED)
    register()


def main():
    config_path = Path(sys.argv[1]).resolve()
    out = config_path.parent
    args = yaml.safe_load(config_path.read_text())
    if not torch.cuda.is_available():
        raise RuntimeError('GPUが利用できません。GPUセッションとCUDA版torchを確認してください')
    extra_path = os.environ['PYTHONPATH']
    # 指定先への接続は行わず、このプロセスが所有するクラスタを新規作成する。
    ray_tmp = tempfile.mkdtemp(prefix='h4_gpu_ray_', dir='/tmp')
    (out/'ray_runtime.json').write_text(json.dumps(dict(ray_tmp=ray_tmp)))
    ray.init(address='local', namespace='gpu_smoke', num_cpus=4, num_gpus=1,
             include_dashboard=False, _temp_dir=ray_tmp,
             object_store_memory=512*1024*1024,
             runtime_env={'env_vars': {'PYTHONPATH': extra_path,
                                      'OMP_NUM_THREADS':'1', 'MKL_NUM_THREADS':'1',
                                      'OPENBLAS_NUM_THREADS':'1',
                                      'H4_AUDIT_DIR':str(out/'episode_audit'),
                                      'H4_DIAGNOSTIC_DIR':str(out/'numeric_diagnostics')}})
    try:
        (out/'ray_resources.json').write_text(json.dumps(ray.cluster_resources(), indent=2))
        assert ray.cluster_resources().get('GPU', 0) == 1
        args['ray_args'] = dict(namespace='gpu_smoke', head_ip_address='auto',
                                entrypoint_ip_address='127.0.0.1',
                                node_ip_address=ray._private.services.get_node_ip_address())
        args['custom_classes'] = custom_classes
        args['teams'] = args['match_maker_args'].get('teams', ['Blue','Red'])
        args['env_args']['env_config']['cwd'] = os.getcwd()
        def importer():
            import sys
            for path in extra_path.split(os.pathsep):
                if path and path not in sys.path:
                    sys.path.insert(0, path)
            import r8_contest_sample
            from launch_diagnostic import initialize
            initialize()
        args['env_args']['env_config']['additionalInitializer'] = importer
        train_main(args)
    finally:
        try:
            ray.shutdown()
        finally:
            try:
                preserve_ray_logs(ray_tmp,out)
            except Exception as exc:
                print('Rayログ保存エラー:',repr(exc),flush=True)

if __name__ == '__main__':
    main()
