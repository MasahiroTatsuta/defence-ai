"""提出Policyをそのまま1回だけ呼ぶ固定相手。import時にtorch/nativeを読み込まない。"""
import importlib
from pathlib import Path
import hashlib


def verify_package(module, members):
    root=Path(module.__file__).resolve().parent
    actual={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in root.iterdir() if p.is_file()}
    if actual!=members:
        raise ValueError('fixed opponent package differs from submitted C0')


class FrozenL50Policy:
    """1陣営1Policy・4機別hidden。factory/step/resetの回数も提出Policyに合わせる。"""
    def __init__(self, factory, args=None, *, allowed_names=None):
        self.policy=factory(args or {})
        self.allowed_names=None if allowed_names is None else frozenset(allowed_names)
        self.ready=False
        self.resets=0
        self.calls=0

    def reset(self):
        self.policy.reset()
        self.ready=True
        self.resets+=1

    def step(self, observation, reward, done, info, agentFullName, observation_space, action_space):
        if not self.ready:
            raise RuntimeError('fixed Policy must be reset before first action')
        if self.allowed_names is not None and agentFullName not in self.allowed_names:
            raise ValueError('fixed Policy team/player mismatch')
        self.calls+=1
        # 変換、NN再forward、sampling、hidden更新、warmupを重ねない。
        return self.policy.step(observation,reward,done,info,agentFullName,observation_space,action_space)


def make_frozen(module_name, members, args=None, *, factory=None, allowed_names=None):
    module=importlib.import_module(module_name)
    verify_package(module,members)
    return FrozenL50Policy(factory or module.getUserPolicy,args,allowed_names=allowed_names)
