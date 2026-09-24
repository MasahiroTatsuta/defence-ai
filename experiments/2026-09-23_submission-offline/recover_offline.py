"""Internet Offの保存版metadataと実ZIPの8戦原本を照合して保存する。"""
import ast
import json
import math
from pathlib import Path
import re
import shutil
import statistics
import sys

from artifacts import check_zip, read, sha

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT/'experiments/2026-09-18_cpu-checkpoint'))
from check_result import check_result


def codes(path):
    return [ast.dump(ast.parse(''.join(c['source']))) for c in read(path)['cells'] if c['cell_type'] == 'code']


def main(source, listing):
    raw, = (source/'files').glob('submission_offline_*')
    meta, summary, spec = read(source/'kernel-metadata.json'), read(raw/'summary.json'), read(HERE/'manifest.json')
    assert meta['ref'] == 'masahirotatsuta/defence-ai5' and meta['currentVersionNumber'] == 2
    assert meta['enableGpu'] is False and meta['enableInternet'] is False and not meta.get('enableTpu')
    assert meta['kernelDataSources'] == ['masahirotatsuta/defence-ai4'] and not meta['datasetDataSources']
    assert summary['status'] == 'passed_pending_metadata_verification'
    assert summary['planned_matches'] == len(summary['matches']) == 8
    assert summary['error_matches'] == 0 and summary['active_match'] is None
    assert 0 < summary['elapsed_seconds'] < 3*3600
    assert summary['source_run'] == spec['source_run']
    probes = summary['network_check']['probes']
    assert len(probes) == 2 and {p['address'] for p in probes} == {'1.1.1.1', '8.8.8.8'}
    assert all(p['reachable'] is False for p in probes)
    assert codes(source/'defence-ai5.ipynb') == codes(ROOT/'kaggle_nb/notebooks/submission_offline_check.ipynb')
    preparation = HERE/'recovered/submission_bundle_20260923T083421Z_d67ac3'
    bundle = read(raw/'bundle_manifest.json')
    assert bundle == read(preparation/'submission_runtime_bundle/bundle_manifest.json')
    assert summary['input_bundle'].endswith(preparation.name+'/submission_runtime_bundle')
    environment = read(raw/'environment.json')
    assert environment == summary['environment'] == bundle['environment'] == read(preparation/'environment.json')
    freeze = (raw/'installed_packages.txt').read_text()
    assert freeze == (preparation/'installed_packages.txt').read_text()
    assert all(f'#sha256={h}' in freeze for h in spec['wheel_sha256'].values())
    for name, expected in spec['base_files'].items():
        assert sha(raw/'payload'/name) == expected, name
    for name, expected in spec['agent_files'].items():
        assert sha(raw/'payload/eval/SubmissionAgent'/name) == expected, name
    for name, expected in spec['bundle_files'].items():
        if name.startswith('helpers/'):
            assert sha(raw/name) == expected, name
    assert not (raw/'payload/eval/CpuCheckpoint').exists()
    zip_path = raw/spec['zip_name']
    for path in (zip_path, ROOT/'submissions'/spec['zip_name'], Path.home()/'Desktop'/spec['zip_name']):
        check_zip(path, spec['agent_files'], spec['zip_sha256'])
    assert summary['zip_sha256'] == spec['zip_sha256']
    ids = [(r['repeat'], r['opponent'], r['color']) for r in summary['matches']]
    assert len(set(ids)) == 8 and set(ids) == {(i,o,c) for i in range(2) for o in ('BenchMark','H4') for c in ('Red','Blue')}
    rows, first, later = [], [], []
    for row in summary['matches']:
        assert row['directory'] == f"matches/{row['repeat']}_{row['opponent']}_{row['color']}"
        dest = raw/row['directory']
        checked = check_result(dest, row['color'])
        assert all(row[k] == v for k,v in checked.items())
        assert 0 < row['elapsed_seconds'] < 600
        detail, = read(dest/'0/validation_results.json')['details'].values()
        assert math.isclose(sum(detail['scores'].values()), 1.0, abs_tol=1e-12)
        log = (dest/'match.log').read_text()
        assert 'random test: 0' in log and 'SubmissionAgent.CpuPolicy' in log
        assert ('H4.H4Policy' in log) == (row['opponent'] == 'H4')
        assert ('Agents.BenchMark.DummyPolicy' in log) == (row['opponent'] == 'BenchMark')
        metrics = read(dest/'metrics.json')
        assert 0 < len(metrics['cpu_affinity']) <= 4 and metrics['includes_first_model_load']
        times = metrics['team_action_seconds'][row['color']]
        first.append(times[0]); later.extend(times[1:])
        rows.append(dict(checked, opponent=row['opponent'], repeat=row['repeat']))
    groups = {}
    for opponent in ('BenchMark','H4'):
        subset = [r for r in rows if r['opponent'] == opponent]
        scores = [r['score'] for r in subset]
        groups[opponent] = dict(matches=len(scores), mean=statistics.mean(scores),
            se=statistics.stdev(scores)/math.sqrt(len(scores)),
            **{k:sum(r['outcome'] == k for r in subset) for k in ('win','loss','draw')})
    originals = [p for p in raw.rglob('*') if p.is_file()]
    expected = {f['fileName'] for f in read(listing)['files'] if '/__pycache__/' not in f['fileName']}
    assert {raw.name+'/'+str(p.relative_to(raw)) for p in originals} == expected
    extras = ['defence-ai5.ipynb','kernel-metadata.json','kernel-log.json','kernel-log.txt']
    for p in originals+[source/n for n in extras]:
        assert not re.search(rb'(?:KGAT_|ghp_|github_pat_)[A-Za-z0-9_]{20,}',p.read_bytes()), p.name
    out = HERE/'recovered'/raw.name
    out.mkdir(parents=True)
    for p in originals:
        if p == zip_path:
            continue
        dest = out/p.relative_to(raw)
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(p,dest)
    for n in extras:
        shutil.copy2(source/n,out/n)
    analysis = dict(status='offline_validation_passed_with_known_dependency_conflicts',
        run=raw.name, kernel=meta['ref'], kaggle_version=2, matches=8, errors=0,
        elapsed_seconds=summary['elapsed_seconds'], metadata_internet_off=True,
        groups=groups, maximum_team_action_seconds=max(r['max_team_action_seconds'] for r in rows),
        maximum_first_action_seconds=max(first), maximum_after_first_action_seconds=max(later),
        maximum_rss_bytes=max(r['peak_rss_bytes'] for r in rows), zip_bytes=zip_path.stat().st_size,
        zip_sha256=spec['zip_sha256'], known_dependency_conflicts=environment['known_dependency_conflicts'],
        note='実ZIPからのKaggle CPU/Internet Off 8戦を照合。強さの再判定や公式評価環境での完走保証ではない。未提出。')
    record = dict(retrieved_on='2026-09-24', original_output_files=len(originals),
        archived_output_files=len(originals)-1, extra_files=len(extras), analysis=analysis,
        zip_reference='submissions/'+spec['zip_name'],
        checks=['CPU/Internet Off saved metadata and both network probes verified',
                'executed four-cell Notebook AST matched; all API-listed non-bytecode outputs recovered',
                'preparation bundle manifest/environment/freeze/wheels matched; two known metadata conflicts remain',
                'all helpers/evaluation/agent/checkpoint hashes matched; no CpuCheckpoint fallback directory',
                'actual ZIP and local/Desktop copies matched all 12 files and SHA256',
                'all eight result/metrics/log originals checked; opponents/sides/repeats balanced',
                'action times under 3 seconds, RSS under 7.5 GiB and affinity at most four CPUs',
                'means/sample SE independently calculated for diagnostic use only'],
        sha256={str(p.relative_to(out)):sha(p) for p in sorted(out.rglob('*')) if p.is_file()})
    for name,data in [('analysis.json',analysis),('recovery.json',record)]:
        (out/name).write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print(json.dumps(analysis,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main(Path(sys.argv[1]),Path(sys.argv[2]))
