"""保存版30の学習設定と重みをCPU評価へ接続する。"""
import hashlib
import json
from pathlib import Path

import numpy as np
import torch
from .static_mask import StaticMaskScope
from ASRCAISim1.plugins.HandyRLUtility.StandaloneHandyRLPolicy import StandaloneHandyRLPolicy
from ASRCAISim1.plugins.HandyRLUtility.distribution import getActionDistributionClass

HERE = Path(__file__).resolve().parent

def native(value):
    if isinstance(value, np.ndarray):
        return native(value.tolist())
    if isinstance(value, np.generic):
        return value.item()
    if isinstance(value, dict):
        return {k: native(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return type(value)(native(v) for v in value)
    return value

def getUserAgentClass(args=None):
    from .R8ContestPyAgentSample01 import R8ContestPyAgentSample01
    return R8ContestPyAgentSample01

def getUserAgentModelConfig(args=None):
    return json.loads((HERE/'agent_config.json').read_text())

def isUserAgentSingleAsset(args=None):
    return True

class CpuPolicy(StandaloneHandyRLPolicy):
    def step(self, observation, reward, done, info, agentFullName, observation_space, action_space):
        with torch.no_grad(), self._static_mask_scope:
            action = native(super().step(observation, reward, done, info, agentFullName,
                                         observation_space, action_space))
        if not done:
            if not action_space.contains(action):
                raise ValueError('モデル出力が行動空間外です')
            json.dumps(action, allow_nan=False)
        return action

def getUserPolicy(args=None):
    from .R8ContestTorchNNSampleForHandyRL import R8ContestTorchNNSampleForHandyRL
    args = args or {}
    if torch.cuda.is_available():
        raise RuntimeError('この評価はCUDA_VISIBLE_DEVICESを空にしてCPUで実行します')
    torch.set_num_threads(1)
    weight = HERE/'model.pth'
    expected = json.loads((HERE/'checkpoint.json').read_text())['sha256']
    if hashlib.sha256(weight.read_bytes()).hexdigest() != expected:
        raise ValueError('学習重みのハッシュが不一致です')
    config = json.loads((HERE/'model_config.json').read_text())
    # 配布Policyのstrict=Trueロード・機体名ごとのLSTM状態・resetを維持。
    policy = CpuPolicy(R8ContestTorchNNSampleForHandyRL, config, str(weight),
                       getActionDistributionClass, False)
    policy._static_mask_scope = StaticMaskScope(torch.nn.functional, torch.Tensor)
    return policy
