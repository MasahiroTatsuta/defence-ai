"""Recover/reverify12 diagnostic matches and preserve failed isolated replay."""
import ast
import csv
from datetime import datetime, timezone
import inspect
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT/'experiments/2026-10-04_tf2-feedback-diagnostic'
sys.path.insert(0,str(SOURCE))
from campaign_common import plan,read,sha,save,expected_agent,RESUME,FROZEN
import remote
from verify_campaign import verify_job
from capture_verify import rows


def csv_save(name, data):
    with (HERE/name).open('w',encoding='utf-8-sig',newline='') as output:
        writer=csv.DictWriter(output,fieldnames=list(data[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(data)


def main():
    p=plan()
    api=read(SOURCE/'recovery_api_observation_20261005.json')
    assert [j['status'] for j in api['jobs']]==['complete','complete','complete','error']
    assert not api['post_attempted_this_turn']
    reports,inventory,ledger,snapshots=[],[],[],[]
    for job in p['jobs'][:3]:
        report=verify_job(job)
        assert report==read(remote.directory(job)/'recovery_report.json')
        reports.append(report)
        inv=read(remote.directory(job)/'recovered/inventory.json')
        inventory.append(dict(job=job['job'],artifacts=len(inv),bytes=sum(x['bytes'] for x in inv.values()),
            inventory_sha256=sha(remote.directory(job)/'recovered/inventory.json')))
        run=remote.directory(job)/'recovered/files'/report['run_id']
        for row in report['matches']:
            assert row['variant']=='TF2' and row['weight_sha256']==p['fixed_weight_sha256']
            ledger.append(dict(job=job['job'],case=row['case'],seed=row['seed'],color=row['color'],opponent=row['opponent'],
                capture_enabled=row['capture_enabled'],score=row['score'],outcome=row['outcome'],
                steps=row['trace']['steps'],first_change_s=row['fallback']['first_change_time'],
                changed_actions=row['fallback']['changed_actions'],
                max_conservative_action_seconds=row['shared']['max_conservative_action_seconds'],
                peak_rss_gib=row['peak_rss_bytes']/1024**3,elapsed_seconds=row['elapsed_seconds'],
                fire_commands=row['own_fire_commands'],missiles_fired=row['own_missiles_fired']))
            if row['capture_enabled']:
                dest=run/row['directory']
                manifest=read(dest/'feedback_capture_manifest.json')
                frame=next(x for x in rows(dest/'decisions.jsonl.gz') if x['time']==row['capture_case']['capture_time_s'])
                for entry in manifest['snapshots']:
                    obs=frame['agents'][entry['agent']]['observation']
                    snapshots.append(dict(job=job['job'],case=row['case'],seed=row['seed'],color=row['color'],
                        opponent=row['opponent'],asset=entry['asset'],time_s=entry['time_s'],
                        source_file=str((dest/entry['file']).relative_to(ROOT)),sha256=entry['sha256'],bytes=entry['bytes'],
                        parent_shot_input=obs['parent_features'][0][3:9],
                        enemy_observation_mask=obs['observation_mask']['enemy'],
                        target_action_mask=obs['action_mask'][0]['target'],snapshot_loaded_locally=False))
        print('独立再検査合格:',job['name'],report['completed_matches_verified'],'試合',flush=True)
    assert len(ledger)==12 and len(snapshots)==9
    assert len({(r['case'],r['capture_enabled']) for r in ledger})==12
    for index in range(6):
        a,b=[r for r in ledger if r['case']==index]
        assert not a['capture_enabled'] and b['capture_enabled']
        assert all(a[k]==b[k] for k in ('score','outcome','steps','first_change_s','changed_actions','fire_commands','missiles_fired'))
    # Reuse the full archive verifier with the expected terminal status changed
    # from complete to error. No failed run is promoted to a successful replay.
    source=inspect.getsource(remote.verify_archive)
    old="assert read(dest/'status.json')['status']=='complete','failed outputs are never performance success'"
    assert source.count(old)==1
    source=source.replace(old,"assert read(dest/'status.json')['status']=='error','historical replay error must be preserved'")
    namespace=dict(remote.__dict__)
    exec(compile(ast.parse(source),'verify_archive#expected-historical-error','exec'),namespace)
    failed_job=p['jobs'][3]
    run=namespace['verify_archive'](failed_job)
    state=read(run/'summary.json')
    failure=read(remote.directory(failed_job)/'failure_report.json')
    spec=read(RESUME/'manifest.json')
    assert state['status']=='failed' and state['error_matches']==0 and not state['matches'] and not state['replay_results']
    assert state['execution_id']==p['execution_id'] and state['job']==4 and state['phase']==2
    assert read(run/'feedback_execution.json')==read(SOURCE/'execution.json')
    assert read(run/'comparison_spec.json')==state['comparison']==spec
    assert read(run/'environment.json')==state['environment']==read(FROZEN/'environment.json')
    assert state['zip_sha256']==spec['base_spec']['zip_sha256']
    assert sha(run/spec['base_spec']['zip_name'])==spec['base_spec']['zip_sha256']
    for name,digest in {**p['core_helper_sha256'],**p['extra_helper_sha256']}.items():assert sha(run/'helpers'/name)==digest,name
    for name,digest in spec['base_spec']['base_files'].items():assert sha(run/'payload'/name)==digest,name
    for name,digest in expected_agent(spec).items():assert sha(run/'payload/eval/SubmissionAgent'/name)==digest,name
    assert read(run/'weights_input/cpu_weights_manifest.json')==spec['weight_manifest']
    for weight in spec['weight_manifest']['candidates'].values():
        path=run/'weights_input'/weight['file']
        assert path.stat().st_size==weight['bytes'] and sha(path)==weight['sha256']
    inv=read(remote.directory(failed_job)/'recovered/inventory.json')
    assert sha(remote.directory(failed_job)/'recovered/inventory.json')==failure['inventory_sha256']
    inventory.append(dict(job=4,artifacts=len(inv),bytes=sum(x['bytes'] for x in inv.values()),inventory_sha256=failure['inventory_sha256']))
    first=snapshots[0]
    assert first['case']==0
    copied=run/'replays/case00_00/snapshot.pkl'
    assert sha(copied)==first['sha256'] and copied.read_bytes()==(ROOT/first['source_file']).read_bytes()
    log=run/'replays/case00_00/replay.log'
    assert 'assert finite(logits) and finite(policy.hidden' in log.read_text() and 'AssertionError' in log.read_text()
    model=run/'payload/eval/SubmissionAgent/R8ContestTorchNNSampleForHandyRL.py'
    model_config=read(run/'payload/eval/SubmissionAgent/model_config.json')
    assert model_config['actor']['target']['apply_mask'] is True
    assert 'logits=torch.where(target_mask,-torch.inf,logits)' in model.read_text()
    assert first['enemy_observation_mask']==[0.]*5 and first['target_action_mask']==[1.,0.,0.,0.,0.,0.]
    totals=dict(artifacts=sum(r['artifacts'] for r in inventory),bytes=sum(r['bytes'] for r in inventory),
        max_conservative_action_seconds=max(r['max_conservative_action_seconds'] for r in ledger),
        max_peak_rss_gib=max(r['peak_rss_gib'] for r in ledger),max_match_wall_seconds=max(r['elapsed_seconds'] for r in ledger))
    process=read(SOURCE/'watcher_start.json')
    controller=read(SOURCE/'controller_state.json')
    assert controller['status']=='failed_stopped_new_starts' and controller['completed_jobs']==[1,2,3]
    assert controller['failed_jobs']==[4] and not controller['active_jobs'] and not controller['pending_jobs']
    result=dict(status='all12_diagnostics_and_failed_replay_recovered_independently_raw_verified',
        checked_at=datetime.now(timezone.utc).isoformat(),campaign_id=p['campaign_id'],
        diagnostic_matches_verified=12,diagnostic_pairs_verified=6,diagnostic_error_matches=0,
        snapshots_saved_sha_verified=9,replay_snapshots_verified=0,replay_notebook_errors=1,
        performance_samples_added=0,selection_status='no_candidate_selected',totals=totals,inventories=inventory,
        successful_reports_sha256={str(r['job']):sha(remote.directory(p['jobs'][r['job']-1])/'recovery_report.json') for r in reports},
        historical_failure_report_sha256=sha(remote.directory(failed_job)/'failure_report.json'),
        historical_failure_log_sha256=sha(log),historical_failure_status_preserved=True,
        failure_diagnosis=dict(phase='first_original_snapshot_replay',assertion='finite(logits) and finite(hidden)',
            expected_mask_negative_infinities=5,model_code_sha256=sha(model),
            evidence='target apply_mask=true; all five enemy slots invalid; frozen model inserts -inf; checker rejects every nonfinite value',
            logits_or_hidden_nan_positive_inf_not_separately_recorded=True,
            original_action_hidden_rng_reproduction_not_verified=True,no_intervention_or_strength_result=True),
        watcher=dict(status=controller['status'],ended_at=controller['observed_at'],
            elapsed_seconds=(datetime.fromisoformat(controller['observed_at'])-datetime.fromisoformat(process['started_at'])).total_seconds(),
            active_jobs=[],pending_jobs=[],new_starts=False),
        api_observation_sha256=sha(SOURCE/'recovery_api_observation_20261005.json'),
        local_ray_torch_simulator_started=False,snapshot_loaded_locally=False,post_attempted_this_turn=False,
        implementation_sha256=sha(Path(__file__)),matches=ledger,snapshots=snapshots)
    save(HERE/'verification.json',result)
    csv_save('matches.csv',ledger)
    csv_save('snapshots.csv',[dict(r,parent_shot_input=json.dumps(r['parent_shot_input']),enemy_observation_mask=json.dumps(r['enemy_observation_mask']),target_action_mask=json.dumps(r['target_action_mask'])) for r in snapshots])
    save(HERE/'api_observation.json',api)
    assert not any(n=='torch' or n=='ray' or n.startswith('ASRCAISim1') for n in sys.modules)
    print(json.dumps(dict(status=result['status'],totals=totals,snapshots=9,replay_verified=0,watcher=result['watcher']),ensure_ascii=False,indent=2))


if __name__=='__main__':main()
