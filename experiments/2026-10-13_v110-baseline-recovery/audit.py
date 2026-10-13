"""新版300戦を原票・保存版・独立Decimal統計で再検査。stdlib/GETのみ。"""
from concurrent.futures import ThreadPoolExecutor
import csv
from decimal import Decimal, localcontext
import json
import os
from pathlib import Path
import socket
import sys
import urllib.parse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BASE = ROOT / 'experiments/2026-10-12_v110-baseline-resume'
OLD = ROOT / 'experiments/2026-10-12_v110-baseline'
sys.path.insert(0, str(BASE))
from common import code_hashes, plan, read, save, sha, stamp
from verify_job import verify_inventory, verify_job
from remote import require_saved
sys.path.insert(0, str(ROOT / 'kaggle_nb'))
from fetch_kernel import API, fetch_files, get, token


def stats(values):
    """60桁の独立な二次モーメント式。SEはseedの赤青平均を単位にする。"""
    with localcontext() as context:
        context.prec = 60
        values = list(values)
        count = Decimal(len(values))
        total = sum(values, Decimal(0))
        mean = total / count
        variance = (sum((v*v for v in values), Decimal(0)) - total*total/count) / (count-1)
        se = (variance/count).sqrt()
        return dict(n_seeds=len(values), mean=str(mean), se=str(se))


def compare_stat(actual, saved):
    assert actual['n_seeds'] == saved['n_seeds'] == 50
    assert Decimal(actual['mean']) == Decimal(saved['mean'])
    # 二次モーメント60桁と中心化50桁の丸め差だけ。原得点・行動・SHAの許容差ではない。
    assert abs(Decimal(actual['se']) - Decimal(saved['se'])) < Decimal('1e-46')


def live_job(job, tok):
    query = urllib.parse.urlencode(dict(user_name='masahirotatsuta', kernel_slug=job['slug']))
    pulled = get(API + '/kernels/pull?' + query, tok)
    status = get(API + '/kernels/status?' + query, tok)
    metadata = pulled['metadata']
    original = OLD / job['name'] if job.get('reused_from') else BASE / job['name']
    archived = original / 'recovered'
    saved = read(archived / 'metadata.json')
    assert metadata['id'] == saved['id'] == read(original/'launch/accepted.json')['kernel_id']
    assert metadata['currentVersionNumber'] == saved['currentVersionNumber'] == job['version'] == 1
    assert status['status'] == read(archived/'status.json')['status'] == 'complete'
    assert metadata['language'] == 'python' and metadata['kernelType'] == 'notebook'
    assert metadata['isPrivate'] and not any(metadata[k] for k in ('enableGpu','enableTpu','enableInternet'))
    campaign = plan()
    assert metadata['dockerImage'] == campaign['docker_image']
    assert metadata['kernelDataSources'] == [campaign['kernel_input']]
    assert metadata['datasetDataSources'] == [campaign['dataset_input']]
    assert not metadata['competitionDataSources'] and not metadata['modelDataSources']
    cells = code_hashes(json.loads(pulled['blob']['source']))
    assert len(cells) == 4 and cells == code_hashes(read(archived/'notebook.ipynb')) == code_hashes(read(ROOT/job['notebook']))
    files, log = fetch_files('masahirotatsuta', job['slug'], tok)
    selected = [item for item in files if (item.get('fileName') or item.get('fileNameNullable') or '').startswith(job['run_prefix'])
                and '/__pycache__/' not in (item.get('fileName') or item.get('fileNameNullable') or '')]
    clean = [{k:v for k,v in item.items() if 'url' not in k.lower()} for item in selected]
    assert clean == read(archived/'output-index.json')
    assert (log or '[]') == (archived/'kernel-log.json').read_text()
    proof = dict(observed_at=stamp(), job=job['job'], slug=job['slug'], metadata=metadata,
        status=status, actual_code_sha256=cells, output_index=clean, output_count=len(clean),
        archived_inventory_sha256=sha(archived/'inventory.json'), kernel_log_matches_archive=True)
    save(HERE/'live'/job['name']/'latest-api.json', proof)
    print('live保存版・実4セル・全出力一覧一致:', job['slug'], flush=True)
    return proof


def audit():
    assert sys.version_info[:2] == (3,10)
    socket.setdefaulttimeout(40)
    require_saved()
    campaign = plan()
    state = read(BASE/'controller_state.json')
    saved_aggregate = read(BASE/'aggregate.json')
    assert state['status'] == 'complete' and state['completed_jobs'] == list(range(1,11))
    assert not any(state[k] for k in ('active_jobs','failed_jobs','pending_jobs','recovery_pending_jobs'))
    assert state['verified_matches'] == 300 and state['new_verified_matches'] == 120 and state['reused_verified_matches'] == 180
    assert state['all_match_errors_known'] and state['confirmed_match_errors'] == 0
    reports = []
    for job in campaign['jobs']:
        checked = verify_job(job)
        assert checked == read(BASE/job['name']/'recovery_report.json')
        reports.append(checked)
        print('全原本SHA・環境・原票再検査:', job['name'], '30戦', flush=True)

    old_campaign = read(OLD/'campaign.json')
    failed = OLD/old_campaign['jobs'][6]['name']
    excluded_inventory = verify_inventory(failed/'recovered')
    old_verification = read(ROOT/'experiments/2026-10-12_v110-baseline-failure/verification.json')
    for name, digest in old_verification['evidence'].items():
        assert sha(ROOT/name) == digest
    assert old_verification['confirmed_failed_matches'] == 1
    assert old_verification['failed_job_successful_matches_verified'] == 15
    assert read(OLD/'aggregate.json')['status'] == 'failed_not_evaluable'
    assert (failed/'launch/post_once.lock').exists()

    scores = {}; rows = []; scenarios = {}; first_actions = []; new_actions = []; new_rss = []
    scope_entries = scope_calls = 0
    for job, report in zip(campaign['jobs'], reports):
        original = OLD/job['name'] if job.get('reused_from') else BASE/job['name']
        run, = (original/'recovered/files').glob(job['run_prefix']+'*')
        summary = read(run/'summary.json')
        for saved, checked in zip(summary['completed_matches'], report['matches']):
            card = checked['card']; dest = run/saved['directory']
            raw = read(dest/'0/validation_results.json'); detail, = raw['details'].values()
            key = (card['condition'],card['seed'],card['color'])
            assert key not in scores and not detail['error']
            value = Decimal(str(detail['scores'][card['color']]))
            assert value == Decimal(str(checked['own_score']))
            scores[key] = value
            scenario = (card['seed'],card['color'])
            if scenario in scenarios: assert scenarios[scenario] == checked['initial_conditions_sha256']
            scenarios[scenario] = checked['initial_conditions_sha256']
            metrics = read(dest/'metrics.json')
            if not job.get('reused_from'):
                new_actions.extend(max(t) for t in metrics['team_action_seconds'].values())
                new_rss.append(metrics['peak_rss_bytes'])
                if card['agent'] == 'SubmissionAgent':
                    first_actions.append(metrics['team_action_seconds'][card['color']][0])
                    scope, = metrics['static_mask_scope'].values()
                    scope_entries += scope['entries']; scope_calls += scope['static_calls']
            rows.append(dict(job=job['job'],kernel=job['slug'],reused=bool(job.get('reused_from')),
                condition=card['condition'],seed=card['seed'],color=card['color'],score=str(value),
                **{k:raw[k] for k in ('win','loss','draw')},first_action_seconds=checked['first_action_seconds'],
                max_action_seconds=max(checked['max_action_seconds'].values()),rss_bytes=checked['peak_rss_bytes']))
    assert len(scores) == 300 and len(scenarios) == 100 and len(first_actions) == 80
    paired = {}; statistics = {}; seed_rows = []
    for condition in ('H4_BenchMark','L50_BenchMark','L50_H4'):
        paired[condition] = {}
        for seed in campaign['seeds']:
            red, blue = [scores[(condition,seed,color)] for color in ('Red','Blue')]
            paired[condition][seed] = (red+blue)/2
            seed_rows.append(dict(condition=condition,seed=seed,red=str(red),blue=str(blue),paired_mean=str((red+blue)/2)))
        statistics[condition] = stats(paired[condition].values())
        compare_stat(statistics[condition], saved_aggregate['conditions'][condition])
        for color in ('Red','Blue'):
            compare_stat(stats(scores[(condition,seed,color)] for seed in campaign['seeds']),saved_aggregate['conditions'][condition]['color_statistics'][color])
        assert {k:sum(row[k] for row in rows if row['condition']==condition) for k in ('win','loss','draw')} == saved_aggregate['conditions'][condition]['outcomes']
    secondary = stats(paired['L50_BenchMark'][s]-paired['H4_BenchMark'][s] for s in campaign['seeds'])
    compare_stat(secondary,saved_aggregate['secondary_paired_benchmark_difference'])
    with localcontext() as context:
        context.prec = 60
        primary_delta = Decimal(statistics['L50_H4']['mean'])-Decimal('.5')
        primary_se = Decimal(statistics['L50_H4']['se'])
        secondary_delta = Decimal(secondary['mean']); secondary_se = Decimal(secondary['se'])
        primary_pass = primary_delta >= 2*primary_se and primary_delta > 0
        secondary_fail = secondary_delta <= -2*secondary_se and secondary_delta < 0
        decision = 'independent_confirmation_candidate' if primary_pass and not secondary_fail else 'no_confirmed_superiority'
        independent = dict(conditions=statistics, primary_delta=str(primary_delta),primary_signed_se=str(primary_delta/primary_se),
            secondary=secondary,secondary_signed_se=str(secondary_delta/secondary_se),
            primary_positive_2se=primary_pass,secondary_negative_2se=secondary_fail,decision=decision)
    assert decision == saved_aggregate['decision']
    assert not saved_aggregate['auto_adopt'] and not saved_aggregate['candidate_selected']
    for name, data in [('matches.csv',rows),('seed_pairs.csv',seed_rows)]:
        with (HERE/name).open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=list(data[0]),lineterminator='\n');writer.writeheader();writer.writerows(data)

    tok = token()
    with ThreadPoolExecutor(max_workers=3) as pool:
        live = list(pool.map(lambda job:live_job(job,tok),campaign['jobs']))
    input_query = urllib.parse.urlencode(dict(user_name='masahirotatsuta',kernel_slug='defence-ai226'))
    input_meta=get(API+'/kernels/pull?'+input_query,tok)['metadata']
    input_status=get(API+'/kernels/status?'+input_query,tok)
    assert input_meta['id']==138205902 and input_meta['currentVersionNumber']==1 and input_status['status']=='complete'
    assert input_meta['isPrivate'] and input_meta['dockerImage']==campaign['docker_image']
    dataset=get(API+'/datasets/view/'+campaign['dataset_input'],tok)
    assert dataset['currentVersionNumber']==1 and dataset['isPrivate']
    save(HERE/'live/inputs.json',dict(observed_at=stamp(),kernel_metadata=input_meta,kernel_status=input_status,
        dataset_version=dataset['currentVersionNumber'],dataset_private=dataset['isPrivate'],dataset_ref=campaign['dataset_input']))
    inventory_counts=sum(r['archived_files'] for r in reports)
    inventory_bytes=sum(r['archived_bytes'] for r in reports)
    for pid in (71911,71912):
        try:os.kill(pid,0)
        except ProcessLookupError:pass
        else:raise AssertionError('監視processがまだ生存しています')
    verification=dict(status='all_300_baseline_matches_independently_verified',campaign_id=campaign['campaign_id'],
        checked_at=stamp(),verified_matches=300,reused_matches=180,new_matches=120,new_match_errors=0,
        historical_known_failed_matches=1,excluded_partial_completed_matches=15,
        archived_files=inventory_counts,archived_bytes=inventory_bytes,
        excluded_failed_job_archived_files=len(excluded_inventory),excluded_failed_job_archived_bytes=sum(r['bytes'] for r in excluded_inventory.values()),
        live_saved_versions_verified=10,live_output_indexes_verified=10,initial_condition_groups=100,
        independent_statistics=independent,decimal_statistics_check='mean exact; 60-digit moment SE vs 50-digit centered SE within 1e-46',
        max_action_seconds=saved_aggregate['max_action_seconds'],peak_rss_bytes=saved_aggregate['peak_rss_bytes'],
        new_max_action_seconds=max(new_actions),new_peak_rss_bytes=max(new_rss),
        candidate_first_actions=80,candidate_first_action_min=min(first_actions),candidate_first_action_max=max(first_actions),
        static_mask_entries=scope_entries,static_mask_calls=scope_calls,scope_restoration_verified_for_all_new_L50_matches=True,
        candidate_selected=False,auto_adopt=False,decision=decision,active_jobs=0,recovery_pending_jobs=0,
        monitor_processes_exited=True,external_posts=0,new_matches_started=0,local_native_execution=False,local_model_loading=False,
        source_sha256={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),BASE/'campaign.json',BASE/'reuse_proof.json',BASE/'aggregate.json',BASE/'controller_state.json',*BASE.glob('*.py')]},
        inventory_sha256={str((OLD if j.get('reused_from') else BASE)/j['name']/'recovered/inventory.json'):r['inventory_sha256'] for j,r in zip(campaign['jobs'],reports)})
    save(HERE/'verification.json',verification)
    print(json.dumps({k:verification[k] for k in ['status','archived_files','archived_bytes','decision','candidate_first_action_max','new_max_action_seconds']},indent=2),flush=True)
    return verification


if __name__=='__main__':
    audit()
