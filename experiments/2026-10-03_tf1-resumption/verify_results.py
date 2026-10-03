"""Revalidate legacy prefix and new batches without promoting historical failures."""
import argparse
import copy
import math
import sys
from common import *

def validate_rows(rows,schedule,spec,*,legacy=False,batch=None):
    assert len(rows)==len(schedule)
    for i,(r,c) in enumerate(zip(rows,schedule)):
        assert all(r[k]==v for k,v in c.items()),'card/order/provenance mismatch'
        assert r['candidate']=='L50' and r['weight_sha256']==spec['fixed_weight_sha256']
        assert math.isfinite(r['score']) and 0<=r['score']<=1
        assert r['outcome'] in ('win','loss','draw') and r['action_calls']>0
        assert math.isfinite(r['max_team_action_seconds']) and 0<=r['max_team_action_seconds']<3
        assert 0<r['peak_rss_bytes']<7.5*1024**3
        assert math.isfinite(r['elapsed_seconds']) and 0<=r['elapsed_seconds']<=(600 if legacy else 1800)
        assert r['directory']==f"matches/{i:02d}_{r['seed']}_{r['color']}_{r['opponent']}_{r['variant']}"
        if not legacy:
            assert r['batch']==batch and r['source_plan_id']==spec['source_plan_id']
            assert r['resume_protocol_id']==spec['resume_protocol_id']
        f=r['fallback']
        assert f['observed_missile_targets_verified'] is True and f['queue_missing_samples']==0
        assert math.isfinite(f['max_conservative_action_seconds']) and 0<=f['max_conservative_action_seconds']<3
        assert type(f['changed_actions']) is int and f['changed_actions']>=0
        if r['variant']=='A':assert f['changed_actions']==0
        assert {'0/validation_results.json','match.log','metrics.json','agent_manifest.json',
            'active_checkpoint.json','trace.jsonl.gz','decisions.jsonl.gz','fallback.jsonl.gz',
            'fallback_manifest.json','weapon_pipeline.jsonl.gz'}<=set(r['files_sha256'])
        for n,h in r['files_sha256'].items():
            assert not n.startswith('/') and '..' not in n.split('/')
            assert len(h)==64 and all(c in '0123456789abcdef' for c in h)

def validate_batch(state,spec):
    validate_execution(spec)
    batch=state['batch'];assert type(batch) is int and 1<=batch<=19
    planned=spec['batches'][batch-1]
    assert state['plan_id']==spec['plan_id'] and state['comparison']==spec
    assert state['source_plan_id']==spec['source_plan_id'] and state['resume_protocol_id']==spec['resume_protocol_id']
    assert state['run_id'].startswith(f'cpu_tf1_resume_b{batch:02d}_')
    assert state['status']=='batch_complete_pending_recovery' and state['error_matches']==0
    assert state['active_match'] is None and state['planned_matches']==planned['planned_matches']
    assert state['performance_samples_added']==0 and state['auto_adopt'] is False
    validate_rows(state['matches'],planned['schedule'],spec,batch=batch)
    checks=state['pair_checks'];assert len(checks)==planned['planned_matches']//2
    for a,b,p in zip(state['matches'][::2],state['matches'][1::2],checks):
        assert all(p[k]==a[k]==b[k] for k in ('seed','color','opponent'))
        tf=a if a['variant']=='TF1' else b
        assert p['matched_before_interference'] is True
        assert p['first_change_time']==tf['fallback']['first_change_time']
        assert p['full_match_equal_if_unchanged']==(tf['fallback']['changed_actions']==0)
    return state['matches']

def verify_raw(run,spec,state):
    assert run.name==state['run_id'] and read(run/'comparison_spec.json')==state['comparison']==spec
    assert state['zip_sha256']==spec['base_spec']['zip_sha256']
    for n,h in spec['helper_sha256'].items():assert sha(FROZEN/'helpers'/n)==sha(run/'helpers'/n)==h,n
    for n,h in spec['base_spec']['base_files'].items():assert sha(run/'payload'/n)==h,n
    assert sha(run/spec['base_spec']['zip_name'])==spec['base_spec']['zip_sha256']
    assert read(run/'weights_input/cpu_weights_manifest.json')==spec['weight_manifest']
    for v in spec['weight_manifest']['candidates'].values():
        p=run/'weights_input'/v['file'];assert sha(p)==v['sha256'] and p.stat().st_size==v['bytes']
    assert read(run/'environment.json')==state['environment']==read(FROZEN/'environment.json')
    sys.path.append(str(FROZEN/'helpers'))
    from fallback_verify import check_match,pair_check
    from check_result import check_result
    for r in state['matches']:
        dest=run/r['directory']
        assert read(dest/'agent_manifest.json')==expected_agent(spec)
        assert (dest/'active_checkpoint.json').read_text()==spec['checkpoint_text']['L50']
        checked=dict(check_result(dest,r['color']),**check_match(dest,r,None))
        assert all(r[k]==v for k,v in checked.items()),r['directory']
        assert {str(p.relative_to(dest)):sha(p) for p in dest.rglob('*') if p.is_file()}==r['files_sha256']
    pairs=[]
    for a,b in zip(state['matches'][::2],state['matches'][1::2]):
        paths={r['variant']:run/r['directory'] for r in (a,b)}
        pairs.append(dict(seed=a['seed'],color=a['color'],opponent=a['opponent'],**pair_check(paths['A'],paths['TF1'])))
    assert pairs==state['pair_checks']
    for n,h in expected_agent(spec).items():assert sha(run/'payload/eval/SubmissionAgent'/n)==h,n

def import_legacy(spec):
    protocol,original=validate_execution(spec);source=protocol['source_reuse']
    assert sha(FRESH/'part1_failure_verification.json')==source['recovery_report_sha256']
    assert sha(FRESH/'part1_recovery_inventory.json')==source['inventory_sha256']
    inventory=read(FRESH/'part1_recovery_inventory.json')
    assert len(inventory)==source['raw_inventory_files_rechecked']==339
    recovered=FRESH/'part1_recovered';run=recovered/'files'/source['run_id']
    for n,v in inventory.items():
        p=recovered/'files'/n if n.startswith(source['run_id']+'/') else recovered/n
        assert p.stat().st_size==v['bytes'] and sha(p)==v['sha256'],n
    meta=read(recovered/'kernel-metadata.json')
    assert meta['id']==source['kernel_id'] and meta['currentVersionNumber']==source['version']==1
    assert meta['isPrivate'] and not any(meta[k] for k in ('enableGpu','enableTpu','enableInternet'))
    assert meta['kernelDataSources']==['masahirotatsuta/defence-ai4','masahirotatsuta/defence-ai11']
    assert code_hashes(read(recovered/'defence-ai15.ipynb'))==code_hashes(read(ROOT/'kaggle_nb/notebooks/cpu_tf1_fresh_part1.ipynb'))
    state=read(run/'summary.json')
    assert state['status']=='failed' and state['error_matches']==1 and state['part']==1
    assert state['plan_id']==original['plan_id'] and state['active_match']=='12_26100211_Red_BenchMark_A'
    assert state['failure_stage']=='evaluating' and state['reason']=='時間制限: match.log'
    assert digest(state['matches'])==source['validated_prefix_rows_sha256']
    validate_rows(state['matches'],original['schedule'][:12],original,legacy=True)
    verify_raw(run,original,state)
    rows=[]
    for i,r in enumerate(state['matches']):
        rows.append(dict(copy.deepcopy(r),original_index=i,provenance=dict(source_kind='legacy_completed_prefix',
            kernel=source['kernel'],version=source['version'],kernel_id=source['kernel_id'],run_id=run.name,
            historical_run_status='failed',source_plan_id=original['plan_id'],summary_sha256=sha(run/'summary.json'))))
    return dict(status='legacy_prefix_revalidated',plan_id=spec['plan_id'],resume_protocol_id=protocol['plan_id'],
        historical_run_status='failed',historical_error_matches=1,historical_incomplete_attempts_excluded=1,
        reused_completed_matches=12,reused_completed_pairs=6,error_matches_included=0,
        raw_inventory_files_rechecked=339,performance_status='not_evaluable',auto_adopt=False,
        source_inventory_sha256=source['inventory_sha256'],source_recovery_report_sha256=source['recovery_report_sha256'],matches=rows)

def verify_batch(run,spec):
    run=Path(run);state=read(run/'summary.json')
    validate_batch(state,spec);verify_raw(run,spec,state)
    return state

def verify_recovery(batch,spec):
    """Saved API identity + complete output inventory + raw checks, on every reuse."""
    from api import settings,OWNER,SLUG
    dest=HERE/f'batch{batch:02d}_recovered';check=HERE/f'batch{batch:02d}_recovery_checks'
    launch=read(HERE/f'batch{batch:02d}_launch/launch_report.json')
    assert launch['status']=='saved_version_verified' and launch['plan_id']==spec['plan_id']
    meta=read(dest/'kernel-metadata.json');settings(meta)
    assert meta['id']==launch['kernel_id'] and meta['currentVersionNumber']==launch['version']==batch
    assert code_hashes(read(dest/(SLUG+'.ipynb')))==code_hashes(check_notebook(batch,spec))
    assert read(check/'status.json')['status']=='complete'
    inventory=read(check/'inventory.json')
    index=read(check/'output-index.json')
    names=[r.get('fileName') or r['fileNameNullable'] for r in index]
    assert len(names)==len(set(names)) and all(n.startswith(f'cpu_tf1_resume_b{batch:02d}_') for n in names)
    assert len({n.split('/')[0] for n in names})==1
    assert set(inventory)==set(names)|{'api/'+n for n in (SLUG+'.ipynb','kernel-metadata.json','kernel-log.json','kernel-log.txt')}
    for n,v in inventory.items():
        p=dest/n[4:] if n.startswith('api/') else dest/'files'/n
        assert sha(p)==v['sha256'] and p.stat().st_size==v['bytes'],n
    run=dest/'files'/names[0].split('/')[0];state=verify_batch(run,spec)
    assert (check/'run-id.txt').read_text().strip()==run.name
    rows=[]
    for r in state['matches']:
        rows.append(dict(copy.deepcopy(r),provenance=dict(source_kind='resumption_batch',batch=batch,
            kernel=OWNER+'/'+SLUG,version=batch,kernel_id=meta['id'],run_id=run.name,
            source_plan_id=spec['plan_id'],summary_sha256=sha(run/'summary.json'),
            inventory_sha256=sha(check/'inventory.json'))))
    return dict(status='batch_complete_recovered',plan_id=spec['plan_id'],batch=batch,
        run_id=run.name,completed_matches_verified=len(rows),error_matches=0,
        raw_inventory_sha256=sha(check/'inventory.json'),auto_adopt=False,matches=rows)

def aggregate_recovered(through,spec):
    from resumption_analysis import analyze
    assert type(through) is int and 0<=through<=19
    legacy=import_legacy(spec)
    # A saved report alone never substitutes for rechecking the underlying raw output.
    assert read(HERE/'legacy_import.json')==legacy
    batches=[]
    for i in range(1,through+1):
        report=verify_recovery(i,spec)
        assert read(HERE/f'batch{i:02d}_recovery_report.json')==report
        batches.append(report)
    return analyze(legacy,batches,spec,recovered=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--import-legacy',action='store_true')
    parser.add_argument('--through',type=int)
    args=parser.parse_args();spec=read(HERE/'manifest.json')
    if args.import_legacy:
        report=import_legacy(spec);save(HERE/'legacy_import.json',report)
        print('旧12件/6対を再検査。失敗履歴1件は除外し、元status=failedを保持。')
    if args.through is not None:
        report=aggregate_recovered(args.through,spec)
        save(HERE/f'aggregate_through_{args.through:02d}.json',report)
        print(json.dumps(report,ensure_ascii=False,indent=2))

if __name__=='__main__':main()
