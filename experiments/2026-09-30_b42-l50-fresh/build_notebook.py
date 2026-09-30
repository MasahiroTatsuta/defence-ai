"""検証済みCPU実行器を再使用し、同じ固定計画の4分割Notebookを生成する。"""
import ast
import copy
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREVIOUS = ROOT/'experiments/2026-09-30_cpu-weight-resume50'
ARCHIVE = PREVIOUS/'recovered/cpu_weights_resume50_20260930T030335Z_65c3d7'


def read(path): return json.loads(Path(path).read_text())
def digest(data): return hashlib.sha256(data).hexdigest()


def build():
    nb = read(ROOT/'kaggle_nb/notebooks/cpu_weight_resume50.ipynb')
    old = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
    values = {n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(old[0]).body
              if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
              and n.targets[0].id in ('SPEC', 'COMP_SPEC', 'COMP_FILES', 'HELPER_FILES')}
    inherited = values['COMP_SPEC']
    keep = ('weight_zip_name', 'weight_zip_sha256', 'weight_zip_bytes', 'weight_manifest',
            'checkpoint_text', 'agent_text', 'agent_sha256')
    spec = {k: copy.deepcopy(inherited[k]) for k in keep}
    spec.update(schema=1, revision=1, experiment='b42_l50_fresh', baseline_commit='f5950a0',
                candidates=['L50', 'B42'], opponents=['H4', 'BenchMark'], colors=['Red', 'Blue'],
                seeds=list(range(26093010, 26093030)), smoke_seeds=[26093000],
                planned_matches=168, planned_evaluation_matches=160, planned_parts=4,
                deadline_seconds=21600, match_timeout_seconds=600, auto_adopt=False,
                primary='paired_seed_mean_B42_minus_L50_vs_H4',
                selection_rule='H4 positive 2 SE; no opponent/color negative 2 SE; zero SE positive uncertain, negative adverse',
                runtime_kernel='masahirotatsuta/defence-ai4', runtime_version=2,
                weights_kernel='masahirotatsuta/defence-ai11', weights_version=1,
                initializer='eager_dependency', previous_results_included=False,
                sample_size_reason='20 fresh seeds, fixed CPU budget compromise; no promised power',
                base_spec=values['SPEC'])
    parts = []
    for part in range(1, 5):
        seeds = spec['seeds'][(part-1)*5:part*5]
        schedule = []
        phases = ([('smoke', 26093000)] if part == 1 else []) + [('evaluation', s) for s in seeds]
        for phase, seed in phases:
            for oi, opponent in enumerate(spec['opponents']):
                for ci, color in enumerate(spec['colors']):
                    candidates = spec['candidates'][::(-1 if (seed+oi+ci) % 2 else 1)]
                    schedule.extend([[phase, seed, color, opponent, c] for c in candidates])
        parts.append(dict(part=part, seeds=seeds, schedule=schedule, planned_matches=len(schedule)))
    spec['parts'] = parts
    spec['schedule'] = [s for p in parts for s in p['schedule']]
    assert len(spec['schedule']) == len({tuple(s) for s in spec['schedule']}) == 168
    assert not set(spec['seeds']+spec['smoke_seeds']) & set(inherited['seeds']+inherited['smoke_seeds'])
    helpers = {n: v for n, v in values['COMP_FILES'].items()
               if n not in ('resume_verified.py', 'analyze_resume.py', 'analyze_weights.py', 'full_replay_check.py',
                            'resume_state.py', 'replay_check.py', 'replay_inputs.py')}
    helpers['fresh_analysis.py'] = (HERE/'fresh_analysis.py').read_text()
    spec['helper_sha256'] = {n: digest(v.encode()) for n, v in {**values['HELPER_FILES'], **helpers}.items()}
    # セル4も計画に固定。plan_idは自身以外の内容（ソースSHAを含む）のSHA。
    runner = (HERE/'run_part.py').read_text()
    spec['runner_sha256'] = digest(runner.encode())
    spec['plan_id'] = digest(json.dumps(spec, sort_keys=True, ensure_ascii=False).encode())
    assert helpers['compare_validate.py'] == (ARCHIVE/'helpers/compare_validate.py').read_text()
    all_codes = []
    for part in parts:
        lines = [f"PART = {part['part']}\n"]
        for line in old[0].splitlines(True):
            if line.startswith('COMP_SPEC = '): line = f'COMP_SPEC = {spec!r}\n'
            if line.startswith('COMP_FILES = '): line = f'COMP_FILES = {helpers!r}\n'
            lines.append(line)
        first = ''.join(lines).replace("('cpu_weights_resume50_'", "(f'cpu_b42_l50_p{PART}_'")
        first = first.replace('planned_matches=132)', f"planned_matches={part['planned_matches']}, part=PART, run_id=OUT.name)")
        first = first.replace("state['comparison'] = COMP_SPEC", "state['comparison'] = COMP_SPEC\n    state['plan_id'] = COMP_SPEC['plan_id']")
        first = first.replace("'CPU比較再開の保存先:'", "'B42/L50追加探索の保存先:'")
        first = first.replace("'予定: 引継ぎ82戦＋新規50戦'", f"'第{part['part']}/4回・新規{part['planned_matches']}戦'")
        codes = [first, old[1], old[2], runner]
        intro = f"# 実行対象：第{part['part']}/4回、{part['planned_matches']}戦\n\n" + (HERE/'plan.md').read_text()
        if part['part'] != 1:
            intro = intro.replace('cpu_b42_l50_part1.ipynb` をImport', f"cpu_b42_l50_part{part['part']}.ipynb` をImport")
        cells = [dict(cell_type='markdown', metadata={}, source=intro.splitlines(True))]
        markdown = intro
        for i, code in enumerate(codes, 1):
            ast.parse(code)
            cells.append(dict(cell_type='code', metadata={}, execution_count=None, outputs=[], source=code.splitlines(True)))
            markdown += f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
        output = json.dumps(dict(nbformat=4, nbformat_minor=4, metadata=nb['metadata'], cells=cells), ensure_ascii=False, indent=1)+'\n'
        assert len(output.encode()) < 1000000
        stem = ROOT/f"kaggle_nb/notebooks/cpu_b42_l50_part{part['part']}"
        stem.with_suffix('.ipynb').write_text(output)
        Path(str(stem)+'_cells.md').write_text(markdown)
        all_codes.append(codes)
    (HERE/'manifest.json').write_text(json.dumps(spec, ensure_ascii=False, indent=2)+'\n')
    print('生成: 4 Notebook / 48 + 40 + 40 + 40 = 168戦 / plan', spec['plan_id'])
    return all_codes, spec


if __name__ == '__main__': build()
