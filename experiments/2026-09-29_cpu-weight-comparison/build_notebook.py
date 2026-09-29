"""実績のあるオフライン復元/計測を使い、3重み入力ZIPと4セルを生成。"""
import ast
import hashlib
import json
from pathlib import Path
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARCHIVE = ROOT/'experiments/2026-09-27_shot-threshold/recovered/shot_threshold_20260928T013434Z_92442c'
INPUT_DIR = ROOT/'checkpoints/2026-09-29_cpu-weight-comparison'
ZIP_NAME = 'cpu_weight_candidates_20260929.zip'
WEIGHTS = {
    'A26': ('checkpoints/2026-09-28_h4-gpu-comparison/gpu_h4_compare_20260928T115539Z_e085a7/A_control/training/20260928120313/policies/checkpoints/Learner-26.pth',
            'e0218208c09383d53b2b5145a6df14faf7497f704915309b862a462f0d4ac0d8', 1, 26, 17580),
    'B42': ('checkpoints/2026-09-29_h4-numeric-diagnostics/gpu_h4_diag_20260929T013847Z_a1ac36/B_h4/training/20260929014703/policies/checkpoints/Learner-42.pth',
            '22da0d2b3ae24da6206f4658d2fbee7e3c94a082070be770ede5a014eeff1a33', 2, 42, 19159),
}


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def constants(code):
    return {n.targets[0].id: ast.literal_eval(n.value) for n in ast.parse(code).body
            if isinstance(n, ast.Assign) and isinstance(n.targets[0], ast.Name)
            and n.targets[0].id in ('SPEC', 'HELPER_FILES')}


def build():
    nb = json.loads((ROOT/'kaggle_nb/notebooks/submission_offline_check.ipynb').read_text())
    base = [''.join(c['source']) for c in nb['cells'] if c['cell_type'] == 'code']
    frozen = constants(base[0]); source_spec = frozen['SPEC']
    zip_path = ROOT/'submissions'/source_spec['zip_name']
    assert digest(zip_path.read_bytes()) == source_spec['zip_sha256']
    with zipfile.ZipFile(zip_path) as archive:
        blobs = {'weights/L50.pth': archive.read('model.pth')}
        checkpoints = {'L50': archive.read('checkpoint.json').decode()}
    assert digest(blobs['weights/L50.pth']) == source_spec['agent_files']['model.pth']
    candidates = {'L50': dict(file='weights/L50.pth', sha256=source_spec['agent_files']['model.pth'],
        bytes=len(blobs['weights/L50.pth']), source_kernel='masahirotatsuta/defence-ai2', source_version=4,
        source_run='training/20260921142314', epoch=50, optimizer_updates=38126,
        note='固定提出候補Learner-50。追加学習の共通初期値。')}
    for name, (path, sha, version, epoch, updates) in WEIGHTS.items():
        blob = (ROOT/path).read_bytes(); assert digest(blob) == sha
        filename = f'weights/{name}.pth'; blobs[filename] = blob
        candidates[name] = dict(file=filename, sha256=sha, bytes=len(blob),
            source_kernel='masahirotatsuta/defence-ai7', source_version=version,
            source_checkpoint=path, epoch=epoch, optimizer_updates=updates,
            note='元Learner-50からの追加学習カウンタ。CPU対戦性能は未確認。')
        checkpoints[name] = json.dumps(dict(candidate=name, **candidates[name]), ensure_ascii=False, indent=2)+'\n'
    manifest = dict(schema=1, bundle='cpu_weight_candidates_20260929', candidates=candidates,
                    note='CPU比較用入力。提出用ZIPではない。A約3h/B診断付き約4hの固定候補比較。')
    blobs['cpu_weights_manifest.json'] = (json.dumps(manifest, ensure_ascii=False, indent=2)+'\n').encode()
    INPUT_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(INPUT_DIR/ZIP_NAME, 'w', compression=zipfile.ZIP_DEFLATED) as archive:
        for name, blob in sorted(blobs.items()):
            info = zipfile.ZipInfo(name, (2026, 9, 29, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED; info.external_attr = 0o100644 << 16
            archive.writestr(info, blob)
    (HERE/'weight_manifest.json').write_bytes(blobs['cpu_weights_manifest.json'])
    names = ('trace_io.py', 'compare_trace.py', 'guard_core.py', 'instrument_deploy.py',
             'experiment_runtime.py', 'compare_results.py', 'compare_validate.py', 'inspect_decisions.py',
             'check_outputs.py', 'threshold_core.py', 'action_timing.py')
    helpers = {name: (ARCHIVE/'helpers'/name).read_text() for name in names}
    helpers.update({name:(HERE/name).read_text() for name in ('weight_inputs.py', 'analyze_weights.py')})
    order = ['L50', 'A26', 'B42']; schedule = []
    for phase, seeds in (('smoke', [26092900]), ('evaluation', list(range(26092910, 26092920)))):
        for seed in seeds:
            for opponent in ('H4', 'BenchMark'):
                for color in ('Red', 'Blue'):
                    rotation = (len(schedule)//3) % 3
                    for candidate in order[rotation:]+order[:rotation]:
                        schedule.append([phase, seed, color, opponent, candidate])
    assert len(schedule) == 132
    spec = dict(schema=1, candidates=order, opponents=['H4', 'BenchMark'], colors=['Red', 'Blue'],
        seeds=list(range(26092910, 26092920)), smoke_seeds=[26092900], schedule=schedule,
        planned_matches=132, planned_evaluation_matches=120, deadline_seconds=8*3600, match_timeout_seconds=600,
        baseline_commit='f4e87ab', instrumentation_run=ARCHIVE.name, runtime_kernel='masahirotatsuta/defence-ai4', runtime_version=2,
        weight_zip_name=ZIP_NAME, weight_zip_sha256=digest((INPUT_DIR/ZIP_NAME).read_bytes()),
        weight_zip_bytes=(INPUT_DIR/ZIP_NAME).stat().st_size, weight_manifest=manifest, checkpoint_text=checkpoints,
        auto_adopt=False, primary='H4 paired seed-mean A26-L50 and B42-L50; independent retest required',
        helper_sha256={name:digest(content.encode()) for name,content in {**frozen['HELPER_FILES'], **helpers}.items()},
        base_notebook_code_sha256=[digest(c.encode()) for c in base[:3]])
    addition = f'\nCOMP_SPEC = {spec!r}\nCOMP_FILES = {helpers!r}\n'+'''
try:
    for name, content in COMP_FILES.items():
        (HELPERS/name).write_text(content)
    for name, expected in COMP_SPEC['helper_sha256'].items():
        assert sha(HELPERS/name) == expected, name
    state['comparison'] = COMP_SPEC
    save(OUT/'comparison_spec.json', COMP_SPEC)
    from weight_inputs import prepare_weights
    WEIGHTS = OUT/'weights_input'
    state['weight_input'] = prepare_weights('/kaggle/input', WEIGHTS, COMP_SPEC)
    print('CPU比較の保存先:', OUT, '予定:', COMP_SPEC['planned_matches'], '戦', flush=True)
except Exception as exc:
    state.update(status='failed', reason=str(exc))
    raise
finally:
    save(OUT/'summary.json', state)
'''
    first = base[0].replace('submission_offline_', 'cpu_weights_').replace('STARTED+3*3600', 'STARTED+8*3600').replace('planned_matches=8', 'planned_matches=132')
    codes = [first+addition, base[1], base[2], (HERE/'run_comparison.py').read_text()]
    intro = (HERE/'plan.md').read_text(); markdown = intro
    out = dict(nbformat=4, nbformat_minor=4, metadata=nb['metadata'], cells=[dict(cell_type='markdown', metadata={}, source=intro.splitlines(True))])
    for i, code in enumerate(codes, 1):
        ast.parse(code)
        out['cells'].append(dict(cell_type='code', metadata={}, execution_count=None, outputs=[], source=code.splitlines(True)))
        markdown += f'\n## セル{i}\n\n```python\n{code.rstrip()}\n```\n'
    data = json.dumps(out, ensure_ascii=False, indent=1)+'\n'
    assert len(data.encode()) < 1000000
    (ROOT/'kaggle_nb/notebooks/cpu_weight_comparison.ipynb').write_text(data)
    (ROOT/'kaggle_nb/notebooks/cpu_weight_comparison_cells.md').write_text(markdown)
    (HERE/'manifest.json').write_text(json.dumps(spec, ensure_ascii=False, indent=2)+'\n')
    print('CPU比較Notebook:', len(data.encode()), 'bytes / 重みZIP:', spec['weight_zip_bytes'], 'bytes / 132戦')
    return codes, spec


if __name__ == '__main__':
    build()
