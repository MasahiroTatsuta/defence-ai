"""カード/学習済み重みの固定と一時パッケージ投影。標準ライブラリのみ。"""
import csv
import hashlib
import json
from pathlib import Path
import shutil


def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for part in iter(lambda:f.read(1024*1024),b''):
            h.update(part)
    return h.hexdigest()


def read(path):
    def reject(v): raise ValueError(v)
    return json.loads(Path(path).read_bytes(),parse_constant=reject)


def save(path,value):
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_name(p.name+'.saving')
    tmp.write_text(json.dumps(value,sort_keys=True,ensure_ascii=False,allow_nan=False,indent=2)+'\n')
    tmp.replace(p)


def blocks(cards_path,track,stage):
    rows=[r for r in csv.DictReader(Path(cards_path).open(newline='')) if r['track']==track and r['stage']==stage]
    if not rows: raise ValueError('unknown/empty card stage')
    result=[]
    for row in rows:
        row=dict(row,seed=int(row['seed']),position=int(row['position']),block_size=int(row['block_size']))
        if not result or result[-1][0]['block_id']!=row['block_id']: result.append([])
        result[-1].append(row)
    seen=set()
    for group in result:
        first=group[0];key=first['block_id']
        if key in seen or len(group)!=first['block_size'] or [r['position'] for r in group]!=list(range(1,len(group)+1)):
            raise ValueError('incomplete, duplicate or reordered block')
        seen.add(key)
        if len({(r['block_id'],r['seed'],r['opponent'],r['color'],r['role']) for r in group})!=1:
            raise ValueError('inconsistent card block')
    return result


def jobs(groups,maximum=6):
    result=[]
    for group in groups:
        if len(group)>maximum: raise ValueError('block exceeds Notebook limit')
        if not result or sum(map(len,result[-1]))+len(group)>maximum: result.append([])
        result[-1].append(group)
    return result


def verify_binding(binding):
    core={k:v for k,v in binding.items() if k!='binding_sha256'}
    actual=hashlib.sha256(json.dumps(core,sort_keys=True).encode()).hexdigest()
    if actual!=binding.get('binding_sha256'): raise ValueError('runtime binding changed')


def validate_job(job):
    seen=set()
    if not job['blocks']: raise ValueError('empty job')
    for group in job['blocks']:
        if len(group) not in (2,3) or len({c['variant'] for c in group})!=len(group):
            raise ValueError('incomplete or duplicate pair/triple')
        if [c['position'] for c in group]!=list(range(1,len(group)+1)):
            raise ValueError('block order changed')
        for c in group:
            if c['card_id'] in seen or c['block_size']!=len(group) or (c['track'],c['stage'])!=(job['track'],job['stage']):
                raise ValueError('unexpected card/block size')
            seen.add(c['card_id'])
        if len({(c['block_id'],c['seed'],c['opponent'],c['color']) for c in group})!=1:
            raise ValueError('mixed comparison condition')


def certificate(path,arm,spec,plan_verification_sha256,base_members):
    """将来のGPU原票検査器の証明書を要求。裸のpthや勝率指定で重みを選ばない。"""
    path=Path(path).resolve();cert=read(path)
    required=dict(status='passed',arm=arm,distribution_version='1.1.0',
        initial_weight_sha256=spec['initial_weight_sha256'],
        model_config_sha256=base_members['model_config.json'],agent_config_sha256=base_members['agent_config.json'],
        plan_verification_sha256=plan_verification_sha256,selection='last_atomic_checkpoint_before_deadline',
        full_state_dict_checked=True,cpu_load=True,all_finite=True,changed_from_initial=True,
        normal_shutdown=True,bound_before_cpu_scores=True)
    if any(cert.get(k)!=v for k,v in required.items()): raise ValueError('GPU training certificate mismatch')
    if cert['elapsed_seconds']<10800 or cert['elapsed_seconds']>11100 or cert['selected_elapsed_seconds']>10800 or cert['selected_elapsed_seconds']<0:
        raise ValueError('checkpoint/arm time outside preregistration')
    if cert['optimizer_updates']<1000 or cert['epoch']<3 or cert['completed_matches']<16:
        raise ValueError('training below minimum')
    checkpoint=(path.parent/cert['checkpoint']).resolve()
    if not checkpoint.is_relative_to(path.parent) or sha(checkpoint)!=cert['sha256']:
        raise ValueError('checkpoint path/hash mismatch')
    metadata=dict(status='passed',sha256=cert['sha256'],epoch=cert['epoch'],
                  optimizer_updates=cert['optimizer_updates'],source_certificate_sha256=sha(path),
                  initial_weight_sha256=spec['initial_weight_sha256'],plan_verification_sha256=plan_verification_sha256)
    return dict(checkpoint_path=str(checkpoint),checkpoint=metadata,certificate_sha256=sha(path))


def materialize(base_repo,work,card,binding):
    base_repo,work=Path(base_repo),Path(work)
    base=base_repo/'FinalL50'
    if {p.name:sha(p) for p in base.iterdir() if p.is_file()}!=binding['c0_members']:
        raise ValueError('base C0 package mismatch')
    for package in ('PoolFocal','PoolOpponent'):
        shutil.copytree(base,work/package)
    variant=card['variant']
    if variant in ('A','B'):
        item=binding['trained'].get(variant)
        if not item: raise ValueError('selected trained checkpoint not bound')
        checkpoint=selected_checkpoint(item)
        shutil.copy2(checkpoint,work/'PoolFocal/model.pth')
        save(work/'PoolFocal/checkpoint.json',item['checkpoint'])
    elif variant not in ('C0','NR1','original_C0_opponent','frozen_adapter_opponent'):
        raise ValueError('unbound candidate variant; ZIP phase has a separate packaging gate')
    for name in ('src','Agents','H4','validate.py','common'):
        if not (base_repo/name).exists(): raise FileNotFoundError('missing isolated runtime asset: '+name)
        (work/name).symlink_to((base_repo/name).resolve(),target_is_directory=(base_repo/name).is_dir())
    return {package:{p.name:sha(p) for p in (work/package).iterdir() if p.is_file()}
            for package in ('PoolFocal','PoolOpponent')}


def selected_checkpoint(item):
    from artifacts import find_inputs
    found=[p for p in find_inputs('/kaggle/input','candidate_certificate.json') if sha(p)==item['certificate_sha256']]
    if len(found)!=1: raise ValueError('missing/ambiguous frozen GPU certificate')
    cert=read(found[0])
    if cert!=item['certificate']: raise ValueError('GPU certificate changed')
    checkpoint=(found[0].parent/cert['checkpoint']).resolve()
    if not checkpoint.is_relative_to(found[0].parent.resolve()) or sha(checkpoint)!=item['checkpoint']['sha256']:
        raise ValueError('selected GPU checkpoint changed')
    return checkpoint
