"""Verify saved Kaggle version and recovered TF1 diagnostics, no simulator imports."""
import hashlib
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def read(path):
    return json.loads(path.read_text())


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def code_hashes(notebook):
    return [hashlib.sha256((''.join(c['source']) if isinstance(c['source'], list)
        else c['source']).encode()).hexdigest() for c in notebook['cells']
        if c['cell_type'] == 'code']


def main():
    recovered = HERE / 'recovered'
    expected = read(HERE / 'manifest.json')
    meta = read(recovered / 'kernel-metadata.json')
    assert meta['id'] == 136744924 and meta['currentVersionNumber'] == 1
    assert meta['isPrivate'] and not any(meta[k] for k in ('enableGpu', 'enableTpu', 'enableInternet'))
    assert meta['kernelDataSources'] == ['masahirotatsuta/defence-ai4', 'masahirotatsuta/defence-ai11']
    local = read(ROOT / 'kaggle_nb/notebooks/cpu_target_fallback_diagnostic.ipynb')
    saved = read(recovered / 'defence-ai14.ipynb')
    assert code_hashes(local) == code_hashes(saved)
    index = read(HERE / 'recovery_checks/output-index.json')
    names = [e.get('fileName') or e['fileNameNullable'] for e in index]
    selected = [n for n in names if n.startswith('cpu_tf1_diagnostic_') and '/__pycache__/' not in n]
    assert len(selected) == len(set(selected)) == 408
    assert len({n.split('/')[0] for n in selected}) == 1
    files = {n: recovered / 'files' / n for n in selected}
    for n, path in files.items():
        assert path.is_file(), n
    run = recovered / 'files' / selected[0].split('/')[0]
    assert read(run / 'comparison_spec.json') == expected
    # Verify every helper before importing the frozen, recovered analysis modules.
    for n, h in expected['helper_sha256'].items():
        assert sha(run / 'helpers' / n) == h, n
    assert read(run / 'weights_input/cpu_weights_manifest.json') == expected['weight_manifest']
    for item in expected['weight_manifest']['candidates'].values():
        path = run / 'weights_input' / item['file']
        assert sha(path) == item['sha256'] and path.stat().st_size == item['bytes']
    assert sha(run / expected['base_spec']['zip_name']) == expected['base_spec']['zip_sha256']
    sys.path.insert(0, str(run / 'helpers'))
    from fallback_verify import verify_recovered
    from check_result import check_result
    report = verify_recovered(run, expected)
    state = read(run / 'summary.json')
    for row in state['matches']:
        checked = check_result(run / row['directory'], row['color'])
        assert all(row[k] == v for k, v in checked.items())
    assert report['complete'] and len(report['pair_checks']) == 8
    assert report['pair_checks'] == state['pair_checks']
    inventory = {n: dict(bytes=f.stat().st_size, sha256=sha(f)) for n, f in files.items()}
    for n in ('defence-ai14.ipynb', 'kernel-metadata.json', 'kernel-log.json', 'kernel-log.txt'):
        f = recovered / n
        inventory[n] = dict(bytes=f.stat().st_size, sha256=sha(f))
    (HERE / 'recovery_inventory.json').write_text(json.dumps(inventory, indent=2) + '\n')
    report.update(saved_version_verified=1, saved_settings_verified=True,
        saved_code_cells_verified=True, run_id=run.name, plan_id=expected['plan_id'],
        error_matches=state['error_matches'], elapsed_seconds=state['elapsed_seconds'],
        output_files_verified=len(files), api_files_verified=4,
        recovered_bytes=sum(v['bytes'] for v in inventory.values()),
        max_conservative_action_seconds=max(r['fallback']['max_conservative_action_seconds'] for r in state['matches']),
        peak_rss_gib=max(r['peak_rss_bytes'] for r in state['matches']) / 1024**3,
        observed_missile_targets_verified=all(r['fallback']['observed_missile_targets_verified'] for r in state['matches']),
        baseline_selected_opportunities=sum(r['fallback']['opportunities'] for r in state['matches'] if r['variant']=='A' and r.get('case')),
        changed_actions=sum(r['fallback']['changed_actions'] for r in state['matches']),
        changed_tf1_matches=sum(r['fallback']['changed_actions']>0 for r in state['matches'] if r['variant']=='TF1'))
    (HERE / 'recovery_verification.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
