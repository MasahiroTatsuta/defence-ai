"""自動回収後の保存原票を再照合する。native/torch/Rayや外部APIを実行しない。"""
import csv
from datetime import datetime, timezone
from decimal import Decimal, localcontext
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SOURCE = HERE.parent / '2026-10-12_simulator-v110-cpu-smoke'
MIGRATION = HERE.parent / '2026-10-12_simulator-v1.1.0-migration'


def read(path):
    return json.loads(path.read_text())


def sha(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def main():
    assert sys.version_info[:2] == (3, 10)
    archive = SOURCE / 'recovered'
    inventory = read(archive / 'inventory.json')
    automatic = read(SOURCE / 'recovery_report.json')
    assert sha(archive / 'inventory.json') == automatic['inventory_sha256']
    for name, record in inventory.items():
        path = archive / (name[4:] if name.startswith('api/') else name)
        assert path.stat().st_size == record['bytes'] and sha(path) == record['sha256'], name
    assert read(HERE / 'live-status.json')['status'] == 'complete'
    metadata = read(HERE / 'live-metadata.json')
    archived_metadata = read(archive / 'metadata.json')
    # KaggleのlastRunTimeはGET間でも変わる。版・設定・Input全項目は厳密照合。
    assert {k: v for k, v in metadata.items() if k != 'lastRunTime'} == {
        k: v for k, v in archived_metadata.items() if k != 'lastRunTime'}
    assert metadata['id'] == 138205902 and metadata['currentVersionNumber'] == 1
    assert metadata['isPrivate'] and not any(metadata[k] for k in ('enableGpu', 'enableTpu', 'enableInternet'))
    assert read(HERE / 'live-output-index.json') == read(archive / 'output-index.json')
    assert {'files/' + item['fileName'] for item in read(HERE / 'live-output-index.json')} == {
        name for name in inventory if name.startswith('files/')}
    run, = (archive / 'files').glob('v110_cpu_smoke_*')
    plan = read(MIGRATION / 'plan.json')
    assert read(run / 'plan.json') == plan and metadata['dockerImage'] == plan['docker_image']
    summary = read(run / 'summary.json')
    assert summary['error_matches'] == summary['performance_samples_added'] == 0
    assert not summary['candidate_selected'] and not summary['auto_adopt'] and not summary['active_match']
    assert automatic['native_and_python_files_rechecked'] == 17019
    assert sha(run / 'v110_runtime_bundle/runtime.tar.gz') == automatic['runtime_sha256'] == summary['runtime_sha256']
    # 実際に展開して使った提出Agentも、固定ZIPの全12ファイルと一致させる。
    for name, digest in plan['agent_files'].items():
        assert sha(run / 'payload/eval/SubmissionAgent' / name) == digest, name
    module_spec = importlib.util.spec_from_file_location('v110_raw_checker', MIGRATION / 'check_result.py')
    checker = importlib.util.module_from_spec(module_spec)
    module_spec.loader.exec_module(checker)
    rows = []
    assert len(summary['diagnostic_matches']) == len(plan['schedule']) == 7
    for card, saved, original in zip(plan['schedule'], summary['diagnostic_matches'], automatic['matches']):
        path = run / saved['directory']
        assert saved['card'] == card == read(path / 'card.json')
        checked = checker.check_result(path, card)
        for key, value in checked.items():
            if key not in ('verification_python', 'verification_executable'):
                assert value == saved[key] == original[key] == read(path / 'check.json')[key], key
        result = read(path / '0/validation_results.json')
        detail, = result['details'].values()
        metrics = read(path / 'metrics.json')
        assert metrics['python_version'] == [3, 10, 12]
        assert metrics['python_executable'] == '/tmp/defence_submission_venv310/bin/python'
        assert detail['config']['seed'] == card['seed']
        # 原票の整数イベント数からDecimal50桁で公式得点を別途再計算。
        with localcontext() as context:
            context.prec = 50
            if not result['draw']:
                winner = card['color'] if result['win'] else ('Blue' if card['color'] == 'Red' else 'Red')
                d = detail['diagnostics']
                rate = Decimal(d['hit_counts'][winner]) / Decimal(d['launched_missiles'][winner]) if d['launched_missiles'][winner] else Decimal(0)
                bonus = Decimal('.1') * min(Decimal(1), max(Decimal(0), Decimal(2) - Decimal(str(d['spent_time'])) / Decimal(900)))
                assert abs(Decimal(str(detail['scores'][winner])) - (Decimal('.6') + Decimal('.3') * rate + bonus)) <= Decimal('1e-15')
        own_times = metrics['team_action_seconds'][card['color']]
        if card['agent'] == 'SubmissionAgent':
            assert own_times[0] == max(own_times)
        rows.append(dict(agent=card['agent'], opponent=card['opponent'], color=card['color'], seed=card['seed'],
            score=detail['scores'][card['color']], win=result['win'], loss=result['loss'], draw=result['draw'],
            end_reason=detail['endReason'], first_action_seconds=own_times[0],
            max_action_seconds=max(own_times), peak_rss_gib=metrics['peak_rss_bytes'] / 1024**3))
    with (HERE / 'matches.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    report = dict(status='recovery_confirmed', observed_at=datetime.now(timezone.utc).isoformat(),
        kernel='masahirotatsuta/defence-ai226', version=1, distribution_version='1.1.0',
        archived_files_verified=len(inventory), project_outputs_verified=len(read(HERE / 'live-output-index.json')),
        archived_bytes_verified=sum(value['bytes'] for value in inventory.values()),
        automatic_report_sha256=sha(SOURCE / 'recovery_report.json'), inventory_sha256=sha(archive / 'inventory.json'),
        runtime_sha256=automatic['runtime_sha256'], native_files_verified_by_automatic_recovery=17019,
        actual_agent_files_sha_verified=len(plan['agent_files']), diagnostic_matches_verified=7, error_matches=0,
        performance_samples_added=0, candidate_selected=False, auto_adopt=False,
        max_action_seconds=automatic['max_action_seconds'], peak_rss_gib=automatic['peak_rss_bytes'] / 1024**3,
        notebook_elapsed_seconds=summary['elapsed_seconds'], environment=summary['environment'],
        api_last_run_time=dict(archived=archived_metadata['lastRunTime'], current=metadata['lastRunTime'],
            used_for_execution_date=False),
        local_native_torch_ray_imports=0, new_matches_started=0, external_post_requests=0,
        source_files={name: sha(HERE / name) for name in ('audit.py', 'matches.csv', 'live-status.json', 'live-metadata.json', 'live-output-index.json')},
        note='7戦の動作・制限確認。強さの統計評価と最終提出環境の全確認は残る。')
    (HERE / 'verification.json').write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
    print(json.dumps({k: v for k, v in report.items() if k not in ('environment', 'source_files')}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
