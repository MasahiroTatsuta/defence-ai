"""Kaggle専用。提出NN/Agentはそのまま使用し、初期重みと数値だけ検査。"""
import copy
import os
from pathlib import Path
import random
import numpy as np
import torch
from ASRCAISim1.plugins.HandyRLUtility.model import ModelBase
from r8_contest_models.R8ContestTwoTeamCombatMatchMaker import R8ContestTwoTeamCombatMatchMaker
from C0.R8ContestTorchNNSampleForHandyRL import R8ContestTorchNNSampleForHandyRL
from io_utils import read,save,append,arm_dir,digest
import H4

def equal_state(actual,expected):
    if set(actual)!=set(expected):raise ValueError('state keys differ')
    for name,x in actual.items():
        y=expected[name]
        if x.dtype!=y.dtype or x.shape!=y.shape or not torch.equal(x.detach().cpu(),y.detach().cpu()):
            raise ValueError('initial tensor differs: '+name)
    return len(actual)

def finite(value):
    if isinstance(value,dict):
        for v in value.values():finite(v)
    elif isinstance(value,(list,tuple)):
        for v in value:finite(v)
    elif isinstance(value,torch.Tensor) and not torch.isfinite(value).all().item():raise ValueError('nonfinite model output')

def checked_outputs(model,obs,result):
    finite({k:v for k,v in result.items() if k!='policy'})
    policy=result['policy'];offset=0
    for port,action in enumerate(model.action_space.spaces):
        for key,space in action.spaces.items():
            block=policy[...,offset:offset+space.n];offset+=space.n
            if key=='target' and 'observation_mask' in obs and 'enemy' in obs['observation_mask']:
                enemy=obs['observation_mask']['enemy']==1
                allowed=torch.cat([torch.ones_like(enemy[...,:1],dtype=torch.bool),enemy],dim=-1)
            elif 'action_mask' in obs and key in obs['action_mask'][port]:
                mask=obs['action_mask'][port][key]
                allowed=torch.where(mask.sum(dim=-1,keepdim=True)==0,torch.ones_like(mask),mask)==1
            else:allowed=torch.ones_like(block,dtype=torch.bool)
            allowed=allowed.reshape(block.shape)
            if torch.isnan(block).any().item() or torch.isposinf(block).any().item() or not torch.isfinite(block[allowed]).all().item():
                raise ValueError('nonfinite valid policy logits: '+key)
    if offset!=policy.shape[-1]:raise ValueError('unexpected policy output dimension')

from residual_model import SwitchResidualModel

class PoolStrictModel(SwitchResidualModel):
    def __init__(self,*args,**kwargs):
        # Training construction preserves CUDA RNG as well as CPU RNG.
        with torch.random.fork_rng(devices=list(range(torch.cuda.device_count()))):
            super().__init__(*args,base_model_class=R8ContestTorchNNSampleForHandyRL,**kwargs)
        state=torch.load(os.environ['POOL_C0_WEIGHT'],map_location='cpu',weights_only=True)
        self.load_state_dict(state,strict=True);equal_state(self.state_dict(),state)
    def load_state_dict(self,state_dict,strict=True,assign=False):return super().load_state_dict(state_dict,strict=True,assign=assign)
    def forward(self,obs,*args,**kwargs):
        result=super().forward(obs,*args,**kwargs);checked_outputs(self,obs,result);return result

class FixedAction:
    def __init__(self,action):self.action=copy.deepcopy(action)
    def sample(self,*args):return copy.deepcopy(self.action)
    def log_prob(self,action):return {k:np.zeros(1,dtype=np.float32) for k in action}

class PoolH4Model(ModelBase):
    def init_hidden(self,batch_size=None):
        if batch_size not in (None,[]):raise ValueError('fixed H4 cannot be batched for training')
        return H4.getUserPolicy(read(Path(H4.__file__).parent/'args.json'))
    def inference(self,observation,hidden,**kwargs):
        action=hidden.step(observation,0.,False,None,'H4_player',self.observation_space,self.action_space)
        if not self.action_space.contains(action):raise ValueError('invalid H4 action')
        return dict(policy=action,hidden=hidden,value=np.zeros(1,dtype=np.float32))
    def get_action_dist(self,params,*args,**kwargs):return FixedAction(params)
    def forward(self,*args,**kwargs):raise RuntimeError('H4 cannot enter gradient path')

class PoolMatchMaker(R8ContestTwoTeamCombatMatchMaker):
    def makeNextMatch(self,matchType,worker_index):
        cfg=self.config['pool'];issued=getattr(self,'pool_issued',0)
        from route_offset import generation_index
        idx=generation_index(cfg,issued);self.pool_issued=issued+1
        self.pool_index=idx;seed=cfg['seed']+idx
        numpy_state=np.random.get_state();mm_state=self.random.get_state()
        try:
            np.random.seed(seed);self.random.seed(seed)
            ret=super().makeNextMatch(matchType,worker_index)
            scenario=dict(common=ret['common'],teams={t:{k:v for k,v in info.items() if k not in ('Policy','Weight','Suffix','MultiPort')} for t,info in ret['teams'].items()})
            info=dict(index=idx,seed=seed,arm=cfg['arm'],mode=cfg['mode'],learner_color='Blue' if idx%2==0 else 'Red',
                      opponent=self.pool_opponent,opponent_kind=self.pool_opponent_kind,base_opponent=self.pool_base_opponent,scenario_sha256=digest(scenario),
                      numpy_after=digest(np.random.get_state()),mm_after=digest(self.random.get_state()))
            ret['pool']=info;append(arm_dir()/'issued.jsonl',info)
            return ret
        finally:np.random.set_state(numpy_state);self.random.set_state(mm_state)
    def setAgent(self,ret,matchType,worker_index):
        ret=super().setAgent(ret,matchType,worker_index) # Bでも必ず基準方式の乱数を消費する。
        cfg=self.config['pool'];idx=self.pool_index;own,enemy=self.teams
        from pmix_route import opponent
        self.pool_opponent_kind = opponent(cfg['arm'], idx)
        base=copy.deepcopy(ret[enemy]);self.pool_base_opponent=copy.deepcopy(base)
        base=dict(Policy='H4' if self.pool_opponent_kind=='H4' else 'FrozenL50',Weight=-1,Suffix='',MultiPort=False)
        ret[enemy]=base
        if idx%2:ret[own],ret[enemy]=ret[enemy],ret[own]
        for team,info in ret.items():
            info['Suffix']='_Past_'+team if info['Weight']>=0 else ''
        self.pool_opponent=copy.deepcopy(ret[enemy if idx%2==0 else own])
        if sum(i['Policy']=='Learner' and i['Weight']<0 for i in ret.values())!=1:raise ValueError('not one learner team')
        return ret
