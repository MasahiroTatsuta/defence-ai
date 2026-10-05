"""Meaningful stdlib/stub checks; no local NN/Ray/snapshot loading."""
import ast
import base64
import copy
import math
import struct
from types import SimpleNamespace
from campaign_common import *
from logits_check import layout, inspect, decode_array, check_hidden_tree
from verify_campaign import Discrete


def reject(call):
    try: call()
    except (AssertionError,ValueError): return
    raise AssertionError('invalid fixture accepted')


def main():
    p = plan()
    for f in HERE.glob('*.py'): ast.parse(f.read_text())
    for job in p['jobs']:
        cells = codes(read(ROOT/job['notebook']))
        assert len(cells) == 4
        for c in cells: ast.parse(c)
        values = {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(cells[0]).body
            if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name) and n.targets[0].id in
            ('COMP_SPEC','HELPER_FILES','COMP_FILES','EXTRA_FILES','EXTRA_SHA','JOB_SPEC','EXEC_ID','RETRY_EXEC')}
        assert values['COMP_SPEC'] == read(RESUME/'manifest.json')
        assert {n:hashlib.sha256(s.encode()).hexdigest() for n,s in {**values['HELPER_FILES'],**values['COMP_FILES']}.items()} == p['core_helper_sha256']
        assert {n:hashlib.sha256(s.encode()).hexdigest() for n,s in values['EXTRA_FILES'].items()} == p['extra_helper_sha256']
        assert values['JOB_SPEC']['snapshot_indices'] == job['snapshot_indices']
        assert values['RETRY_EXEC'] == read(HERE/'execution.json')
        assert cells[3] == (HERE/'run_replay.py').read_text()
    space = SimpleNamespace(spaces=[SimpleNamespace(spaces={'turn':Discrete(2),'target':Discrete(6),'pitch':Discrete(2)})])
    config = {'actor':{k:{'apply_mask':True} for k in ('target','turn','pitch')}}
    obs = dict(parent=[None],enemy=[None]*5,observation_mask={'enemy':[0]*5},
               action_mask=[dict(turn=[0,0],target=[1]*6,pitch=[1,0])])
    mapping = layout(obs,space,config,['parent','enemy'])
    assert [h['head'] for h in mapping['heads']] == ['turn','target','pitch']
    assert mapping['forbidden'] == [False,False,False,True,True,True,True,True,False,True]
    logits = [0. if not v else -math.inf for v in mapping['forbidden']]
    assert inspect(logits,mapping,[0.,1.])['valid']
    for index,value in ((0,math.nan),(3,math.nan),(3,math.inf),(0,-math.inf),(3,0.)):
        bad = logits.copy();bad[index]=value
        assert not inspect(bad,mapping,[0.])['valid']
    assert not inspect(logits,mapping,[math.nan])['valid']
    assert not inspect(logits,mapping,[-math.inf])['valid']
    reject(lambda:inspect(logits[:-1],mapping,[0.]))
    bad = copy.deepcopy(obs);bad['observation_mask']['enemy']=[0]*4
    reject(lambda:layout(bad,space,config,['parent','enemy']))
    bad = copy.deepcopy(obs);bad['action_mask'][0]['pitch']=[1]
    reject(lambda:layout(bad,space,config,['parent','enemy']))
    unmasked = copy.deepcopy(config);unmasked['actor']['target']['apply_mask']=False
    assert not any(layout(obs,space,unmasked,['parent','enemy'])['forbidden'][2:8])
    blob = struct.pack('<5f',0.,-0.,-math.inf,math.inf,math.nan)
    encoded = dict(encoding='ndarray_c_bytes_base64_v1',dtype='<f4',shape=[5],
                   bytes_base64=base64.b64encode(blob).decode(),bytes_sha256=hashlib.sha256(blob).hexdigest())
    values,fingerprint = decode_array(encoded)
    assert values[2] == -math.inf and values[3] == math.inf and math.isnan(values[4])
    assert math.copysign(1.,values[1]) == -1
    assert fingerprint == digest_for_array(encoded,blob)
    json.dumps(encoded,allow_nan=False)
    reject(lambda:decode_array(dict(encoded,shape=[4])))
    reject(lambda:decode_array(dict(encoded,bytes_sha256='0'*64)))
    hidden = ['tuple',[['array','<f4',[1],struct.pack('<f',math.nan).hex()]]]
    h,_ = check_hidden_tree(hidden)
    assert not inspect(logits,mapping,h)['valid']
    from controller import ready_jobs
    assert [j['job'] for j in ready_jobs(p,set(),[],set(),False)] == [1]
    assert not ready_jobs(p,set(),[],{1},False)
    assert [j['job'] for j in ready_jobs(p,{1},[],{1},False)] == [2]
    assert not ready_jobs(p,{1},[],{1},True)
    assert not any(n in sys.modules for n in ('torch','ray','numpy','ASRCAISim1'))
    save(HERE/'verification.json',dict(status='passed',campaign_id=p['campaign_id'],
        checks=['both_notebook_AST_and_all_frozen_SHA','actual_head_order_and_mask_correspondence',
                'all_zero_action_mask_fallback','target_uses_enemy_mask','NaN_positive_inf_legal_negative_inf_rejection',
                'forbidden_mask_missing_rejection','hidden_nonfinite_rejection','mask_length_rejection',
                'lossless_IEEE_negative_zero_inf_nan_byte_encoding','byte_tamper_rejection','first1_remaining8_failure_gates'],
        implementation_sha256={f.name:sha(f) for f in HERE.glob('*.py')},
        notebook_sha256={str(j['job']):j['notebook_sha256'] for j in p['jobs']},
        original12_raw_reverified=True,local_ray_torch_simulator_started=False,snapshot_loaded_locally=False,
        kaggle_full_model_compatibility='not_yet_verified'))
    print('軽量・スタブ検査11群合格。実推論はKaggleで確認。')


def digest_for_array(encoded,blob):
    return hashlib.sha256(json.dumps(['array',encoded['dtype'],encoded['shape'],blob.hex()],ensure_ascii=False,allow_nan=False).encode()).hexdigest()


if __name__ == '__main__': main()
