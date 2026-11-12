"""Frozen R0 with a learned, bounded context mixture. Kaggle Python 3.10/torch 2.7.

Only ordinary Agent observations and frozen NN outputs enter the adapter.
No simulator access, new target identity, online update, or extra sampling.
"""
import copy
import math
import torch
from torch import nn
from ASRCAISim1.plugins.HandyRLUtility.model import ModelBase

EXPERTS = 3
WIDTH = 32
LOGIT_BOUND = 0.25
ADAPTER_SEED = 27909000
MODIFIED_ACTIONS = ('turn', 'pitch', 'shotInterval', 'shotThreshold')
ENTITIES = ('friend', 'enemy', 'enemy_2d', 'friend_missile', 'enemy_missile')


def pooled(values, mask):
    """Symmetric mean/min/max/count; canonical summation order, zero empty set."""
    batch, width = values.shape[0], values.shape[-1]
    values = values.reshape(batch, -1, width)
    mask = mask.reshape(batch, -1).eq(1)
    if not bool(torch.isfinite(values).all()):
        raise ValueError('nonfinite observation')
    count = mask.sum(dim=1, keepdim=True)
    valid = mask.unsqueeze(-1)
    # Sort independently per feature before reduction; slot permutations don't alter sum order.
    total = torch.sort(torch.where(valid, values, 0.0), dim=1).values.sum(dim=1)
    minimum = torch.where(valid, values, torch.inf).amin(dim=1)
    maximum = torch.where(valid, values, -torch.inf).amax(dim=1)
    minimum = torch.where(count > 0, minimum, 0.0)
    maximum = torch.where(count > 0, maximum, 0.0)
    return torch.cat((total / count.clamp(min=1), minimum, maximum,
                      count.to(values.dtype) / values.shape[1]), dim=-1)


class SwitchResidualModel(ModelBase):
    def __init__(self, obs_space, ac_space, action_dist_class, model_config,
                 *, base_model_class=None):
        super().__init__(obs_space, ac_space, action_dist_class, model_config)
        if base_model_class is None:
            from .R8ContestTorchNNSampleForHandyRL import R8ContestTorchNNSampleForHandyRL
            base_model_class = R8ContestTorchNNSampleForHandyRL
        if len(ac_space.spaces) != 1 or tuple(obs_space['parent'].shape) != (1, 30):
            raise ValueError('this release requires the fixed single-parent R0 observation')
        self.base = base_model_class(obs_space, ac_space, action_dist_class, copy.deepcopy(model_config))
        self.base.requires_grad_(False)
        self.base.eval()
        self.critic_keys = tuple(model_config['critic'])
        if set(self.critic_keys) != {'value', 'return'}:
            raise ValueError('unexpected R0 critic contract')
        self.slices = {}
        offset = 0
        for key, space in ac_space[0].spaces.items():
            if not hasattr(space, 'n'):
                raise ValueError('only fixed discrete R0 action heads supported')
            self.slices[key] = (offset, offset + int(space.n))
            offset += int(space.n)
        if offset != self.action_dim or set(self.slices) != set(MODIFIED_ACTIONS) | {'target'}:
            raise ValueError('unexpected action space')
        if self.slices['target'][1] - self.slices['target'][0] != 6:
            raise ValueError('R0 target head must have dummy + five observed tracks')
        self.entity_names = tuple(key for key in ENTITIES if key in obs_space.spaces)
        self.has_relative = 'friend_enemy_relative' in obs_space.spaces
        self.common_dim = math.prod(obs_space['common'].shape)
        # Parent old target one-hot 5 slots becomes one firing indicator: 30 - 5 + 1.
        context_dim = 26 + self.common_dim + self.action_dim + len(self.critic_keys)
        context_dim += sum(3 * obs_space[key].shape[-1] + 1 for key in self.entity_names)
        if self.has_relative:
            # Preserve self vs other friends, but no enemy/friendly row identity in either pool.
            context_dim += 2 * (3 * obs_space['friend_enemy_relative'].shape[-1] + 1)
        self.context_dim = context_dim
        self.corrected_dim = sum(self.slices[key][1] - self.slices[key][0] for key in MODIFIED_ACTIONS)
        # Adapter initialization must not advance the R0 Policy sampler's random stream.
        with torch.random.fork_rng(devices=[]):
            torch.manual_seed(ADAPTER_SEED)
            self.gate = nn.Sequential(nn.Linear(context_dim, WIDTH), nn.Tanh(), nn.Linear(WIDTH, EXPERTS))
            self.experts = nn.ModuleList([
                nn.Sequential(nn.Linear(context_dim, WIDTH), nn.Tanh(), nn.Linear(WIDTH, self.corrected_dim))
                for _ in range(EXPERTS)])
            self.critics = nn.ModuleDict({key: nn.Sequential(
                nn.Linear(context_dim, WIDTH), nn.Tanh(), nn.Linear(WIDTH, 1)) for key in self.critic_keys})
            for head in list(self.experts) + list(self.critics.values()):
                nn.init.zeros_(head[-1].weight)
                nn.init.zeros_(head[-1].bias)
        self.last_diagnostics = None

    def train(self, mode=True):
        super().train(mode)
        self.base.eval()
        return self

    def init_hidden(self, batch_size=None):
        return self.base.init_hidden(batch_size)

    def trainable_parameters(self):
        return (p for p in self.parameters() if p.requires_grad)

    def context(self, obs, output):
        parent = obs['parent'][:, 0]
        # Previous-shot command is an observed command, not proof of an actual Shot event.
        parent = torch.cat((parent[:, :4], parent[:, 4:9].sum(dim=-1, keepdim=True), parent[:, 9:]), dim=-1)
        features = [parent, obs['common'].reshape(parent.shape[0], -1)]
        masks = obs['observation_mask']
        for key in self.entity_names:
            features.append(pooled(obs[key], masks[key]))
        if self.has_relative:
            value, valid = obs['friend_enemy_relative'], masks['friend_enemy_relative']
            features.append(pooled(value[:, :1], valid[:, :1]))
            features.append(pooled(value[:, 1:], valid[:, 1:]))
        logits = output['policy'].detach()
        if bool(torch.isnan(logits).any()) or bool(torch.isposinf(logits).any()):
            raise ValueError('invalid frozen logits')
        begin, end = self.slices['target']
        # Target is not modified; for context only, remove slot ordering before finite conversion.
        canonical = torch.cat((logits[:, :begin + 1], torch.sort(logits[:, begin + 1:end], dim=-1).values,
                               logits[:, end:]), dim=-1)
        features.append(torch.where(torch.isfinite(canonical), canonical, 0.0))
        features.extend(output[key].detach() for key in self.critic_keys)
        context = torch.cat(features, dim=-1).detach()
        if context.shape[-1] != self.context_dim or not bool(torch.isfinite(context).all()):
            raise ValueError('invalid contextual input')
        return context.tanh()

    def forward(self, obs, state, seq_len=None, mask=None):
        with torch.no_grad():
            base = self.base(obs, state, seq_len, mask)
        context = self.context(obs, base)
        gate = self.gate(context).softmax(dim=-1)
        experts = torch.stack([head(context) for head in self.experts], dim=1)
        delta = LOGIT_BOUND * (experts * gate.unsqueeze(-1)).sum(dim=1).tanh()
        alive = obs['observation_mask']['parent'][:, :1].eq(1)
        # No actor update for an invalid parent, including when loss masks are accidentally absent.
        delta = torch.where(alive, delta, delta.detach() * 0.0)
        policy = base['policy'].clone()
        offset = 0
        for key in MODIFIED_ACTIONS:
            begin, end = self.slices[key]
            width = end - begin
            correction = delta[:, offset:offset + width]
            original = base['policy'][:, begin:end]
            policy[:, begin:end] = torch.where(torch.isfinite(original), original + correction, original)
            offset += width
        result = dict(base)
        result['policy'] = policy
        for key in self.critic_keys:
            correction = self.critics[key](context)
            result[key] = base[key] + torch.where(alive, correction, correction.detach() * 0.0)
        # Detached inspection only; no side-channel feature, RNG, sampling, or extra output keys.
        self.last_diagnostics = {'gate': gate.detach(), 'delta': delta.detach(), 'alive': alive.detach()}
        return result
