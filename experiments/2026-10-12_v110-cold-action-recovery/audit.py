"""保存版237の原本と初回処理内訳を再検査。stdlibとGETのみ。"""
import csv
import math
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / '2026-10-12_v110-cold-action'
sys.path.insert(0, str(BASE))
from common import code_hashes, directory, plan, read, save, sha, stamp, ROOT
from remote import current, fetch_files, OWNER, token
from verify_job import verify_job


def audit():
    campaign = plan()
    job, = campaign['jobs']
    report = verify_job(job)
    assert report == read(directory(job) / 'recovery_report.json')
    assert report['checks']['status'] == 'all_first_action_pairs_identical'
    assert report['checks']['completed_actions'] == 8 and report['checks']['failed_actions'] == 0
    state = read(BASE / 'controller_state.json')
    assert state['status'] == 'complete' and state['active_jobs'] == 0
    assert state['checks'] == report['checks']

    tok = token()
    status, pulled = current(job, tok)
    assert status['status'] == 'complete'
    archive = directory(job) / 'recovered'
    metadata = pulled['metadata']
    assert metadata['id'] == 138290974 and metadata['currentVersionNumber'] == 1
    assert code_hashes(read(archive / 'notebook.ipynb')) == code_hashes(read(ROOT / job['notebook']))
    files, _ = fetch_files(OWNER, job['slug'], tok)
    selected = [{k: v for k, v in row.items() if 'url' not in k.lower()} for row in files
                if (row.get('fileName') or row.get('fileNameNullable') or '').startswith(job['run_prefix'])
                and '/__pycache__/' not in (row.get('fileName') or row.get('fileNameNullable') or '')]
    assert selected == read(archive / 'output-index.json')
    save(HERE / 'latest-api.json', dict(observed_at=stamp(), status=status, metadata=metadata,
                                      source_sha256=code_hashes(read(ROOT / job['notebook'])),
                                      selected_output_files=len(selected)))

    run, = (archive / 'files').glob(job['run_prefix'] + '*')
    rows, timed = [], []
    components = ('model_construct', 'torch_load', 'load_state_dict', 'forward', 'distribution', 'sample')
    hash_keys = {'input', 'nn', 'hidden', 'model', 'action', 'rng_before', 'rng_after'}
    for saved, card in zip(read(run / 'summary.json')['completed_matches'], job['schedule']):
        path = run / saved['directory'] / 'profile.json'
        profile = read(path)
        assert set(profile['hashes']) == hash_keys
        assert all(len(value) == 64 for value in profile['hashes'].values())
        top = [span for span in profile['spans'] if span['parent'] is None]
        forwards = [span['seconds'] for span in top if span['label'] == 'forward']
        if card['mode'] == 'phase_timing':
            assert set(span['label'] for span in top) == set(components)
            assert all(span['status'] == 'complete' for span in profile['spans'])
            assert sum(span['label'] == 'model_construct' for span in top) == 1
            assert sum(span['label'] == 'torch_load' for span in top) == 1
            assert len(forwards) == profile['forward_calls'] == 4
        seconds = profile['team_action_seconds'][card['color']][0]
        totals = {label: sum(s['seconds'] for s in top if s['label'] == label) for label in components}
        residual = seconds - sum(totals.values())
        assert math.isfinite(residual) and residual >= 0
        row = dict(condition=card['condition'], color=card['color'], mode=card['mode'],
                   team_action_seconds=seconds, peak_rss_bytes=profile['peak_rss_bytes'],
                   forward_calls=profile['forward_calls'], **totals,
                   other_seconds=residual,
                   first_forward_seconds=forwards[0] if forwards else None,
                   remaining_forward_seconds=sum(forwards[1:]) if forwards else None,
                   forward_fraction=totals['forward'] / seconds,
                   profile_sha256=sha(path))
        if not top:
            # capture_onlyの内訳は未計測。0秒と誤読されないよう空欄で保存。
            row.update({label: None for label in components})
            row.update(other_seconds=None, forward_fraction=None)
        rows.append(row)
        if top:
            timed.append(row)
    assert len(timed) == 4
    with (HERE / 'timings.csv').open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)

    processes = read(BASE / 'monitor-start.json')
    for key in ('pid', 'caffeinate_pid'):
        result = subprocess.run(['ps', '-p', str(processes[key]), '-o', 'pid='], capture_output=True, text=True)
        assert result.returncode == 1 and not result.stdout.strip(), key
    previous = ROOT / 'experiments/2026-10-12_v110-baseline-failure/verification.json'
    assert read(previous)['confirmed_failed_matches'] == 1
    assert read(previous)['decision'] == 'not_evaluable'
    result = dict(**report, observed_at=stamp(), latest_saved_version_complete=True,
                  active_jobs=0, recovery_pending_jobs=0, monitor_processes_exited=True,
                  new_matches_started=0, new_actions_started=0, external_posts=0,
                  max_action_seconds=max(row['team_action_seconds'] for row in rows),
                  min_action_seconds=min(row['team_action_seconds'] for row in rows),
                  max_rss_bytes=max(row['peak_rss_bytes'] for row in rows),
                  timed_component_ranges={label: [min(row[label] for row in timed), max(row[label] for row in timed)]
                                          for label in components},
                  forward_fraction_range=[min(row['forward_fraction'] for row in timed),
                                          max(row['forward_fraction'] for row in timed)],
                  dominant_component='first_root_forward', forward_internal_cause_unidentified=True,
                  first_forward_seconds_range=[min(row['first_forward_seconds'] for row in timed),
                                               max(row['first_forward_seconds'] for row in timed)],
                  shortening_implemented=False, old_failed_trial_preserved=True,
                  previous_failure_verification_sha256=sha(previous), timings=rows)
    save(HERE / 'verification.json', result)
    print({key: result[key] for key in ('status', 'archived_files', 'archived_bytes', 'max_action_seconds',
                                      'forward_fraction_range', 'active_jobs')})


if __name__ == '__main__':
    audit()
