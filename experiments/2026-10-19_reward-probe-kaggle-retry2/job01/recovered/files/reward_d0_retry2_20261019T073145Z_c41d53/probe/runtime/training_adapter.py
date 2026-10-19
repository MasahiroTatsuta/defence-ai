"""HandyRL Generatorの固定相手を提出Policyへ直結。外側のsampling経路を通さない。"""
import ast
import hashlib
import importlib
import json
from pathlib import Path
from frozen_policy import make_frozen

FIXED='FrozenL50'


def check_trainable(env, train_args):
    if train_args.get('policy_to_train')!='Learner' or train_args.get('observation') is not False:
        raise ValueError('unsupported learner/observer configuration')
    replay=train_args.get('replay_buffer_config',{})
    if train_args.get('exploration_config',{}).get('only_one_explorer_per_policy',False) or train_args.get('policy_to_imitate',[]):
        raise ValueError('single-explorer/imitation is outside the frozen regime')
    if not replay.get('discard_untrainable_players') or not replay.get('independent_replay_for_each_player'):
        raise ValueError('nontrainable opponents must be excluded from replay')
    ids=[p for p in env.players() if env.policy_map[p]=='Learner']
    fixed=[p for p in env.players() if env.policy_map[p]==FIXED]
    if len(ids)!=4 or len(fixed) not in (0,4):
        raise ValueError('require exactly four trainable players and zero/four frozen players')
    if len({env.teams[p] for p in ids})!=1 or (fixed and
        (len({env.teams[p] for p in fixed})!=1 or env.teams[fixed[0]]==env.teams[ids[0]])):
        raise ValueError('opponent and learner must be different teams')
    return ids,fixed


class FrozenEpisode:
    def __init__(self,env,args,train_args,models,binding):
        self.env=env
        self.trainable,self.fixed=check_trainable(env,train_args)
        if FIXED in models and len(self.fixed)!=4:
            raise ValueError('frozen model/policy alias mismatch')
        self.calls=0
        self.session=None
        if self.fixed:
            import torch
            if torch.cuda.is_available() or torch.get_num_threads()!=1:
                raise RuntimeError('fixed opponent requires CPU actor with one torch thread in both arms')
            if FIXED not in models or not binding.get('members'):
                raise ValueError('frozen model registration/binding missing')
            names=[env.player_list[p][0] for p in self.fixed]
            if len(set(names))!=4 or any(env.player_list[p][1]!=0 for p in self.fixed):
                raise ValueError('only four independent single-asset agents supported')
            self.session=make_frozen(binding['package'],binding['members'],allowed_names=names)
            self.session.reset()

    def handles(self,player):
        return player in self.fixed

    def action(self,player):
        if not self.handles(player) or not self.session:
            raise ValueError('not a frozen player')
        name,_=self.env.player_list[player]
        action=self.session.step(self.env.observation(player),self.env.rewards.get(player,0.),
            bool(self.env.dones[player]),None,name,self.env.observation_space(player),self.env.action_space(player))
        self.calls+=1
        return action

    def finish(self,episode):
        if episode is not None:
            if self.fixed and self.calls==0:
                raise ValueError('no fixed-opponent action was requested')
            episode['frozen_l50_adapter']=dict(schema=1,trainable_players=self.trainable,
                frozen_players=self.fixed,submitted_policy_calls=self.calls,outer_model_inferences=0,
                outer_distribution_samples=0,shared_policy_instances=int(bool(self.fixed)))


def patched_tree(source):
    """実ソースの既知2箇所に挿入する。既存のreward/return/NN学習処理は変更しない。"""
    tree=ast.parse(source)
    cls=next(n for n in tree.body if isinstance(n,ast.ClassDef) and n.name=='Generator')
    fn=next(n for n in cls.body if isinstance(n,ast.FunctionDef) and n.name=='generate')
    # 元resetの失敗を処理した後、actor/探索準備前に1episodeのPolicyを作る。
    resets=[i for i,n in enumerate(fn.body) if isinstance(n,ast.If) and ast.unparse(n.test)=='err']
    if len(resets)!=1:
        raise ValueError('Generator reset contract changed')
    fn.body[resets[0]+1:resets[0]+1]=ast.parse('_pool = _pool_factory(self.env,args,self.args,models_for_policies)').body
    obs=[]
    for node in ast.walk(fn):
        if isinstance(node,ast.For) and ast.unparse(node.target)=='player' and ast.unparse(node.iter)=='self.env.players()':
            for i,n in enumerate(node.body):
                if isinstance(n,ast.Assign) and ast.unparse(n)=='obs = self.env.observation(player)':
                    obs.append((node,i))
    if len(obs)!=1:
        raise ValueError('Generator inference/sample loop changed')
    node,i=obs[0]
    node.body[i:i]=ast.parse('''if _pool.handles(player):
    if player not in turn_players:
        raise RuntimeError('frozen observation-only turn is unsupported')
    actions[player] = _pool.action(player)
    continue''').body
    body=fn.body
    fn.body=ast.parse('_pool = None\n_pool_episode = None').body
    # 最後のreturn直前に完了episodeを明記。途中return/例外では監査成功にしない。
    if not isinstance(body[-1],ast.Return) or ast.unparse(body[-1].value)!='episode':
        raise ValueError('Generator episode completion changed')
    body.insert(len(body)-1,ast.parse('_pool_episode = episode').body[0])
    fn.body.append(ast.Try(body=body,handlers=[],orelse=[],finalbody=ast.parse(
        'if _pool is not None:\n    _pool.finish(_pool_episode)').body))
    return ast.fix_missing_locations(ast.Module(body=[fn],type_ignores=[]))


def install_generator(generator_class,binding,expected_source_sha256):
    module=importlib.import_module(generator_class.__module__)
    raw=Path(module.__file__).read_bytes()
    if hashlib.sha256(raw).hexdigest()!=expected_source_sha256:
        raise ValueError('HandyRL Generator source hash mismatch')
    key=json.dumps(dict(binding=binding,source=expected_source_sha256),sort_keys=True)
    if getattr(generator_class,'_pool_adapter_installed',False):
        if generator_class._pool_binding_key!=key: raise RuntimeError('different adapter already installed')
        return False
    namespace=dict(module.__dict__,_pool_factory=lambda env,args,train_args,models:
                   FrozenEpisode(env,args,train_args,models,binding))
    exec(compile(patched_tree(raw.decode()),str(module.__file__)+'#frozen-l50','exec'),namespace)
    generator_class.generate=namespace['generate']
    generator_class._pool_adapter_installed=True
    generator_class._pool_binding_key=key
    return True


def marker_model_class():
    # main/Learnerでのモデル登録は空のmarkerだけ。CPU actorのPolicyをここでロードしない。
    from ASRCAISim1.plugins.HandyRLUtility.model import ModelBase
    class FrozenL50Marker(ModelBase):
        def forward(self,*args,**kwargs):
            raise RuntimeError('frozen opponent must not enter NN/gradient path')
        def inference(self,*args,**kwargs):
            raise RuntimeError('Generator bypass missing for FrozenL50')
        def init_hidden(self,*args,**kwargs):
            raise RuntimeError('outer hidden update forbidden for FrozenL50')
        def get_action_dist(self,*args,**kwargs):
            raise RuntimeError('outer sampling forbidden for FrozenL50')
    return FrozenL50Marker


def register(custom_classes,binding,generator_source_sha256):
    from ASRCAISim1.common import addPythonClass
    from handyrl.generation import Generator
    package=importlib.import_module(binding['package'])
    from frozen_policy import verify_package
    verify_package(package,binding['members'])
    addPythonClass('Agent','PoolFrozenL50Agent',package.getUserAgentClass({}))
    custom_classes['FrozenL50Marker']=marker_model_class()
    if install_generator(Generator,binding,generator_source_sha256):
        install_audit(Generator)
        install_replay_guards()


def config_overlay(agent_config):
    return dict(policy_config={FIXED:dict(multi_port=False,active_limit=None,is_internal=False,populate=None,
        rating_initial=1500,rating_fixed=True,initial_weight=None,model_class='FrozenL50Marker',model_config={})},
        env_extra=dict(Factory=dict(Agent=dict(PoolFrozenL50=dict(**{'class':'PoolFrozenL50Agent'},config=agent_config))),
            Manager=dict(AgentConfigDispatcher=dict(
                FrozenL50_e=dict(type='External',model='PoolFrozenL50',policy=FIXED),
                FrozenL50=dict(type='broadcast',number=4,element=dict(type='alias',alias='FrozenL50_e'))))))


def install_audit(generator_class):
    original=generator_class.execute
    def execute(self,models,args):
        import bz2
        import cloudpickle
        import ray
        episode=original(self,models,args)
        if episode is None: raise RuntimeError('empty training episode')
        count=0
        for compressed in ray.get(episode['moment']):
            count+=audit_moments(episode,cloudpickle.loads(bz2.decompress(compressed)))['steps']
        if count!=episode['steps']: raise ValueError('episode step count mismatch')
        episode['frozen_l50_adapter']['replay_player_ids']=episode['frozen_l50_adapter']['trainable_players']
        return episode
    generator_class.execute=execute


def guard_replay_episode(episode):
    policies=episode['policy_map']
    if policies.count('Learner')!=1 or any(p not in ('','Learner') for p in policies):
        raise ValueError('nonlearner player entered independent replay')


def install_replay_guards():
    from handyrl.ReplayBuffer import DefaultReplayBuffer,PrioritizedReplayBuffer
    for cls in (DefaultReplayBuffer,PrioritizedReplayBuffer):
        if getattr(cls,'_pool_guard',False): continue
        original=cls.add_episodes_sub
        def add(self,episode,*args,original=original,**kwargs):
            guard_replay_episode(episode)
            return original(self,episode,*args,**kwargs)
        cls.add_episodes_sub=add;cls._pool_guard=True


def audit_moments(episode,moments):
    trainable={i for i,p in enumerate(episode['policy_map']) if p=='Learner'}
    if len(trainable)!=4:
        raise ValueError('trainable player count mismatch')
    if not moments:
        raise ValueError('empty generated episode')
    for m in moments:
        for field in ('observation','action','selected_prob','legal_actions','value','hidden_in'):
            if set(m[field])!=trainable:
                raise ValueError('frozen/past/Initial data entered learner record: '+field)
    # ReplayBuffer.add_episodesはobservationのキーを起点に4本だけを登録し、
    # batcherはpolicy_mapのLearnerだけを選ぶ。reward/outcomeの環境metadataは元のまま。
    report=episode['frozen_l50_adapter']
    if set(report['trainable_players'])!=trainable or report['outer_model_inferences'] or report['outer_distribution_samples']:
        raise ValueError('adapter exclusion receipt mismatch')
    return dict(trainable_players=sorted(trainable),replay_player_ids=sorted(moments[0]['observation']),
                steps=len(moments),frozen_gradient_players=0)
