"""実GPU270原本を固定して別payloadへ展開。学習やRay起動はしない。"""
import argparse
import ast
import copy
import hashlib
import json
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT / 'experiments/2026-10-17_gpu-pool-main/job01/recovered/files/gpu_pool_main_20261017T054846Z_7cf82a'
PINS = {
    'inventory.json': 'd46a81f0e8831712fe958960190063b736e879d71ce81c20e39457283864b710',
    'repo/handyrl/train.py': '0c53eecf89d52f19fc62b350b34ff1daa19be6fbda4f9533e4a0f827a3ba2a02',
    'repo/handyrl/ReplayBuffer.py': '27ecd3bea03dadbf31cbf42ebb18ddc1fd866c98d63400035765dab2d37162c5',
    'main/B/config.json': 'cd9049f4d3b89f3ea4d77a932850a63f91b276ab7f50452e999d7e2f9bc8e1dc',
}


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + '\n')


def patch_train(source):
    anchor = '        summed_advantages = sum(advantages.values())'
    capture = '            self.diagnostic.begin(batch, hidden)'
    if source.count(anchor) != 1 or source.count(capture) != 1:
        raise ValueError('unexpected trainer structure')
    changed = source.replace(anchor, '        summed_advantages = actor_advantage(advantages, args, batch)')
    changed = changed.replace(capture, capture + '\n            capture_smoke_batch(self, batch, hidden)')
    changed = 'from reward_factor import actor_advantage, capture_smoke_batch\n' + changed
    # 逆変換したASTは元と完全一致。優先度・両Critic・損失/更新式を変更しない。
    restored = changed.split('\n', 1)[1].replace(
        '        summed_advantages = actor_advantage(advantages, args, batch)', anchor).replace(
        capture + '\n            capture_smoke_batch(self, batch, hidden)', capture)
    if ast.dump(ast.parse(source)) != ast.dump(ast.parse(restored)):
        raise ValueError('patch changed another training expression')
    ast.parse(changed)
    return changed


def patch_replay(source):
    anchor = '    def __init__(self, args):\n        self.args = args\n        self.episodes = deque()'
    if source.count(anchor) != 1:
        raise ValueError('unexpected replay constructor')
    replacement = anchor.replace('        self.episodes',
        "        seed = args['r1_replay_seed']\n"
        "        if type(seed) is not int or not 0 <= seed < 2**32:\n"
        "            raise ValueError('invalid fixed replay RNG seed')\n"
        "        random.seed(seed)\n        np.random.seed(seed)\n        self.episodes")
    changed = source.replace(anchor, replacement)
    ast.parse(changed)
    return changed


def make_pair(base, out, mode, runtime_root):
    if mode not in ('smoke', 'main'):
        raise ValueError('unknown mode')
    seed = 26111000 if mode == 'smoke' else 26120000
    replay_seed = 26115001 if mode == 'smoke' else 26124001
    result = {}
    for arm, alpha in [('R0', 1), ('R1', 0)]:
        cfg = copy.deepcopy(base)
        # 元GPU270絶対パスを新runtimeへ置換し、構造や相手クラスを保持。
        def paths(value):
            if isinstance(value, dict):
                return {k: paths(v) for k, v in value.items()}
            if isinstance(value, list):
                return [paths(v) for v in value]
            if isinstance(value, str):
                return value.replace('/kaggle/working/' + SOURCE.name, str(runtime_root))
            return value
        cfg = paths(cfg)
        cfg['save_dir'] = str(Path(out) / arm / 'training')
        pool = dict(cfg['pool'], arm='B', mode=mode, seed=seed,
                    seconds=1800 if mode == 'smoke' else 10800,
                    max_issued=4 if mode == 'smoke' else 2048)
        cfg['pool'] = pool
        cfg['match_maker_args'].update(seed=seed, pool=copy.deepcopy(pool))
        args = cfg['train_args']['Learner']
        if args['policy_to_imitate'] or cfg['match_maker_args']['match_config']['expert_ratio'] != 0:
            raise ValueError('imitation is outside R0/R1 scope')
        args.update(seed=seed, actor_return_weight=alpha, r1_replay_seed=replay_seed,
                    r1_capture_smoke=mode == 'smoke')
        result[arm] = cfg
    normalized = []
    for cfg in result.values():
        cfg = copy.deepcopy(cfg)
        cfg.pop('save_dir')
        cfg['train_args']['Learner'].pop('actor_return_weight')
        normalized.append(cfg)
    if normalized[0] != normalized[1]:
        raise ValueError('extra R0/R1 config differences')
    return result


def prepare(out, runtime_root):
    out = Path(out)
    if out.exists():
        raise FileExistsError('fresh payload directory required')
    for name, expected in PINS.items():
        if sha(SOURCE / name) != expected:
            raise ValueError('frozen source SHA differs: ' + name)
    inventory = json.loads((SOURCE / 'inventory.json').read_bytes())
    names = [name for name in inventory if name.startswith(('repo/', 'helpers/')) or name == 'binding.json']
    for name in names:
        receipt = inventory[name]
        if (not (SOURCE / name).resolve().is_relative_to(SOURCE.resolve())
                or (SOURCE / name).stat().st_size != receipt['bytes'] or sha(SOURCE / name) != receipt['sha256']):
            raise ValueError('runtime source differs: ' + name)
    out.mkdir(parents=True)
    for name in names:
        path = out / name
        path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(SOURCE / name, path)
    shutil.copyfile(SOURCE / 'repo/handyrl/train.py', out / 'reference_train.py')
    for name, patch in [('train.py', patch_train), ('ReplayBuffer.py', patch_replay)]:
        path = out / 'repo/handyrl' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(patch((SOURCE / 'repo/handyrl' / name).read_text()))
    for name in ('reward_factor.py', 'gpu_verify.py', 'run_smoke.py'):
        shutil.copyfile(HERE / name, out / name)
    base = json.loads((SOURCE / 'main/B/config.json').read_bytes())
    for mode in ('smoke', 'main'):
        configs = make_pair(base, Path(runtime_root) / mode, mode, runtime_root)
        for arm, cfg in configs.items():
            save(out / mode / arm / 'config.json', cfg)
    outputs = {str(p.relative_to(out)): sha(p) for p in sorted(out.rglob('*')) if p.is_file()}
    save(out / 'manifest.json', dict(status='prepared_not_launched', frozen_inputs=PINS, output_sha256=outputs,
        runtime_root=str(runtime_root), order=['R0', 'R1'], pool_internal_arm='B',
        gpu_native_verification='pending', full_runtime_overlay='prepared_not_executed',
        note='実GPU270のrepo/helpersを全SHA照合して復元。指定native環境の構築とlive Input/割当確認は別ゲート。'))
    return outputs


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--runtime-root', type=Path, default=Path('/kaggle/working/reward_r1'))
    args = parser.parse_args()
    prepare(args.out, args.runtime_root)
