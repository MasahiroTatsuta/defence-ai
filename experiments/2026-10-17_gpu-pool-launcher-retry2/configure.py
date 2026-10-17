"""固定計画から両群を構成。ローカルでもstdlibだけで設定差を検査可能。"""
import copy
from pathlib import Path
from io_utils import read,save,digest

def make_config(base,spec,out,mode,arm,c0):
    if mode not in ('smoke','main') or arm not in ('A','B'):raise ValueError('unknown run')
    cfg=copy.deepcopy(base);out=Path(out)
    cfg['save_dir']=str(out/'training')
    cfg['policy_config']['Learner'].update(initial_weight=str(Path(c0)/'model.pth'),
        active_limit=50,populate=spec['learner_policy_population'],model_class='PoolStrictModel',
        model_config=copy.deepcopy(spec['model_config']))
    cfg['policy_config']['H4']=dict(multi_port=False,active_limit=None,is_internal=False,populate=None,
        rating_initial=1500,rating_fixed=True,initial_weight=None,model_class='PoolH4Model',model_config={})
    cfg['policy_config']['FrozenL50']=dict(multi_port=False,active_limit=None,is_internal=False,populate=None,
        rating_initial=1500,rating_fixed=True,initial_weight=None,model_class='FrozenL50Marker',model_config={})
    args=copy.deepcopy(spec['train_args'])
    # 本学習の数値条件は保持し、疎通の上限だけ実行管理に渡す。
    cfg['train_args']={'Learner':args}
    cfg['pool']=dict(mode=mode,arm=arm,seed=spec['match_maker_seed'],smoke_rollouts=4,smoke_updates=32,
                     seconds=10800 if mode=='main' else 1800,max_issued=2048 if mode=='main' else 4)
    cfg['match_maker_args'].update(seed=spec['match_maker_seed'],match_maker_class='PoolMatchMaker',pool=cfg['pool'])
    cfg['match_maker_args']['match_config'].update(warm_up_episodes=0,expert_ratio=0.0,youth=False)
    cfg['env_args']['env_config']['config'].append(dict(Factory=dict(Agent=dict(
        PoolLearner=dict(**{'class':'PoolLearnerAgent'},config=spec['agent_config']),
        PoolH4=dict(**{'class':'PoolH4Agent'},config=read(Path(c0).parent/'H4/config.json')),
        PoolFrozenL50=dict(**{'class':'PoolFrozenL50Agent'},config=spec['agent_config']))),
        Manager=dict(AgentConfigDispatcher=dict(
            Learner_e=dict(type='External',model='PoolLearner',policy='Learner'),
            H4_e=dict(type='External',model='PoolH4',policy='H4'),
            H4=dict(type='broadcast',number=4,element=dict(type='alias',alias='H4_e')),
            FrozenL50_e=dict(type='External',model='PoolFrozenL50',policy='FrozenL50'),
            FrozenL50=dict(type='broadcast',number=4,element=dict(type='alias',alias='FrozenL50_e'))))))
    return cfg

def normalized(config):
    value=copy.deepcopy(config)
    value.pop('save_dir');value['pool'].pop('arm');value['match_maker_args']['pool'].pop('arm',None)
    return value

def pair(base,spec,out,mode,c0):
    configs={a:make_config(base,spec,Path(out)/a,mode,a,c0) for a in ('A','B')}
    if normalized(configs['A'])!=normalized(configs['B']):raise ValueError('A/B extra config differences')
    for arm,config in configs.items():save(Path(out)/arm/'config.json',config)
    save(Path(out)/'config_pair.json',dict(status='passed',normalized_sha256=digest(normalized(configs['A'])),
         allowed_differences=['save_dir','pool.arm','match_maker_args.pool.arm']))
    return configs
