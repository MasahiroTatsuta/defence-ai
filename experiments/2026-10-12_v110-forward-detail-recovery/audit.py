"""238の関数/層別時間を原本JSONから独立集計。モデル/pickle/nativeはロードしない。"""
import csv
import ast
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = HERE.parent / '2026-10-12_v110-forward-detail'
sys.path.insert(0, str(BASE))
from common import directory, plan, read, save, sha, stamp, ROOT
from verify_job import verify_job


def audit():
    job, = plan()['jobs']
    report = verify_job(job)
    assert report == read(directory(job) / 'recovery_report.json')
    state = read(BASE / 'controller_state.json')
    assert state['status'] == 'complete' and state['active_jobs'] == 0
    assert state['checks'] == report['checks']
    archive = directory(job) / 'recovered'
    run, = (archive / 'files').glob(job['run_prefix'] + '*')
    profiles, rows, analyses, controls, comparison = [], [], [], [], []
    previous, = (ROOT / 'experiments/2026-10-12_v110-cold-action/job01/recovered/files').glob('v110_cold_j01_*')
    for saved in read(run / 'summary.json')['completed_matches']:
        path = run / saved['directory'] / 'profile.json'
        profile = read(path)
        profiles.append(profile)
        if profile['mode'] == 'capture_only':
            old_path = previous / saved['directory'] / 'profile.json'
            old = read(old_path)
            assert profile['hashes'] == old['hashes']
            controls.append(dict(card=profile['card'], status=profile['status'],
                team_action_seconds=profile['team_action_seconds'][profile['card']['color']][0],
                peak_rss_bytes=profile['peak_rss_bytes'], previous_237_hashes_identical=True,
                previous_profile_sha256=sha(old_path), current_profile_sha256=sha(path)))
        else:
            control = profiles[-2]
            assert all(profile['hashes'][key] == control['hashes'][key] for key in ('input', 'rng_before'))
            comparison.append(dict(card=profile['card'], same_input_and_rng_before=True,
                status=profile['status'], team_action_seconds=profile['team_action_seconds'][profile['card']['color']][0],
                output_and_rng_after_equivalence_confirmed=False))
        roots = [span for span in profile['spans'] if span['label'] == 'forward' and span['parent'] is None]
        if not roots:
            continue
        root = roots[0]
        descendant_ids = {root['id']}
        descendants = []
        for span in profile['spans'][root['id'] + 1:]:
            if span['parent'] in descendant_ids:
                descendant_ids.add(span['id'])
                descendants.append(span)
        spans = [root, *descendants]
        for span in spans:
            children = [child for child in spans if child['parent'] == span['id']]
            residual = span['seconds'] - sum(child['seconds'] for child in children)
            assert residual >= -1e-8, span['label']
            rows.append(dict(condition=profile['card']['condition'], color=profile['card']['color'],
                label=span['label'], status=span['status'], inclusive_seconds=span['seconds'],
                self_and_uninstrumented_seconds=max(0, residual)))
        stats = profile['cprofile']
        mask, = [row for row in stats if row['function'] == '_check_key_padding_mask']
        check, = [row for row in stats if row['function'] == '_check_with']
        assert any(caller['function'] == 'multi_head_attention_forward' for caller in mask['callers'])
        assert any(caller['function'] == '_check_key_padding_mask' for caller in check['callers'])
        symbolic, = [row for row in stats if row['filename'].endswith('/torch/fx/experimental/symbolic_shapes.py')
                     and row['function'] == '<module>']
        sympy, = [row for row in stats if row['filename'].endswith('/sympy/__init__.py') and row['function'] == '<module>']
        analyses.append(dict(card=profile['card'], status=profile['status'],
            first_forward=root, cprofile_function_count=len(stats),
            mask_check_cumulative_seconds=mask['cumulative_seconds'],
            check_with_cumulative_seconds=check['cumulative_seconds'],
            symbolic_shapes_module_cumulative_seconds=symbolic['cumulative_seconds'],
            sympy_module_cumulative_seconds=sympy['cumulative_seconds'],
            mask_check_fraction_of_first_forward=mask['cumulative_seconds']/root['seconds'],
            top_cumulative=sorted(stats, key=lambda row: row['cumulative_seconds'], reverse=True)[:30],
            top_self=sorted(stats, key=lambda row: row['self_seconds'], reverse=True)[:30],
            top_modules=sorted([span for span in descendants if span['label'].startswith('module:')],
                               key=lambda row: row['seconds'], reverse=True)[:30],
            profile_sha256=sha(path)))
    if rows:
        with (HERE / 'first_forward_modules.csv').open('w', newline='') as stream:
            writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator='\n')
            writer.writeheader(); writer.writerows(rows)
    assert len(controls) == len(comparison) == len(analyses) == 4
    assert report['checks']['completed_actions'] == report['checks']['failed_actions'] == 4
    assert report['checks']['status'] == 'diagnostic_gate_not_passed'
    assert all(row['status'] == 'first_action_timeout' for row in comparison)
    processes = read(BASE / 'monitor-start.json')
    for key in ('pid', 'caffeinate_pid'):
        process = subprocess.run(['ps', '-p', str(processes[key]), '-o', 'pid='], capture_output=True, text=True)
        assert process.returncode == 1 and not process.stdout.strip()
    source = HERE / 'runtime-source'
    source_manifest = read(source / 'manifest.json')
    assert source_manifest['runtime_sha256'] == plan()['runtime_sha256']
    assert source_manifest['runtime_archive_sha256_rechecked']
    snippets = {}
    for name, function in (('functional.py', '_check_key_padding_mask'), ('torch_init.py', '_check_with')):
        path = source / name
        assert sha(path) == source_manifest['files'][name]['sha256']
        text = path.read_text()
        node, = [node for node in ast.parse(text).body if isinstance(node, ast.FunctionDef) and node.name == function]
        snippets[function] = dict(runtime_member=source_manifest['files'][name]['archive_member'],
                                 source_sha256=sha(path), line=node.lineno,
                                 source=ast.get_source_segment(text, node))
    assert 'from torch.fx.experimental.symbolic_shapes import expect_true' in snippets['_check_with']['source']
    assert "key_padding_mask.shape[0] == bsz" in snippets['_check_key_padding_mask']['source']
    assert "key_padding_mask.shape[1] == src_len" in snippets['_check_key_padding_mask']['source']
    save(source / 'checked_functions.json', snippets)
    result = dict(**report, independently_rechecked_at=stamp(),
        analyses=analyses, controls=controls, same_cpu_partial_comparisons=comparison,
        monitor_processes_exited=True, active_jobs=0, recovery_pending_jobs=0,
        source_snippets_sha256=sha(source / 'checked_functions.json'),
        max_successful_action_seconds=max(row['team_action_seconds'] for row in controls),
        max_rss_bytes=max(profile['peak_rss_bytes'] for profile in profiles),
        confirmed_initial_import_path=['multi_head_attention_forward', '_check_key_padding_mask',
                                      '_check_with', 'torch.fx.experimental.symbolic_shapes', 'sympy'],
        first_forward_complete_actions=sum(row['first_forward']['status'] == 'complete' for row in analyses),
        profiling_neutrality_confirmed=False, original_timeout_resolved=False,
        prior_233_failure_preserved=read(ROOT / 'experiments/2026-10-12_v110-baseline-failure/verification.json')['confirmed_failed_matches'] == 1,
        shortening_implemented=False, performance_samples_added_this_audit=0)
    save(HERE / 'verification.json', result)
    for analysis in analyses:
        print(analysis['card']['condition'], analysis['card']['color'], analysis['status'],
              'first forward:', analysis['first_forward']['seconds'])
        for row in analysis['top_self'][:6]:
            print(' self', round(row['self_seconds'], 6), 'cumulative', round(row['cumulative_seconds'], 6),
                  row['filename'], row['line'], row['function'])
    print(report['checks']['status'], '原本', report['archived_files'], '件')


if __name__ == '__main__':
    audit()
