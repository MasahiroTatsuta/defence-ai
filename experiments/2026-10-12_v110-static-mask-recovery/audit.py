"""239全原本・初回/全試合同等性をstdlibで独立再検査。native/pickleなし。"""
import csv
import hashlib
import json
import os
from pathlib import Path
import statistics
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT/'experiments/2026-10-12_v110-static-mask'
sys.path.insert(0, str(SOURCE))
import remote
from verify_job import verify_job


def audit():
    job, = remote.plan()['jobs']
    report = verify_job(job)
    assert report == remote.read(SOURCE/'job01/recovery_report.json')
    run, = (SOURCE/'job01/recovered/files').glob(job['run_prefix']+'*')
    campaign = remote.plan()
    rows = []
    total_nn = total_team_actions = 0
    for group in ('actions', 'matches'):
        profiles = [remote.read(p/'profile.json') for p in sorted((run/group).iterdir())]
        assert len(profiles) == 8
        for index in range(0, 8, 2):
            a, b = profiles[index:index+2]
            assert a['hashes'] == b['hashes']
            assert set(a['hashes']) == {'input','nn','hidden','model','action','rng_before','rng_after'}
            assert a['trajectory'] == b['trajectory']
            assert a['card'] | {'variant': 'static_mask'} == b['card']
            assert not b['sympy_loaded'] and not b['symbolic_shapes_loaded']
            for row in b['trajectory']:
                assert set(row) == {'input','nn','hidden','action','rng_before','rng_after','forward_calls'}
                assert all(len(row[k]) == 64 for k in row if k != 'forward_calls')
            scope, = b['mask_scope']
            assert scope['entries'] == scope['exits'] and scope['restored'] and scope['fallback_calls'] == 0
            assert scope['static_calls'] == 2*b['forward_calls']
            assert b['card']['seed'] == 26101242
            own = a['card']['color']
            original, candidate = a['team_action_seconds'][own][0], b['team_action_seconds'][own][0]
            assert 0 < candidate < original < 3.0
            total_nn += a['forward_calls']+b['forward_calls']
            total_team_actions += len(a['trajectory'])+len(b['trajectory'])
            rows.append(dict(group=group,condition=a['card']['condition'],color=own,
                original_seconds=original,candidate_seconds=candidate,saved_seconds=original-candidate,
                reduction_fraction=1-candidate/original,paired_team_actions=len(a['trajectory']),
                paired_nn_calls=a['forward_calls'],candidate_rss_bytes=b['peak_rss_bytes']))
        if group == 'matches':
            for path in sorted((run/group).iterdir()):
                raw = remote.read(path/'0/validation_results.json')
                detail, = raw['details'].values()
                assert detail['config']['seed'] == 26101242
                assert not detail['error']
    with (HERE/'timings.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0]),lineterminator='\n');writer.writeheader();writer.writerows(rows)
    cold=rows[:4]
    cold_orig=[r['original_seconds'] for r in cold]
    cold_fast=[r['candidate_seconds'] for r in cold]
    verification=dict(status='all_static_mask_diagnostics_independently_verified',kernel='defence-ai239',version=1,
        archived_files=report['archived_files'],archived_bytes=report['archived_bytes'],
        inventory_sha256=report['inventory_sha256'],
        actual_code_sha256=remote.code_hashes(remote.read(SOURCE/'job01/recovered/notebook.ipynb')),
        original_first_seconds=dict(min=min(cold_orig),max=max(cold_orig),mean=statistics.mean(cold_orig)),
        candidate_first_seconds=dict(min=min(cold_fast),max=max(cold_fast),mean=statistics.mean(cold_fast)),
        cold_mean_reduction_fraction=1-statistics.mean(cold_fast)/statistics.mean(cold_orig),
        completed_cold_actions=8,completed_matches=8,match_errors=0,
        identical_cold_pairs=4,identical_whole_pairs=4,checked_team_actions=total_team_actions,
        checked_nn_calls=total_nn,first_action_includes_model_construct_and_load=True,
        model_warmup=False,performance_samples_added=0,candidate_selected=False,auto_adopt=False,
        local_native_execution=False,local_pickle_loading=False,
        run_directory=str(run.relative_to(ROOT)),verification_code_sha256=remote.sha(Path(__file__)))
    remote.save(HERE/'verification.json',verification)
    print(json.dumps(verification,indent=2))


if __name__=='__main__':
    audit()
