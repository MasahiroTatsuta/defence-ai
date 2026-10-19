"""既存検査済みNotebookから実行helperを抽出し、D0の全8カードを固定する。通信なし。"""
import ast
import hashlib
import json
from pathlib import Path
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NOTEBOOK = 'kaggle_nb/notebooks/timing_resume_j01.ipynb'
NOTEBOOK_SHA = '9774160acb07905d418ea629a7e150e587e15d71e5cfa960b8266ec86f95dce8'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def main():
    pins = {
        'experiments/2026-10-16_pool-and-training-plan/reward_spec.json': 'b56871466bc39274b5f0e084ce6f7ed33f9404bc164b957d657ab4b604350bd1',
        'simulator/sample/scripts/R8Contest/HandyRLSample/configs/R8_contest_agent_ruler_reward_models.json': 'dfd1fc37c597a3708c8f1a93b893a2497220ba08929e136a22374b109213de2b',
        'experiments/2026-10-19_seminar-gap-review/comparison_spec.json': '1b2ea4018d81a16c78c71b4ea173c860e9d0ddb84875b06b7f35f64a066d7f61',
    }
    for name, pin in pins.items():
        if sha(ROOT / name) != pin:
            raise ValueError('frozen D0 prerequisite changed: ' + name)
    nbpath = ROOT / NOTEBOOK
    if sha(nbpath) != NOTEBOOK_SHA:
        raise ValueError('inherited notebook changed')
    tree = ast.parse(json.loads(nbpath.read_bytes())['cells'][0]['source'])
    payload = next(ast.literal_eval(n.value) for n in tree.body if isinstance(n, ast.Assign)
                   and any(isinstance(t, ast.Name) and t.id == 'HELPER_FILES' for t in n.targets))
    runtime = HERE / 'runtime'
    runtime.mkdir(exist_ok=True)
    for name, content in payload.items():
        if Path(name).name != name:
            raise ValueError('unsafe helper name')
        path = runtime / name
        if path.exists() and path.read_text() != content:
            raise ValueError('refuse inherited helper overwrite')
        path.write_text(content)
    old = ROOT / 'experiments/2026-10-16_pool-and-training-plan'
    r0 = json.loads((old / 'reward_spec.json').read_bytes())
    config = json.loads((ROOT / 'simulator/sample/scripts/R8Contest/HandyRLSample/configs/R8_contest_agent_ruler_reward_models.json').read_bytes())
    models = {name: config['Factory']['Reward'][name] for name in r0['models']}
    if models != r0['models']:
        raise ValueError('R0 reward configuration changed')
    binding = dict(preimplementation_commit='921bd991', seed=26110100, gamma=.997,
                   active_order=r0['active_order'], reward_models=models,
                   python_sources={name: sha(ROOT / 'simulator/sample/modules/r8_contest_sample/r8_contest_sample' / (name + '.py'))
                                   for name in ['R8ContestPyRewardSample01', 'R8ContestPyRewardSample02']},
                   runtime_helpers={n: sha(runtime / n) for n in payload},
                   probe_sources={n: sha(HERE / n) for n in ['reward_ast.py', 'reward_ledger.py', 'reward_probe.py',
                                  'd0_worker.py', 'run_d0.py', 'verify_neutrality.py', 'prepare.py']},
                   inherited_notebook=dict(path=NOTEBOOK, sha256=NOTEBOOK_SHA),
                   frozen_prerequisites=pins,
                   native_source_sha256={n: sha(ROOT / n) for n in [
                       'simulator/user_plugins/BasicAirToAirCombatModels01/src/BasicAACReward01.cpp',
                       'simulator/src/Reward.cpp', 'simulator/src/SimulationManager.cpp']})
    save(HERE / 'binding.json', binding)
    # C0 ZIPをそのまま各fresh processに配置する。candidate/重みの差替えなし。
    archives = {}
    for name, file in [('C0', 'learner50_20261014_candidate.zip'), ('H4', 'h4_20261013_candidate.zip')]:
        path = ROOT / 'submissions' / file
        with zipfile.ZipFile(path) as z:
            if z.testzip() is not None:
                raise ValueError('archive CRC failure')
            archives[name] = dict(path=str(path.relative_to(ROOT)), sha256=sha(path),
                                  members={n: hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()})
    expected = json.loads((ROOT / 'experiments/2026-10-19_seminar-gap-review/comparison_spec.json').read_bytes())
    if any(v['sha256'] != expected['archives'][k]['sha256'] for k, v in archives.items()):
        raise ValueError('fixed archive changed')
    cards = []
    for opponent in ['H4', 'FrozenL50']:
        for color in ['Red', 'Blue']:
            block = f'D0_{opponent}_{color}'
            for mode in ['baseline', 'detail']:
                cards.append(dict(card_id=block + '_' + mode, block_id=block, mode=mode, opponent=opponent,
                                  color=color, seed=binding['seed'], variant='C0', stage='reward_diagnostic',
                                  performance_samples_added=0))
    save(HERE / 'plan.json', dict(status='implementation_prepared_native_unverified', cards=cards, archives=archives,
         reward_binding_sha256=sha(HERE / 'binding.json'), initial_gate='first complete baseline/detail pair plus independent audit',
         runtime_seconds=18000, per_match_seconds=1800, output_cap_bytes=2 * 1024**3,
         per_match_cap_bytes=256 * 1024**2, offline=True, action_seconds=3., memory_gib=7.5, cpu_vcpus=4,
         stages=['first_pair', 'remaining_three_pairs'], new_training=0, native_runs=0))
    print('D0 8カード/38既存helperを固定。native・通信・モデルロード0。')


if __name__ == '__main__':
    main()
