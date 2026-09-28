"""凍結H4をHandyRLの固定モデルとして使用。状態はplayer/episodeごとに新規作成。"""
import copy
import json
import os
from pathlib import Path
import numpy as np
from ASRCAISim1.common import addPythonClass
from ASRCAISim1.plugins.HandyRLUtility.model import ModelBase
import H4


def register():
    addPythonClass('Agent','FrozenH4Agent',H4.getUserAgentClass())
    from episode_audit import install
    install()
    if os.environ.get('H4_AUDIT_DIR'):
        dest=Path(os.environ['H4_AUDIT_DIR']).parent/'process_initialization'
        dest.mkdir(parents=True,exist_ok=True)
        (dest/f'{os.getpid()}.json').write_text(json.dumps(dict(pid=os.getpid(),h4_registered=True,episode_audit_installed=True)))


def policy_args():return json.loads((Path(H4.__file__).parent/'args.json').read_text())


class FixedAction:
    def __init__(self,action):self.action=copy.deepcopy(action)
    def sample(self,*args):return copy.deepcopy(self.action)
    def log_prob(self,action):
        assert action==self.action
        return {k:np.zeros(1,dtype=np.float32) for k in action}


class FrozenH4Model(ModelBase):
    def init_hidden(self,batch_size=None):
        if batch_size not in (None,[]):raise ValueError('H4 cannot be trained in a batch')
        return H4.getUserPolicy(policy_args())
    def inference(self,observation,hidden,**kwargs):
        if hidden is None:raise ValueError('H4 episode state missing')
        # 完全名はH4の機体別状態キーのみ。機体番号は元の観測own[8]を使う。
        action=hidden.step(observation,0.,False,None,'H4_player',self.observation_space,self.action_space)
        if not self.action_space.contains(action):raise ValueError('H4 action out of space')
        return dict(policy=action,hidden=hidden,value=np.zeros(1,dtype=np.float32))
    def get_action_dist(self,params,legal_actions=None,validate_args=None):return FixedAction(params)
    def forward(self,*args,**kwargs):raise RuntimeError('Frozen H4 must not enter gradient training')
