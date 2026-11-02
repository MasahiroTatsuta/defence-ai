"""回収済みnative原票の受理条件。実行器ではなく、未検証入力を成功に変えない。"""
import hashlib,json,math
from pathlib import Path
from pmix_route import opponent, C0_MODEL_SHA, B26_MODEL_SHA

def _read_artifact(root, item):
    if not isinstance(item,dict) or set(item)!={'path','sha256','bytes'}:raise ValueError('artifact contract')
    relative=Path(item['path'])
    if relative.is_absolute() or '..' in relative.parts:raise ValueError('unsafe path')
    p=(root/relative).resolve()
    if not p.is_relative_to(root.resolve()) or not p.is_file():raise ValueError('missing artifact')
    raw=p.read_bytes()
    if len(raw)!=item['bytes'] or hashlib.sha256(raw).hexdigest()!=item['sha256']:raise ValueError('artifact checksum mismatch')
    return json.loads(raw)

def validate(root, receipt):
    root=Path(root); expected={('Ctrain',i) for i in range(4)}|{('Pmix',i) for i in range(8)}
    if receipt.get('schema')!='pmix-native-v1' or receipt.get('native') is not True or receipt.get('status')!='complete':raise ValueError('native receipt required')
    if not isinstance(receipt.get('source_sha256'),str) or len(receipt['source_sha256'])!=64:raise ValueError('source binding missing')
    if receipt.get('source_sha256')!=receipt.get('expected_source_sha256'):raise ValueError('source binding mismatch')
    items=receipt.get('cases');
    if not isinstance(items,list) or len(items)!=12:raise ValueError('12 native routes required')
    seen=set()
    for item in items:
        case=_read_artifact(root,item);arm=case.get('arm');idx=case.get('index');key=(arm,idx)
        if key not in expected or key in seen:raise ValueError('duplicate or unexpected case')
        seen.add(key);kind=opponent(arm,idx);color='Blue' if idx%2==0 else 'Red'
        if case.get('opponent_kind')!=kind or case.get('learner_color')!=color or case.get('teacher_contract')!='Ctrain':raise ValueError('route/teacher mismatch')
        if case.get('completed') is not True or case.get('normal_shutdown') is not True or case.get('native') is not True:raise ValueError('not completed')
        if case.get('replay_learner_players')!=4 or case.get('replay_nonlearner_players')!=0 or case.get('replay_guard_checked') is not True:raise ValueError('replay exclusion unverified')
        if kind!='H4':
            if case.get('opponent_weight_sha256')!=({'C0':C0_MODEL_SHA,'B26':B26_MODEL_SHA}[kind]) or type(case.get('submitted_policy_calls')) is not int or case['submitted_policy_calls']<=0 or case.get('outer_sampling_calls')!=0:raise ValueError('frozen opponent not bound')
        if case.get('seed')!=27810000+idx or case.get('simulator_seed')!=case['seed']:raise ValueError('seed mismatch')
    if seen!=expected:raise ValueError('missing route')
    if receipt.get('smoke_arms')!={'Ctrain':{'completed':4,'updates_min':32},'Pmix':{'completed':4,'updates_min':32}}:raise ValueError('smoke proof incomplete')
    if not isinstance(receipt.get('gpu_uuid'),str) or receipt['gpu_uuid'] in ('','None'):raise ValueError('GPU identity missing')
    if receipt.get('api_all_recovered') is not True or receipt.get('independent_audit') is not True:raise ValueError('recovery not verified')
    return {'status':'structural_validation_passed','source_sha256':receipt['source_sha256'],'cases':12,'performance_samples_added':0,'note':'receipt claims require independent validation against raw API evidence and saved code'}
