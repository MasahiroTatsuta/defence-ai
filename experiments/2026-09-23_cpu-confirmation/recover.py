"""160戦追試の回収原本を照合し、Notebookとは別に平均/SE/判定を再計算する。"""
import ast
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import statistics
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT/'experiments/2026-09-18_cpu-checkpoint'))
from check_result import check_result


def read(path):
    return json.loads(path.read_text())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def codes(path):
    return [ast.dump(ast.parse(''.join(c['source']))) for c in read(path)['cells'] if c['cell_type'] == 'code']


def assert_equivalent(actual, expected):
    # Python/数学ライブラリによる最終bitの丸め差のみ許容。戦数・フラグは完全一致。
    if isinstance(actual, dict):
        assert actual.keys() == expected.keys()
        for key in actual:
            assert_equivalent(actual[key], expected[key])
    elif isinstance(actual, float):
        assert math.isclose(actual, expected, rel_tol=1e-12, abs_tol=1e-14), (actual, expected)
    else:
        assert actual == expected, (actual, expected)


def recover(source, listing):
    raw, = (source/'files').glob('cpu_confirmation_*')
    summary, meta, manifest = read(raw/'summary.json'), read(source/'kernel-metadata.json'), read(HERE/'manifest.json')
    assert summary['status'] == 'passed'
    assert len(summary['matches']) == summary['planned_matches'] == manifest['planned_matches'] == 160
    assert summary['error_matches'] == 0 and summary['active_match'] is None
    assert summary['independent_confirmation'] and summary['primary_opponent'] == 'H4'
    assert summary['repeats_per_opponent_color'] == 40
    assert not meta['enableGpu'] and not meta['enableTpu']
    assert summary['source_tree_sha256'] == manifest['source_tree_sha256']
    assert summary['checkpoints'] == manifest['checkpoints']
    assert summary['wheel_sha256'] == manifest['wheel_sha256']
    # API一覧は/tmpから読み、署名URLを回収フォルダへコピーしない。
    listed = {f.get('fileName') or f.get('fileNameNullable') for f in read(listing)['files']}
    expected_files = {name for name in listed if name.startswith(raw.name+'/') and '/__pycache__/' not in name}
    actual_files = {raw.name+'/'+str(p.relative_to(raw)) for p in raw.rglob('*') if p.is_file()}
    assert actual_files == expected_files, (expected_files-actual_files, actual_files-expected_files)
    payload = raw/'payload'
    tree = hashlib.sha256()
    for name, expected in sorted(manifest['source_sha256'].items()):
        data = (payload/name).read_bytes()
        assert hashlib.sha256(data).hexdigest() == expected, name
        tree.update(name.encode()+b'\0'+data+b'\0')
    assert tree.hexdigest() == manifest['source_tree_sha256']
    for model, spec in manifest['checkpoints'].items():
        assert digest(payload/'eval'/model/'model.pth') == spec['sha256']
        assert read(payload/'eval'/model/'checkpoint.json')['sha256'] == spec['sha256']
    assert not (payload/'eval/CpuShort').exists()
    expected_versions = {'torch': '2.7.0+cpu', 'ray': '2.46.0', 'numpy': '1.26.4', 'pandas': '2.1.4',
        'scikit-learn': '1.6.1', 'lightgbm': '4.5.0', 'timeout-decorator': '0.5.0', 'opencv-python-headless': '4.11.0.86'}
    env = read(raw/'environment_CpuCheckpoint.json')
    assert env['status'] == 'passed' and not env['cuda_visible'] and env['versions'] == expected_versions
    freeze = (raw/'installed_packages.txt').read_text()
    assert all(f'{package}=={version}' in freeze.splitlines() for package, version in expected_versions.items())
    assert all(f'#sha256={expected}' in freeze for expected in manifest['wheel_sha256'].values())
    assert (raw/'pip_check.log').read_text().strip() == 'No broken requirements found.'
    notebook, = source.glob('*.ipynb')
    assert codes(notebook) == codes(ROOT/'kaggle_nb/notebooks/cpu_confirmation.ipynb')
    ids = [(r['repeat'], r['opponent'], r['color']) for r in summary['matches']]
    assert len(set(ids)) == 160
    assert set(ids) == {(i, o, c) for i in range(40) for o in ('BenchMark', 'H4') for c in ('Red', 'Blue')}
    for start in range(0, 160, 4):
        assert {(o, c) for _, o, c in ids[start:start+4]} == {(o, c) for o in ('BenchMark', 'H4') for c in ('Red', 'Blue')}
    rows, first, later = [], [], []
    score_sums = []
    for row in summary['matches']:
        assert row['model'] == 'CpuCheckpoint'
        assert row['directory'] == f"matches/{row['repeat']}_CpuCheckpoint_{row['opponent']}_{row['color']}"
        dest = raw/row['directory']
        checked = check_result(dest, row['color'])
        assert all(row[k] == v for k, v in checked.items())
        detail, = read(dest/'0/validation_results.json')['details'].values()
        total_score = sum(detail['scores'][c] for c in ('Red', 'Blue'))
        assert math.isclose(total_score, 1.0, abs_tol=1e-12)
        score_sums.append(total_score)
        log = (dest/'match.log').read_text()
        assert 'random test: 0' in log and 'CpuCheckpoint.CpuPolicy' in log
        assert ('H4.H4Policy' in log) == (row['opponent'] == 'H4')
        assert ('BenchMark' in log) == (row['opponent'] == 'BenchMark')
        metrics = read(dest/'metrics.json')
        assert 0 < len(metrics['cpu_affinity']) <= 4 and metrics['includes_first_model_load']
        times = metrics['team_action_seconds'][row['color']]
        first.append(times[0])
        later.extend(times[1:])
        rows.append(dict(checked, opponent=row['opponent'], repeat=row['repeat']))
    groups = {}
    for opponent in ('BenchMark', 'H4'):
        for color in ('all', 'Red', 'Blue'):
            subset = [r for r in rows if r['opponent'] == opponent and (color == 'all' or r['color'] == color)]
            scores = [r['score'] for r in subset]
            groups[f'{opponent}/{color}'] = dict(n=len(scores), mean=statistics.mean(scores),
                se=statistics.stdev(scores)/math.sqrt(len(scores)),
                **{k: sum(r['outcome'] == k for r in subset) for k in ('win', 'loss', 'draw')})
    aggregate = read(raw/'aggregate.json')
    assert_equivalent(groups, aggregate['groups'])
    sides = {}
    for opponent in ('BenchMark', 'H4'):
        red, blue = [groups[f'{opponent}/{color}'] for color in ('Red', 'Blue')]
        delta, se = red['mean']-blue['mean'], math.hypot(red['se'], blue['se'])
        z = delta/se if se else None
        sides[opponent] = dict(red_minus_blue=delta, combined_se=se, delta_in_se=z,
                              diagnostic_flag=abs(z) >= 3 if z is not None else delta != 0)
    assert_equivalent(sides, aggregate['side_diagnostics'])
    h4 = groups['H4/all']
    delta = h4['mean']-0.5
    z = delta/h4['se'] if h4['se'] else None
    if z is None:
        decision = 'pending'
    elif any(s['diagnostic_flag'] for s in sides.values()):
        decision = 'diagnostic_review_required'
    elif z >= 2:
        decision = 'h4_advantage_candidate'
    elif z <= -2:
        decision = 'h4_disadvantage'
    else:
        decision = 'inconclusive'
    primary = dict(opponent='H4', null_mean=0.5, delta=delta, se=h4['se'], delta_in_se=z, decision=decision)
    assert_equivalent(primary, aggregate['primary'])
    assert aggregate['complete'] and aggregate['valid_rows'] and aggregate['error_matches'] == 0
    assert 0 < summary['elapsed_seconds'] < 8*3600
    analysis = dict(run=raw.name, kernel=meta['ref'], kaggle_version=meta['currentVersionNumber'],
        status='passed', matches=len(rows), errors=0, elapsed_seconds=summary['elapsed_seconds'],
        groups=groups, side_diagnostics=sides, primary=primary,
        maximum_team_action_seconds=max(r['max_team_action_seconds'] for r in rows),
        maximum_first_action_seconds=max(first), maximum_after_first_action_seconds=max(later),
        maximum_rss_bytes=max(r['peak_rss_bytes'] for r in rows),
        minimum_score_sum=min(score_sums), maximum_score_sum=max(score_sums),
        note='独立追試単独で事前判定を再計算。H4は保持し、最終採用にはオフライン・提出ZIP検査等が残る。')
    extras = [notebook.name, 'kernel-metadata.json', 'kernel-log.txt', 'kernel-log.json']
    original_files = [p for p in raw.rglob('*') if p.is_file()]+[source/name for name in extras]
    for p in original_files:
        assert not re.search(rb'(?:KGAT_|ghp_|github_pat_)[A-Za-z0-9_]{20,}', p.read_bytes()), p.name
    out = HERE/'recovered'/raw.name
    shutil.copytree(raw, out)  # 既存回収フォルダがあれば停止し、原本を上書きしない。
    for name in extras:
        shutil.copy2(source/name, out/name)
    record = dict(retrieved_on='2026-09-23', verified_at_utc=datetime.now(timezone.utc).isoformat(),
        raw_output_files=len(actual_files), extra_files=len(extras), analysis=analysis,
        checks=['API-listed output files recovered excluding Python bytecode; no signed URLs archived',
                'prepared Notebook AST, 34 payload sources, fixed checkpoint and wheel hashes matched',
                'CPU environment, freeze and pip check matched',
                'all 160 result files, metrics, opponent logs and balanced conditions checked',
                'each Red+Blue score sum equals 1; mean/sample SE/side flags/primary decision independently matched',
                'floating aggregate comparisons use rel_tol=1e-12, abs_tol=1e-14; counts and decisions match exactly'],
        sha256={str(p.relative_to(out)): digest(p) for p in sorted(out.rglob('*')) if p.is_file()})
    for filename, data in [('recovery.json', record), ('analysis.json', analysis)]:
        (out/filename).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n')
    print(json.dumps(analysis, ensure_ascii=False, indent=2))
    print('Recovered original files:', len(original_files), 'to', out)


if __name__ == '__main__':
    recover(Path(sys.argv[1]), Path(sys.argv[2]))
