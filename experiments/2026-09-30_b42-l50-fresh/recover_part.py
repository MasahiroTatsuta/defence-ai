"""取得済みの1分割を固定ローカル検査器で再検査し、原本とSHA台帳を保存する。"""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import shutil

from fresh_analysis import analyze
from verify_results import HELPERS, verify_part

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def read(path):
    return json.loads(Path(path).read_text())


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def codes(path):
    return [''.join(c['source']) for c in read(path)['cells'] if c['cell_type'] == 'code']


def recover(source, slug, version, part):
    meta = read(source/'kernel-metadata.json')
    assert meta['ref'] == 'masahirotatsuta/'+slug and meta['currentVersionNumber'] == version
    assert meta['enableGpu'] is False and meta['enableInternet'] is False
    assert set(meta['kernelDataSources']) == {'masahirotatsuta/defence-ai4', 'masahirotatsuta/defence-ai11'}
    assert codes(source/(slug+'.ipynb')) == codes(ROOT/f'kaggle_nb/notebooks/cpu_b42_l50_part{part}.ipynb')
    spec = read(HERE/'manifest.json')
    # 既に回収照合された検査器を再利用。今回OutputのPythonをimportしない。
    for name, digest in spec['helper_sha256'].items():
        if (HELPERS/name).exists():
            assert sha(HELPERS/name) == digest, name
    roots = list((source/'files').iterdir())
    assert len(roots) == 1 and roots[0].is_dir()
    raw = roots[0]
    inventory = read(source/'inventory.json')
    listed = {v.get('fileName') or v.get('fileNameNullable')
              for v in read(source/'files-cache.json')['files']}
    actual = {str(p.relative_to(source/'files')) for p in raw.rglob('*') if p.is_file()}
    assert set(inventory) == listed == actual, 'API一覧/回収目録/実ファイル不一致'
    for name, item in inventory.items():
        path = source/'files'/name
        assert sha(path) == item['sha256'] and path.stat().st_size == item['bytes'], name
    state = verify_part(raw, spec)
    assert state['part'] == part
    rows = state['matches']
    assert {p.name for p in (raw/'matches').iterdir()} == {Path(r['directory']).name for r in rows}
    analysis = analyze([state], spec)
    assert read(raw/'analysis.json') == analysis
    assert analysis['primary'] == 'not_evaluable' and analysis['selection_candidates'] == []
    assert state['weight_input']['manifest'] == spec['weight_manifest']
    assert all(p['reachable'] is False for p in state['network_check']['probes'])
    elapsed = state['elapsed_seconds']
    assert 0 < elapsed < spec['deadline_seconds']
    own_times, all_times, first_times, rss, frames, affinity = [], [], [], [], 0, set()
    for row in rows:
        path = raw/row['directory']
        metrics = read(path/'metrics.json')
        own = metrics['team_action_seconds'][row['color']]
        own_times.extend(own)
        all_times.extend(t for ts in metrics['team_action_seconds'].values() for t in ts)
        first_times.append(own[0])
        rss.append(metrics['peak_rss_bytes'])
        cpus = tuple(metrics['cpu_affinity'])
        assert 0 < len(cpus) <= 4
        affinity.add(cpus)
        frames += read(path/'trace_manifest.json')['frames']
    assert max(all_times) < 3.0
    report = dict(status='part_verified', kernel=meta['ref'], version=version, part=part,
        run_id=raw.name, plan_id=spec['plan_id'], verified_cards=len(rows),
        phase_counts=dict(Counter(r['phase'] for r in rows)), paired_groups=len(state['paired_checks']),
        current_errors=0, elapsed_seconds=elapsed, output_files=len(inventory),
        output_bytes=sum(v['bytes'] for v in inventory.values()), api_artifacts=4,
        action_calls=len(own_times), trace_frames=frames, max_action_seconds=max(own_times),
        max_all_teams_action_seconds=max(all_times), max_first_action_seconds=max(first_times),
        peak_rss_bytes=max(rss), cpu_affinities=sorted(affinity),
        performance='not_evaluable', selection_candidates=[], auto_adopt=False,
        planned_total_cards=168,
        note='今回分割のみの確認。全4回の原本照合後に性能判定。旧132戦と疎通8戦は本評価へ合算しない。',
        api_last_run_time=meta.get('lastRunTime'),
        metadata_time_note='API lastRunTime単独では鮮度判定しない。保存版/実セル/run ID/計画SHA/全原本SHAで照合。')
    destroot = HERE/'recovered'/raw.name
    binary = ROOT/'checkpoints/2026-09-30_b42-l50-fresh'/raw.name
    assert not destroot.exists() and not binary.exists(), '既存原本の上書き禁止'
    assert not (HERE/f'part{part}_recovery_report.json').exists()
    saved = {}
    for name, item in inventory.items():
        path = source/'files'/name
        rel = path.relative_to(raw)
        dest = (binary if path.suffix in ('.zip', '.pth', '.pyc') else destroot)/rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, dest)
        assert sha(dest) == item['sha256']
        saved[str(rel)] = dict(**item, stored=str(dest.relative_to(ROOT)))
    for name in (slug+'.ipynb', 'kernel-metadata.json', 'kernel-log.txt', 'kernel-log.json'):
        dest = destroot/name
        shutil.copyfile(source/name, dest)
        saved['@api/'+name] = dict(bytes=dest.stat().st_size, sha256=sha(dest), stored=str(dest.relative_to(ROOT)))
    for name, data in ((f'part{part}_recovery_report.json', report), (f'part{part}_recovery_inventory.json', saved)):
        with (HERE/name).open('x') as stream:
            stream.write(json.dumps(data, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('--slug', required=True)
    parser.add_argument('--version', type=int, required=True)
    parser.add_argument('--part', type=int, choices=range(1, 5), required=True)
    args = parser.parse_args()
    recover(args.source.resolve(), args.slug, args.version, args.part)
