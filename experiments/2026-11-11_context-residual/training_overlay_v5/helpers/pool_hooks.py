"""Kaggle専用のactor初期化、生成/replay監査、学習期限と原子的保存。"""
import bz2
import copy
import os
from pathlib import Path
import queue
import random
import threading
import time
import traceback
import hashlib
import cloudpickle
import numpy as np
import ray
import torch
from io_utils import read,save,append,arm_dir,digest,sha,stamp,native
from retention import check_budget,output_root,prune_episodes,prune_checkpoints

def can_step(trainer):
    clock=getattr(trainer,'pool_clock',None)
    if clock is None:return True # 実CUDA故障注入selftestにも同じTrainer.trainを用いる。
    if trainer.pool_stop.is_set() or clock['t0'] is None:return False
    if clock['mode']=='smoke' and trainer.steps>=32:return False
    return time.monotonic()<clock['deadline']

def begin_step(trainer):
    started=time.monotonic();clock=getattr(trainer,'pool_clock',None)
    if clock is None:return started
    if trainer.pool_stop.is_set() or clock['t0'] is None or started>=clock['deadline']:return None
    if clock['mode']=='smoke' and trainer.steps>=32:return None
    return started

def record_step(trainer,started):
    if getattr(trainer,'pool_clock',None) is not None:
        append(arm_dir()/'optimizer_steps.jsonl',dict(step=trainer.steps,started=started,finished=time.monotonic()))

def allow_publish(learner):
    clock=getattr(learner.trainer,'pool_clock',None)
    return clock is None or (not learner.trainer.pool_stop.is_set() and time.monotonic()<clock['deadline'])

def pool_update(trainer):
    from numeric_diagnostics import checked_update,raise_if_failed
    if getattr(trainer,'pool_clock',None) is None:return checked_update(trainer)
    trainer.update_flag=True
    while True:
        raise_if_failed(trainer)
        try:result=trainer.update_queue.get(timeout=.1)
        except queue.Empty:
            # updateを要求した直後に期限へ到達し、新しいsnapshotがなくてもdrainを完了する。
            if trainer.pool_finished.is_set() and time.monotonic()>=trainer.pool_clock['deadline']:return None
            continue
        raise_if_failed(trainer);trainer.update_count+=1;return result

def trainer_loop(trainer):
    trainer.pool_release.wait()
    while not ray.get(trainer.replay_buffer.is_ready.remote()):
        if not can_step(trainer):raise RuntimeError('deadline before replay became ready')
        time.sleep(.2)
    while can_step(trainer):
        before=trainer.steps
        trainer.train()
        if trainer.steps==before:
            if not can_step(trainer):break
            raise RuntimeError('no real GPU update')
        trainer.update_flag=False
        from handyrl.model import to_numpy
        trainer.pool_consumed.clear()
        trainer.update_queue.put((to_numpy(trainer.model_for_eval.state_dict()),trainer.steps))
        while not trainer.pool_consumed.wait(.2):
            if trainer.pool_stop.is_set():
                trainer.pool_finished.set();return
    trainer.pool_finished.set()

def replay_note(replay,episode):
    from training_adapter import guard_replay_episode
    guard_replay_episode(episode)
    replay.pool_records=getattr(replay,'pool_records',0)+1
    replay.pool_last_policy_map=episode['policy_map']

def replay_report(replay):
    return dict(records=getattr(replay,'pool_records',0),last_policy_map=getattr(replay,'pool_last_policy_map',None),
                total_data_count=replay.get_total_data_count(),untrainable_records=0)

def worker_ready(worker):
    from pool_models import equal_state
    if torch.cuda.is_available() or torch.get_num_threads()!=1:raise RuntimeError('generation actor must use CPU/one thread')
    initial=torch.load(os.environ['POOL_C0_WEIGHT'],map_location='cpu',weights_only=True)
    count=equal_state(worker.model_pool['Learner'][0][1].model.state_dict(),initial)
    return dict(worker_id=worker.worker_id,pid=os.getpid(),cuda=False,threads=1,tensors=count,initial_equal=True)

def record_weight(worker,policy_name,weight_id,model):
    h=hashlib.sha256()
    for key,tensor in sorted(model.model.state_dict().items()):
        h.update(key.encode());h.update(str(tensor.dtype).encode());h.update(str(tuple(tensor.shape)).encode())
        h.update(tensor.detach().cpu().contiguous().numpy().tobytes())
    entry=worker.model_pool[policy_name].get(max(0,weight_id))
    append(arm_dir()/'weight_loads'/f'{os.getpid()}.jsonl',dict(worker_id=worker.worker_id,
        policy=policy_name,weight_id=weight_id,copied_version=weight_id if weight_id>0 else (entry[0] if entry else None),state_sha256=h.hexdigest(),
        outer_optimizer=False,model_epoch=worker.model_epoch))
    return model

def initialize(custom_classes=None):
    torch.set_num_threads(1)
    import C0,H4,r8_contest_sample
    from ASRCAISim1.common import addPythonClass
    from training_adapter import register
    from frozen_policy import verify_package
    binding=read(os.environ['POOL_BINDING'])
    verify_package(C0,binding['c0_members']);verify_package(H4,binding['h4_members'])
    addPythonClass('Agent','PoolLearnerAgent',C0.getUserAgentClass({}))
    addPythonClass('Agent','PoolH4Agent',H4.getUserAgentClass({}))
    classes={} if custom_classes is None else custom_classes
    register(classes,dict(package='C0',members=binding['c0_members']),binding['generator_source_sha256'])
    install_environment_and_generation()
    from kaggle_nb.terminal_teacher_hooks import install
    install()
    return classes

def install_environment_and_generation():
    from handyrl.envs.ASRC.ASRCAISim1 import Environment
    from handyrl.generation import Generator
    if getattr(Environment,'_pool_seeded',False):return
    original_set=Environment.setMatch;original_reset=Environment.reset
    def set_match(self,info):
        self.pool_info=info.get('pool')
        original_set(self,info)
        if self.pool_info:
            from ASRCAISim1.plugins.MatchMaker.TwoTeamCombatMatchMaker import managerConfigReplacer,factoryConfigReplacer
            cfg=managerConfigReplacer(self.env.manager.getManagerConfig()(),info)
            # native worker indexはdummy環境によりstatic値が変わるので、中央seedを直接選ぶ。
            cfg.update(seed=self.pool_info['seed'],_pool_generation_seed=self.pool_info['seed'])
            self.env.requestReconfigure(cfg,factoryConfigReplacer(self.env.manager.getFactoryModelConfig(True)(),info))
    def reset(self,*args,**kwargs):
        result=original_reset(self,*args,**kwargs)
        info=getattr(self,'pool_info',None)
        if info:
            cfg=self.env.manager.getManagerConfig()()
            context=dict(seed=cfg['seed'],expected_seed=info['seed'],python_worker=self.env.worker_index,
                native_worker=self.env.manager.worker_index,python_vector=self.env.vector_index,native_vector=self.env.manager.vector_index)
            save(arm_dir()/'initial_contexts'/f"{info['index']:04d}.json",context)
            if cfg['seed']!=info['seed']:raise ValueError('native seed differs from central generation seed: '+str(context))
            from ASRCAISim1.core import Fighter
            fighters={}
            for ref in self.env.manager.getAssets():
                asset=ref()
                if isinstance(asset,Fighter):fighters[asset.getFullName()]=dict(pos=native(asset.pos()),vel=native(asset.vel()))
            if len(fighters)!=10:raise ValueError('initial fighter count differs')
            self.pool_initial_state_sha256=digest(fighters)
        return result
    Environment.setMatch=set_match;Environment.reset=reset;Environment._pool_seeded=True
    original=Generator.execute
    def execute(self,models,args):
        info=args['match_info']['pool'];seed=info['seed']
        random.seed(seed);np.random.seed(seed);torch.manual_seed(seed)
        folder=arm_dir()/'episodes'/f"{info['index']:04d}";folder.mkdir(parents=True,exist_ok=False)
        try:
            episode=original(self,models,args)
            if episode is None:raise RuntimeError('empty episode')
            blobs=ray.get(episode['moment']);all_steps=0;receipts=[]
            from training_adapter import audit_moments
            for i,blob in enumerate(blobs):
                moments=cloudpickle.loads(bz2.decompress(blob));audit_moments(episode,moments);all_steps+=len(moments)
                check_budget(output_root(),len(blob))
                path=folder/f'{i:04d}.bz2';path.write_bytes(blob)
                receipts.append(dict(file=path.name,sha256=sha(path),bytes=len(blob),steps=len(moments),audit_passed=True))
            if all_steps!=episode['steps']:raise ValueError('compressed episode incomplete')
            report=dict(status='passed',generation=info,policy_map=episode['policy_map'],steps=episode['steps'],
                outcome=episode['outcome'],score=episode['score'],reward_total=episode['reward_total'],
                adapter=episode['frozen_l50_adapter'],blocks=receipts,initial_state_sha256=self.env.pool_initial_state_sha256,
                actor_cuda=torch.cuda.is_available(),actor_torch_threads=torch.get_num_threads(),
                copied_opponent_weight=info['opponent']['Weight'],model_epoch=args['model_epoch'],
                replay_auditor_sha256=sha(Path(__import__('training_adapter').__file__)))
            save(folder/'episode.json',report)
            prune_episodes(arm_dir())
            return episode
        except BaseException as exc:
            # 失敗時の入力/hidden/モデルは独立束に保存し、cacheのprune対象にしない。
            failure=dict(status='failed',reason=str(exc),traceback=traceback.format_exc())
            try:
                from numeric_diagnostics import clone_tree
                torch.save(clone_tree(dict(models={k:m.model.state_dict() for k,m in models.items() if hasattr(m,'model')},
                    generation=info,args=args),cpu=True),folder/'failure_state.pt')
                failure['bundle_saved']=True
            except BaseException as capture:failure.update(bundle_saved=False,capture_error=str(capture))
            save(folder/'failure.json',failure);raise
    Generator.execute=execute

def atomic_checkpoint(learner,state,steps):
    from handyrl.model import to_torch,to_numpy
    from numeric_diagnostics import clone_tree,inspect_tensors
    state=to_torch(state)
    if inspect_tensors(state) or inspect_tensors(learner.trainer.optimizer.state_dict()):raise ValueError('nonfinite checkpoint')
    learner.model_epoch+=1
    learner.models['Learner'].load_state_dict(state,strict=True)
    ray.get(learner.match_maker.uploadTrainingWeights.remote({'Learner':[ray.put(to_numpy(state))]}))
    now=time.monotonic();folder=Path(learner.save_dir)/'policies/checkpoints';folder.mkdir(parents=True,exist_ok=True)
    path=folder/f'Learner-{learner.model_epoch}.pth';tmp=path.with_suffix('.saving')
    check_budget(output_root(),32*1024**2)
    torch.save(state,tmp);tmp.replace(path)
    finished=time.monotonic();clock=learner.trainer.pool_clock
    report=dict(path=str(path),sha256=sha(path),epoch=learner.model_epoch,optimizer_updates=steps,
                elapsed_seconds=finished-clock['t0'],eligible=finished<=clock['deadline'],completed_utc=stamp())
    save(path.with_suffix('.json'),report);append(arm_dir()/'checkpoints.jsonl',report)
    torch.save(clone_tree(learner.trainer.optimizer.state_dict(),cpu=True),arm_dir()/'optimizer-latest.saving')
    (arm_dir()/'optimizer-latest.saving').replace(arm_dir()/'optimizer-latest.pt')
    prune_checkpoints(arm_dir())
    learner.trainer.pool_consumed.set()

def runtime_classes():
    from handyrl.train import Learner
    from numeric_diagnostics import raise_if_failed
    from pool_models import equal_state
    class PoolLearner(Learner):
        def __init__(self,args,**kwargs):
            self.pool_mutex=threading.RLock();self.pool=args['pool'];self.pool_worker_refs=[]
            initialize(args['custom_classes'])
            super().__init__(args,**kwargs)
        def ready(self):
            ray.get(self.match_maker.saveWeight.remote('Learner',0,[ray.put(__import__('handyrl.model',fromlist=['to_numpy']).to_numpy(self.models['Learner'].state_dict()))]))
            initial=torch.load(os.environ['POOL_C0_WEIGHT'],map_location='cpu',weights_only=True)
            counts=[equal_state(self.models['Learner'].state_dict(),initial),equal_state(self.trainer.model.state_dict(),initial)]
            if self.trainer.optimizer.state or self.trainer.steps or self.num_episodes:raise ValueError('warm resume detected')
            self.trainer.model.cuda()
            workers=ray.get([worker.pool_ready.remote() for worker in self.workers.values()])
            if not all(w['initial_equal'] for w in workers):raise ValueError('initial worker weights differ')
            current=ray.get(ray.get(self.match_maker.getLatestTrainingWeight.remote('Learner'))[0])
            from handyrl.model import to_torch
            equal_state(to_torch(current),initial)
            spaces=self.env.policy_config['Learner']
            (arm_dir()/'spaces.pkl').write_bytes(cloudpickle.dumps((spaces['observation_space'],spaces['action_space'],spaces['auxiliary_task_truth_space'])))
            torch.save(initial,arm_dir()/'initial.pt')
            uuid=getattr(torch.cuda.get_device_properties(0),'uuid',None)
            report=dict(status='ready',initial_equal=True,tensors=counts,optimizer_fresh=True,replay_fresh=True,
                        gpu_name=torch.cuda.get_device_name(0),gpu_uuid=str(uuid),workers=workers,spaces_sha256=sha(arm_dir()/'spaces.pkl'))
            save(arm_dir()/'ready.json',report);return report
        def release(self,seconds):
            t0=time.monotonic();deadline=t0+seconds
            self.startedTime=time.time();self.trainer.pool_clock=dict(t0=t0,deadline=deadline,mode=self.pool['mode'])
            random.seed(self.pool['seed']);np.random.seed(self.pool['seed']);torch.manual_seed(self.pool['seed'])
            self.trainer.pool_release.set()
            # notifyWorkerShutdownのpop後もreplay ObjectRefの所有者を生かす。
            # feed/学習の非同期順序を変えず、ray.shutdownまでhandleを保持する。
            self.pool_worker_keepalive=tuple(self.workers.values())
            self.pool_worker_refs=[worker.run.remote() for worker in self.workers.values()]
            clock=dict(self.trainer.pool_clock,release_utc=stamp())
            save(arm_dir()/'barrier.json',clock)
            return clock
        def make_match(self,wid):
            with self.pool_mutex:
                started=time.monotonic()
                if self.shutdown_flag or self.num_episodes>=self.pool['max_issued'] or started>=self.trainer.pool_clock['deadline']:return None
                match=super().make_match(wid)
                if match is not None:
                    append(arm_dir()/'rollout_requests.jsonl',dict(index=match['match_info']['pool']['index'],started=started))
                return match
        def feed_episodes(self,episodes):
            with self.pool_mutex:
                super().feed_episodes(episodes)
                if self.pool['mode']=='smoke' and self.num_returned_episodes==8:
                    while self.trainer.steps<32:
                        raise_if_failed(self.trainer)
                        if time.monotonic()>=self.trainer.pool_clock['deadline']:raise TimeoutError('32 updates not reached before smoke deadline')
                        time.sleep(.05)
                    if getattr(self,'pool_published_steps',-1)<self.trainer.steps:self.update()
                    self.shutdown_flag=True;self.trainer.pool_stop.set();self.trainer.pool_consumed.set()
        def update_model(self,state,steps):
            atomic_checkpoint(self,state,steps);self.pool_published_steps=steps
        def health(self):
            raise_if_failed(self.trainer)
            ready,_=ray.wait(self.pool_worker_refs,num_returns=len(self.pool_worker_refs),timeout=0) if self.pool_worker_refs else ([],[])
            for ref in ready:ray.get(ref)
            return dict(completed=self.num_returned_episodes,issued=self.num_episodes,updates=self.trainer.steps,
                        active_workers=len(self.workers),shutdown=self.shutdown_flag)
        def finish(self):
            self.shutdown_flag=True;self.trainer.pool_stop.set();self.trainer.pool_consumed.set()
            if self.trainer.steps>0 and self.model_epoch==0:self.update()
            return self.health()
        def report(self):
            # feed_episodesは完走数を先に更新する。最後の受信・保存処理の終了を待つ。
            with self.pool_mutex:
                raise_if_failed(self.trainer)
                if not self.trainer.pool_finished.wait(10):raise RuntimeError('trainer thread did not drain')
                limit=min(self.trainer.pool_clock['deadline']+300,time.monotonic()+20)
                replay=ray.get(self.trainer.replay_buffer.pool_report.remote(),timeout=max(.001,limit-time.monotonic()))
                if self.pool['mode'] in ('smoke','main'):
                    expected=4*self.num_returned_episodes
                    if expected<=0 or (self.pool['mode']=='smoke' and self.num_returned_episodes!=8):raise ValueError('incomplete replay drain')
                    while replay['records']!=expected:
                        if replay['records']>expected or time.monotonic()>=limit:
                            raise RuntimeError('replay did not drain to all learner records')
                        time.sleep(.05)
                        replay=ray.get(self.trainer.replay_buffer.pool_report.remote(),timeout=max(.001,limit-time.monotonic()))
                    save(arm_dir()/'replay_drain.json',dict(status='passed',expected_records=expected,
                        records=replay['records'],feed_serialized=True,untrainable_records=replay['untrainable_records']))
                return dict(status='finished',completed_matches=self.num_returned_episodes,issued_matches=self.num_episodes,
                    optimizer_updates=self.trainer.steps,epoch=self.model_epoch,replay=replay)
    return PoolLearner

_original_replay_note = replay_note
def replay_note(replay, episode):
    from kaggle_nb.terminal_teacher_hooks import replay_note as checked
    return checked(replay, episode, _original_replay_note)
