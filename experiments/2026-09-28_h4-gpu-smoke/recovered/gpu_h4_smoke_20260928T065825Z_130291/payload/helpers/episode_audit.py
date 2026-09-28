"""生成後の学習データを検査。固定H4の観測/行動/状態を勾配学習へ混ぜない。"""
import bz2
import json
import os
from pathlib import Path
import uuid
import numpy as np


def native(value):
    if isinstance(value,np.ndarray):return native(value.tolist())
    if isinstance(value,np.generic):return value.item()
    if isinstance(value,dict):return {native(k):native(v) for k,v in value.items()}
    if isinstance(value,(tuple,list)):return [native(v) for v in value]
    return value


def check_moments(policy_map,moments):
    trainable={i for i,p in enumerate(policy_map) if p=='Learner'}
    assert len(trainable)==4
    count=0
    for moment in moments:
        for key in ('observation','action','hidden_in','selected_prob','legal_actions','value'):
            assert set(moment[key])==trainable,(key,set(moment[key]),trainable)
        count+=1
    assert count>0
    return count


def install():
    if 'H4_AUDIT_DIR' not in os.environ:return
    from handyrl.generation import Generator
    if getattr(Generator,'_h4_audited',False):return
    original=Generator.execute
    def execute(self,models,args):
        import cloudpickle
        import ray
        episode=original(self,models,args)
        if episode is None:raise RuntimeError('empty generated episode')
        chunks=ray.get(episode['moment'])
        steps=sum(check_moments(episode['policy_map'],cloudpickle.loads(bz2.decompress(chunk))) for chunk in chunks)
        assert steps==episode['steps']
        output=Path(os.environ['H4_AUDIT_DIR']);output.mkdir(parents=True,exist_ok=True)
        record=dict(steps=steps,policy_map=episode['policy_map'],match_info=args['match_info'],
                    trainable_players=4,h4_excluded_from_learning=True)
        (output/(str(os.getpid())+'_'+uuid.uuid4().hex+'.json')).write_text(json.dumps(native(record),allow_nan=False))
        return episode
    Generator.execute=execute;Generator._h4_audited=True
