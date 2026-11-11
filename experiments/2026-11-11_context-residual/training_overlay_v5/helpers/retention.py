"""重み/rollout tensor cacheだけを事前固定規則で縮小。原票JSON/ログ/故障束は保持。"""
from contextlib import contextmanager
import fcntl
import os
from pathlib import Path
from io_utils import read,save,sha,append,stamp

CAP=int(os.environ['POOL_STAGE_CAP_BYTES'])
assert 0 < CAP <= 1024**3
RESERVE=16*1024**2

def output_root():return Path(os.environ['POOL_OUTPUT_DIR'])

def usage(root):
    total=0
    for path in Path(root).rglob('*'):
        try:
            if path.is_file():total+=path.stat().st_size
        except FileNotFoundError:pass # 別actorによるcache pruneと同時でも計測を継続。
    return total

def check_budget(root,additional=0):
    used=usage(root)
    if used+additional>CAP-RESERVE:raise RuntimeError('output storage reserve exhausted; preserve evidence and stop')
    return used

@contextmanager
def locked(root):
    with (Path(root)/'.retention.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        try:yield
        finally:fcntl.flock(lock,fcntl.LOCK_UN)

def prune_episodes(arm):
    arm=Path(arm)
    with locked(arm):
        reports=sorted((arm/'episodes').glob('*/episode.json'),key=lambda p:int(p.parent.name))
        keep=set(reports) if read(arm/'config.json')['pool']['mode']=='smoke' else set(reports[:4]+reports[-2:])
        for report in reports:
            folder=report.parent
            if report in keep or (folder/'failure.json').exists() or (folder/'retention.json').exists():continue
            ep=read(report);removed=[]
            for block in ep['blocks']:
                path=folder/block['file']
                if sha(path)!=block['sha256'] or path.stat().st_size!=block['bytes']:raise ValueError('rollout changed before pruning')
                removed.append(block)
            # 先にreceiptを原子的保存。中断時の残存blobは検証器がもう一度監査する。
            save(folder/'retention.json',dict(status='audited_tensor_cache_pruned',reason='first4_and_last2_completed_per_arm',
                episode_sha256=sha(report),blocks=removed,at=stamp()))
            for block in removed:(folder/block['file']).unlink()

def prune_checkpoints(arm):
    arm=Path(arm);folder=arm/'training/policies/checkpoints'
    records=sorted((read(p) for p in folder.glob('Learner-*.json')),key=lambda c:c['epoch'])
    if not records:return
    eligible=[r for r in records if r['eligible']]
    keep={r['epoch'] for r in records[-3:]}
    if eligible:keep.add(max(eligible,key=lambda c:(c['optimizer_updates'],c['epoch']))['epoch'])
    # 故障bundleが存在した後は追加のpruneを停止し、参照を破壊しない。
    if list((arm/'numeric_diagnostics').rglob('failure.json')) or list((arm/'episodes').glob('*/failure.json')):return
    for record in records:
        path=Path(record['path'])
        if not path.resolve().is_relative_to(folder.resolve()):raise ValueError('unsafe checkpoint path')
        if record['epoch'] in keep or not path.exists():continue
        if sha(path)!=record['sha256']:raise ValueError('checkpoint changed before pruning')
        append(arm/'checkpoint_retention.jsonl',dict(**record,reason='keep_initial_final_last3_and_last_eligible',pruned_at=stamp()))
        path.unlink()

def check_episode_blocks(file,ep,audit,decode):
    """残存blobを再監査し、prune済みは生成時全block監査receipt/原票SHAで検査する。"""
    file=Path(file);receipt=file.parent/'retention.json'
    pruned=read(receipt) if receipt.exists() else None
    if pruned and (pruned['status']!='audited_tensor_cache_pruned' or pruned['episode_sha256']!=sha(file) or pruned['blocks']!=ep['blocks']):
        raise ValueError('invalid pruning receipt')
    steps=0;retained=0
    fake=dict(policy_map=ep['policy_map'],frozen_l50_adapter=ep['adapter'])
    for block in ep['blocks']:
        if not block.get('audit_passed') or block['steps']<1:raise ValueError('missing generation-time replay audit')
        path=file.parent/block['file']
        if path.exists():
            if sha(path)!=block['sha256'] or path.stat().st_size!=block['bytes']:raise ValueError('rollout payload changed')
            moments=decode(path.read_bytes());audit(fake,moments)
            if len(moments)!=block['steps']:raise ValueError('rollout length differs')
            retained+=1
        elif not pruned:raise ValueError('rollout missing without registered pruning receipt')
        steps+=block['steps']
    if steps!=ep['steps']:raise ValueError('episode steps missing')
    return dict(retained_blocks=retained,pruned_blocks=len(ep['blocks'])-retained,steps=steps)
