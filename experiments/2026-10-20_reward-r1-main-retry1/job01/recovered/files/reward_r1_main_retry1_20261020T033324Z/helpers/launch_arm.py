"""Kaggle Linux3.10/GPUのみ。専用Rayと共通barrierで一群を実行する。"""
import copy
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import signal
from io_utils import read,save,sha,stamp

def main(config_path):
    if sys.platform!='linux' or sys.version_info[:2]!=(3,10):raise RuntimeError('Kaggle Linux Python3.10 only')
    import torch,ray,numpy as np
    def terminate(signum,frame):raise TimeoutError('parent watchdog requested shutdown')
    signal.signal(signal.SIGTERM,terminate)
    torch.set_num_threads(1)
    if not torch.cuda.is_available() or torch.cuda.device_count()!=1 or 'T4' not in torch.cuda.get_device_name(0):
        raise RuntimeError('require exactly one visible Tesla T4')
    args=read(config_path);out=Path(config_path).parent;pool=args['pool']
    from main import custom_classes
    from pool_models import PoolStrictModel,PoolH4Model,PoolMatchMaker
    from pool_hooks import initialize,runtime_classes
    from retention import check_budget,output_root
    classes=dict(custom_classes,PoolStrictModel=PoolStrictModel,PoolH4Model=PoolH4Model,PoolMatchMaker=PoolMatchMaker)
    initialize(classes)
    extra=os.environ['PYTHONPATH']
    def initializer():
        import os,sys
        for item in extra.split(os.pathsep):
            if item and item not in sys.path:sys.path.insert(0,item)
        from pool_hooks import initialize
        initialize()
    args['env_args']['env_config'].update(cwd=os.getcwd(),additionalInitializer=initializer)
    from handyrl.environment import prepare_env
    from handyrl.train import saver,loader
    prepare_env(args['env_args'])
    ray_tmp=tempfile.mkdtemp(prefix='pool_ray_',dir='/tmp')
    envvars={k:v for k,v in os.environ.items() if k.startswith('POOL_') or k in ('PYTHONPATH','OMP_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS','H4_DIAGNOSTIC_DIR')}
    learner=None;released=None;completed=False
    try:
        ray.init(address='local',namespace='pool_'+pool['arm'],num_cpus=4,num_gpus=1,include_dashboard=False,
            _temp_dir=ray_tmp,object_store_memory=512*1024**2,runtime_env={'env_vars':envvars})
        if ray.cluster_resources().get('GPU')!=1:raise ValueError('unexpected Ray GPU resources')
        save(out/'ray_resources.json',ray.cluster_resources())
        train_dir=out/'training';train_dir.mkdir();(train_dir/'policies/checkpoints').mkdir(parents=True)
        (train_dir/'matches/checkpoints').mkdir(parents=True)
        mm=copy.deepcopy(args['match_maker_args']);mm.update(weight_pool=str(train_dir/'policies/weight_pool'),
            log_prefix=str(train_dir/'matches/matches'),policy_config=args['policy_config'])
        matchmaker=ray.remote(num_cpus=.25)(PoolMatchMaker).options(name='MatchMaker').remote(mm)
        args.update(custom_classes=classes,teams=['Blue','Red'],save_dir=str(train_dir),name='Learner',
                    train_args=args['train_args']['Learner'])
        # 型構築時にもC0を完全ロードするため、非学習latest-selfにも乱数初期化が残らない。
        learner=ray.remote(num_cpus=.5,num_gpus=1)(runtime_classes()).options(name='Learner',max_concurrency=2).remote(args)
        readiness_deadline=time.monotonic()+120
        ray.get(learner.setup_initial_models.remote(),timeout=max(.001,readiness_deadline-time.monotonic()))
        ready=ray.get(learner.ready.remote(),timeout=max(.001,readiness_deadline-time.monotonic()))
        if not ready['initial_equal'] or 'T4' not in ready['gpu_name'] or ready['gpu_uuid']=='None':raise ValueError('initial/GPU readiness failed')
        clock=ray.get(learner.release.remote(pool['seconds']),timeout=30)
        release=clock['t0'];deadline=clock['deadline'];released=release
        save(out/'clock.json',dict(clock,gpu_uuid=ready['gpu_uuid']))
        draining=False;last=0.
        while True:
            check_budget(output_root())
            health=ray.get(learner.health.remote(),timeout=30)
            now=time.monotonic()
            if now-last>=30:save(out/'progress.json',dict(health,elapsed_seconds=now-release));last=now
            if pool['mode']=='smoke' and health['completed']==4 and health['active_workers']==0:break
            if pool['mode']=='main' and now>=deadline and not draining:
                ray.get(learner.finish.remote(),timeout=30);draining=True
            if draining and health['active_workers']==0:break
            if now>deadline+(300 if pool['mode']=='main' else 0):raise TimeoutError('arm/drain budget exhausted')
            time.sleep(1)
        remaining=deadline+300-time.monotonic()
        if remaining<=0:raise TimeoutError('no drain time left for report')
        report=ray.get(learner.report.remote(),timeout=min(30,remaining));report.update(elapsed_seconds=time.monotonic()-release,gpu_uuid=ready['gpu_uuid'],normal_shutdown=True)
        if pool['mode']=='smoke' and (report['completed_matches']!=4 or report['optimizer_updates']<32):raise ValueError('smoke target incomplete')
        save(out/'arm_report.json',report);completed=True
    finally:
        ray.shutdown()
        logs=Path(ray_tmp)/'session_latest/logs';dest=out/'ray_logs';dest.mkdir(exist_ok=True)
        for pattern in ('worker-*.out','worker-*.err','raylet.err','raylet.out'):
            for path in logs.glob(pattern):shutil.copy2(path,dest/path.name)
        save(out/'process_end.json',dict(normal_shutdown=completed,elapsed_seconds=None if released is None else time.monotonic()-released,finished_utc=stamp()))

if __name__=='__main__':main(Path(sys.argv[1]).resolve())
