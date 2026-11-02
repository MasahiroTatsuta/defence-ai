"""16実試合の基本原票を別経路で検査。API証明・実重み照合は別ゲート。"""
import hashlib,json
from pathlib import Path

H=Path(__file__).resolve().parent
import sys
sys.path.insert(0,str(H.parent/'2026-11-02_pmix-source-prep'))
from pmix_route import opponent,C0_MODEL_SHA,B26_MODEL_SHA
from arm_plan import cards

def verify(root,records,expected_source_sha):
    root=Path(root).resolve();plans={c['card']:c for c in cards()};seen=set();physical={};results=[]
    if len(records)!=16 or not isinstance(expected_source_sha,str) or len(expected_source_sha)!=64:raise ValueError('16 cases and external source pin required')
    for record in records:
        name=Path(record['path'])
        if name.is_absolute() or '..' in name.parts:raise ValueError('unsafe path')
        path=(root/name).resolve()
        if not path.is_relative_to(root) or not path.is_file():raise ValueError('missing case')
        data=path.read_bytes()
        if len(data)!=record['bytes'] or hashlib.sha256(data).hexdigest()!=record['sha256']:raise ValueError('case hash mismatch')
        r=json.loads(data);label=r['card'];index=r['index'];plan=plans.get(label)
        if plan is None or type(index) is not int or (label,index) in seen or index not in range(plan['route_offset'],plan['route_offset']+4):raise ValueError('unexpected index')
        seen.add((label,index));kind=opponent(plan['execution_arm'],index)
        if r['source_sha256']!=expected_source_sha or r['opponent_kind']!=kind or r['learner_color']!=('Blue' if index%2==0 else 'Red'):raise ValueError('routing/source mismatch')
        if r['seed']!=plan['seed_base']+index or r['native_seed']!=r['seed'] or r['teacher_arm']!='Ctrain':raise ValueError('seed/teacher mismatch')
        if r['native'] is not True or r['completed'] is not True or r['replay_learner_count']!=4 or r['replay_opponent_count']!=0:raise ValueError('incomplete/replay mismatch')
        if kind!='H4':
            if r['opponent_weight_sha256']!=({'C0':C0_MODEL_SHA,'B26':B26_MODEL_SHA}[kind]) or type(r['policy_calls']) is not int or r['policy_calls']<1 or r['outer_sampling_calls']!=0:raise ValueError('opponent mismatch')
        if not isinstance(r['initial_physics_sha256'],str) or len(r['initial_physics_sha256'])!=64:raise ValueError('physical binding absent')
        if label in ('Ctrain','Pmix'):physical[(label,index)]=r['initial_physics_sha256']
        results.append((label,index,kind))
    if any(physical[('Ctrain',i)]!=physical[('Pmix',i)] for i in range(4)):raise ValueError('paired initial physics differ')
    return {'status':'route_records_structurally_checked','cases':len(results),'source_sha256':expected_source_sha,'api_recovery_verified':False,'main_release':False}
