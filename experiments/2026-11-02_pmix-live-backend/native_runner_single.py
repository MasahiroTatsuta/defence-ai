"""Pmix 4群の実行器候補。実行ゲート未完成のためCLIでは起動を拒否する。"""
import json,os,subprocess,sys,time
from pathlib import Path


def _read(path):return json.loads(Path(path).read_bytes())

def run_arms(runtime,out,deadline,arm_runner,validate_fixed,selected):
    """Kaggle側で必要条件を検査した後の内部処理。現時点では公開・実行不可。"""
    runtime,out=Path(runtime),Path(out)
    if sys.platform!='linux' or sys.version_info[:2]!=(3,10):raise RuntimeError('Kaggle Linux Python3.10 only')
    rows=(('Ctrain','smoke/Ctrain',0),('Pmix','smoke/Pmix',0),('Pmix-route0','route/Pmix0',0),('Pmix-route4','route/Pmix4',4))
    if selected not in {row[0] for row in rows}:raise ValueError('unknown selected arm')
    rows=tuple(row for row in rows if row[0]==selected)
    uuids=[]
    for label,config,offset in rows:
        folder=out/'smoke'/label;folder.mkdir(parents=True,exist_ok=False)
        text=(runtime/config/'config.json').read_text().replace('{OUT}',str(out)).replace('{RUNTIME}',str(runtime))
        cfg=json.loads(text);arm='Ctrain' if label=='Ctrain' else 'Pmix';pool=cfg['pool']
        if pool['arm']!=arm or pool['mode']!='smoke' or pool['max_issued']!=4 or pool.get('route_index_offset',0)!=offset:
            raise ValueError('frozen schedule mismatch')
        seed=27810000 if label in ('Ctrain','Pmix') else 27810004
        if pool['seed']!=seed or cfg['match_maker_args']['pool']!=pool or cfg['match_maker_args']['seed']!=seed:
            raise ValueError('seed mismatch')
        if cfg['train_args']['Learner']['actor_return_weight']!=1:raise ValueError('reward coefficient changed')
        (folder/'config.json').write_text(text)
        env=dict(os.environ,POOL_ARM_DIR=str(folder),POOL_TEACHER_ARM='Ctrain',H4_DIAGNOSTIC_DIR=str(folder/'numeric_diagnostics'))
        # 旧疎通と同じ数値selftest/固定batchを本疎通の両群で維持する。
        if label in ('Ctrain','Pmix'):
            with (folder/'numeric_selftest.log').open('x') as log:
                subprocess.run([sys.executable,'-B',str(runtime/'helpers/selftest_extra.py'),str(folder/'numeric_selftest')],cwd=runtime/'repo',env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=120)
            test=_read(folder/'numeric_selftest/selftest.json')
            if test['status']!='passed' or test['valid_action_faults_rejected']!=3 or test['real_torch_weight_cache_cases']!=4:raise ValueError('numeric test failed')
            env['POOL_R1_CAPTURE_BATCH_PATH']=str(folder/'fixed_batch.pt')
        if deadline-time.monotonic()<720:raise TimeoutError('insufficient time for an entire arm')
        arm_runner([sys.executable,'-B',str(runtime/'helpers/launch_arm.py'),str(folder/'config.json')],folder/'training.log',cwd=runtime/'repo',env=env,timeout=600,deadline=deadline-30)
        report=_read(folder/'arm_report.json');end=_read(folder/'process_end.json')
        if (not report['normal_shutdown'] or not end['normal_shutdown'] or report['completed_matches']!=4 or report['issued_matches']!=4 or report['optimizer_updates']<32 or report['replay']['untrainable_records']!=0):raise ValueError('smoke or replay check failed')
        if label in ('Ctrain','Pmix'):
            with (folder/'fixed_batch_check.log').open('x') as log:
                subprocess.run([sys.executable,'-B',str(runtime/'gpu_verify.py'),'--batch',str(folder/'fixed_batch.pt'),'--reference-train',str(runtime/'reference_train.py'),'--candidate-train',str(runtime/'repo/handyrl/train.py'),'--candidate-sha',_sha(runtime/'repo/handyrl/train.py'),'--out',str(folder/'fixed_batch_check.json')],cwd=runtime/'repo',env=env,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=600)
            validate_fixed(_read(folder/'fixed_batch_check.json'))
        uuids.append(report['gpu_uuid'])
    if len(set(uuids))!=1 or uuids[0] in ('None',''):raise ValueError('GPU UUID mismatch')
    return {'status':'arms_finished_not_independently_verified','gpu_uuid':uuids[0],'arms':1,'performance_samples_added':0}

def _sha(path):
    import hashlib
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

if __name__=='__main__':
    raise RuntimeError('PREPARATION ONLY: source, approval, API recovery and monitoring gates not implemented')
