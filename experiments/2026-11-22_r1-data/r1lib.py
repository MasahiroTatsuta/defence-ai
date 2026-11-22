"""R1：記録した試合の入力から、R0のNNで各手番の行動の対数尤度を計算する（学習と検査で共用）。

- 入力：calls.jsonl.xz（全原票、packed JSON）。header の spaces（観測・行動空間のpickle）と、SubmissionAgent の手番の行。
- NN：提出ZIPと同じ R8ContestTorchNNSampleForHandyRL・model_config.json・model.pth。推論と同じく model.eval()
  （BatchNormは保存済みの統計、dropoutなし）で動かし、学習でも eval のまま勾配を流す。
- LSTMの状態は、各機体の最初の手番（cold）から記録どおりの順に1手ずつ進めて作る。推論時の
  StandaloneHandyRLPolicy.step と同じ計算（1手ずつ forward、状態を次へ渡す）を、機体の系列をバッチにまとめて行う。
- 損失から外す成分（規則がNNの選択を上書きした成分）は inventory.py の overridden を使う。
"""
import base64, json, lzma, pickle
import numpy as np

COMPONENTS = ('turn', 'pitch', 'target', 'shotInterval', 'shotThreshold')


def unpack(v):
    if not isinstance(v, dict):
        return v
    tag = v['@']
    if tag == 'array':
        return np.frombuffer(base64.b64decode(v['data'], validate=True), dtype=v['dtype']).reshape(v['shape']).copy()
    if tag == 'dict':
        return {unpack(k): unpack(x) for k, x in v['items']}
    if tag in ('tuple', 'list'):
        a = [unpack(x) for x in v['items']]
        return tuple(a) if tag == 'tuple' else a
    raise ValueError('unknown type tag')


def read_match(path, overridden=None, module='SubmissionAgent'):
    """1試合の1陣営（module）の機体ごとの系列。overridden は inventory の行ごとの上書き成分（行順）。"""
    header = None; seqs = {}; i = 0; colds = []
    with lzma.open(path, 'rt', encoding='utf-8') as f:
        for line in f:
            r = json.loads(line)
            if r['kind'] == 'header':
                header = r; continue
            if r['kind'] != 'step' or r['module'] != module:
                continue
            args = unpack(r['input']); agent = args[4]; assert agent == r['agent'] and r['neural']
            action = unpack(r['action']); assert isinstance(action, list) and len(action) == 1
            s = seqs.setdefault(agent, dict(agent=agent, obs=[], action=[], train=[]))
            ov = set(overridden[i]) if overridden is not None else set()
            s['obs'].append(args[0]); s['action'].append([int(action[0][k]) for k in COMPONENTS])
            s['train'].append([k not in ov for k in COMPONENTS]); colds.append(bool(r['cold']))
            i += 1
    assert header is not None and (overridden is None or i == len(overridden))
    # その陣営のPolicyは最初の1手だけがcold（NNを作る）。各機体のLSTM状態は、その機体の最初の手番で空から始まる
    # （StandaloneHandyRLPolicy.hidden は機体名ごと、resetで空）。
    assert colds and colds[0] and not any(colds[1:])
    spaces = pickle.loads(base64.b64decode(header['spaces'], validate=True))
    return spaces, list(seqs.values())


def build_model(module, observation_space, action_space, model_config, weight_path, device='cpu'):
    import torch
    from ASRCAISim1.plugins.HandyRLUtility.distribution import getActionDistributionClass
    cls = module.R8ContestTorchNNSampleForHandyRL
    model = cls(observation_space, action_space, getActionDistributionClass(action_space), json.loads(json.dumps(model_config)))
    model.load_state_dict(torch.load(weight_path, map_location='cpu'), strict=True)
    model.eval()
    return model.to(device)


def stack(items, device):
    """同じ構造の観測（dict/tuple/list/ndarray）をバッチ方向に積む"""
    import torch
    x = items[0]
    if isinstance(x, dict):
        return {k: stack([v[k] for v in items], device) for k in x}
    if isinstance(x, (tuple, list)):
        return type(x)(stack([v[j] for v in items], device) for j in range(len(x)))
    return torch.from_numpy(np.stack([np.asarray(v) for v in items])).contiguous().to(device)


def component_logits(model, policy):
    """forwardの出力 policy [B, D] を、行動空間の成分ごとの logits に分ける（推論と同じ分布クラスの分け方）"""
    dist = model.get_action_dist(policy)
    sub = dist.dists[0]  # Tuple（親機1機）→ Dict
    return {k: sub.dists[k].dist.logits for k in COMPONENTS}


def sequence_outputs(model, seqs, device='cpu', reference=None):
    """機体の系列のバッチを1手ずつ進め、各手番・各成分の log π(a|s)（[B,T,5]）と、
    reference（元のR0、勾配なし）があれば成分ごとのKL(π‖π_ref)と元のR0での log π_ref(a|s)（ともに[B,T,5]）を返す。valid は [B,T]。"""
    import torch
    B = len(seqs); T = max(len(s['obs']) for s in seqs)
    hidden = model.core_recurrent_block.init_hidden([B]); hidden = tuple(h.to(device) for h in hidden) if isinstance(hidden, tuple) else hidden
    ref_hidden = None
    if reference is not None:
        ref_hidden = reference.core_recurrent_block.init_hidden([B]); ref_hidden = tuple(h.to(device) for h in ref_hidden) if isinstance(ref_hidden, tuple) else ref_hidden
    logp = []; kl = []; ref_logp = []; valid = torch.zeros(B, T, dtype=torch.bool, device=device)
    actions = torch.full((B, T, len(COMPONENTS)), 0, dtype=torch.long, device=device)
    train = torch.zeros(B, T, len(COMPONENTS), dtype=torch.bool, device=device)
    for b, s in enumerate(seqs):
        n = len(s['obs']); valid[b, :n] = True
        actions[b, :n] = torch.tensor(s['action'], device=device); train[b, :n] = torch.tensor(s['train'], device=device)
    for t in range(T):
        obs = stack([s['obs'][min(t, len(s['obs']) - 1)] for s in seqs], device)  # 終わった系列は最後の観測で埋め、validで外す
        out = model(obs, hidden); hidden = out['hidden']
        lg = component_logits(model, out['policy'])
        lp = []
        for j, k in enumerate(COMPONENTS):
            l = torch.log_softmax(lg[k], dim=-1)
            lp.append(l.gather(-1, actions[:, t, j:j + 1]).squeeze(-1))
        logp.append(torch.stack(lp, dim=-1))
        if reference is not None:
            with torch.no_grad():
                ro = reference(obs, ref_hidden); ref_hidden = ro['hidden']; rl = component_logits(reference, ro['policy'])
            kk = []; rp = []
            for j, k in enumerate(COMPONENTS):
                rp.append(torch.log_softmax(rl[k], dim=-1).gather(-1, actions[:, t, j:j + 1]).squeeze(-1))
            ref_logp.append(torch.stack(rp, dim=-1))
            for k in COMPONENTS:
                l = torch.log_softmax(lg[k], dim=-1); r = torch.log_softmax(rl[k], dim=-1)
                legal = torch.isfinite(l) & torch.isfinite(r)  # 不合法（-inf）の選択肢はp=0。-inf同士の差のNaNが勾配へ入らないよう先に0へ置き換える
                ls = torch.where(legal, l, torch.zeros_like(l)); rs = torch.where(legal, r, torch.zeros_like(r))
                term = torch.where(legal, ls.exp() * (ls - rs), torch.zeros_like(ls))
                kk.append(term.sum(-1))
            kl.append(torch.stack(kk, dim=-1))
    out = dict(logp=torch.stack(logp, dim=1), valid=valid, train=train & valid.unsqueeze(-1))
    if reference is not None:
        out['kl'] = torch.stack(kl, dim=1); out['ref_logp'] = torch.stack(ref_logp, dim=1)
    return out
