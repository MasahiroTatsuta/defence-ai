"""Independent raw verification before any subsequent capture or replay."""
import math
import sys
from campaign_common import *
from remote import verify_archive, directory, OWNER
sys.path.append(str(FROZEN/'helpers'))
from ep2_verify import check_match, diagnostic_pair, performance_pair
from check_result import check_result


def verify_job(job):
    p, spec = plan(), read(RESUME/'manifest.json')
    run = verify_archive(job)
    state = read(run/'summary.json')
    assert read(run/'comparison_spec.json') == state['comparison'] == spec
    assert read(run/'ep2_execution.json') == read(HERE/'execution.json')
    assert state['execution_id'] == p['execution_id'] and state['job'] == job['job'] and state['phase'] == job['phase']
    assert state['run_id'] == run.name and state['status'] == 'batch_complete_pending_recovery'
    assert state['error_matches'] == 0 and state['active_match'] is None
    assert state['planned_matches'] == len(state['matches']) == job['planned_matches']
    assert not state['auto_adopt'] and state['performance_samples_added'] == 0
    assert state['zip_sha256'] == spec['base_spec']['zip_sha256']
    for n,h in {**p['core_helper_sha256'],**p['extra_helper_sha256']}.items(): assert sha(run/'helpers'/n) == h,n
    for n,h in spec['base_spec']['base_files'].items(): assert sha(run/'payload'/n) == h,n
    assert sha(run/spec['base_spec']['zip_name']) == spec['base_spec']['zip_sha256']
    assert read(run/'environment.json') == state['environment'] == read(FROZEN/'environment.json')
    assert read(run/'weights_input/cpu_weights_manifest.json') == spec['weight_manifest']
    for v in spec['weight_manifest']['candidates'].values():
        f = run/'weights_input'/v['file']
        assert sha(f) == v['sha256'] and f.stat().st_size == v['bytes']
    expected = expected_agent(spec)
    for n,h in expected.items(): assert sha(run/'payload/eval/SubmissionAgent'/n) == h,n
    pairs, replay_anchors, replay_results = [], [], []
    for index,(row,card) in enumerate(zip(state['matches'],job['schedule'])):
        assert all(row[k] == v for k,v in card.items())
        assert row['job'] == job['job'] and row['execution_id'] == p['execution_id']
        assert row['candidate'] == 'L50' and row['weight_sha256'] == p['fixed_weight_sha256']
        assert math.isfinite(row['score']) and 0 <= row['score'] <= 1
        assert 0 < row['elapsed_seconds'] <= 1800
        assert row['directory'] == f"matches/{index:02d}_{row['seed']}_{row['color']}_{row['opponent']}_{row['variant']}"
        dest = run/row['directory']
        cpu = read(dest/'cpu_model_environment.json')
        assert cpu['torch_threads'] == 1 and cpu['deterministic_algorithms']
        assert cpu['cpu_capability'] in ('DEFAULT','AVX2','AVX512','NO AVX')
        assert cpu['cpuinfo'] and cpu['torch_config']
        assert read(dest/'agent_manifest.json') == expected
        assert (dest/'active_checkpoint.json').read_text() == spec['checkpoint_text']['L50']
        assert {str(f.relative_to(dest)):sha(f) for f in dest.rglob('*') if f.is_file()} == row['files_sha256']
        checked = dict(check_result(dest,row['color']),**check_match(dest,row))
        assert all(row[k] == v for k,v in checked.items())
    for a,b in zip(state['matches'][::2],state['matches'][1::2]):
        if job['phase'] < 3:
            assert (a['variant'], b['variant']) == (('A_reference','EP2_readonly') if job['phase']==1 else ('A','EP2'))
            anchor = p['anchors'][str(a['condition'])]
            path = ROOT/anchor['path']
            for n,h in anchor['files_sha256'].items(): assert sha(path/n) == h,n
            checked = diagnostic_pair(run/a['directory'],run/b['directory'],a['condition_spec'],path,job['phase'])
        else:
            paths = {a['variant']:run/a['directory'],b['variant']:run/b['directory']}
            checked = performance_pair(paths['A'],paths['EP2'])
        pairs.append(dict(seed=a['seed'],color=a['color'],opponent=a['opponent'],**checked))
    assert pairs == state['pair_checks']
    verify_checker_receipts(run,state,p,job)
    launch = read(directory(job)/'launch/launch_report.json')
    return dict(status='job_complete_raw_verified',job=job['job'],phase=job['phase'],run_id=run.name,
        campaign_id=p['campaign_id'],completed_matches_verified=len(state['matches']),error_matches=0,
        inventory_sha256=sha(directory(job)/'recovered/inventory.json'),pair_checks=pairs,
        kernel=OWNER+'/'+job['slug'],version=job['version'],kernel_id=launch['kernel_id'],
        auto_adopt=False,matches=state['matches'],replay_results=replay_results)


def aggregate(reports,p):
    import statistics
    assert len({r['job'] for r in reports}) == len(reports)
    assert all(r['status']=='job_complete_raw_verified' and r['campaign_id']==p['campaign_id'] and r['error_matches']==0 for r in reports)
    for r in reports:
        job = p['jobs'][r['job']-1]
        assert r['phase']==job['phase'] and r['completed_matches_verified']==len(r['matches'])==job['planned_matches']
        assert all(all(row[k]==v for k,v in card.items()) and math.isfinite(row['score']) and 0<=row['score']<=1
                   for row,card in zip(r['matches'],job['schedule']))
    from inheritance import validate
    inherited=validate()
    diagnostic = 4 + sum(r['completed_matches_verified'] for r in reports if r['phase']<3)
    rows = [m for r in reports if r['phase']==3 for m in r['matches']]
    if rows:
        assert {r['job'] for r in reports if r['phase']<3}==set(range(1,11)), 'all24 diagnostics required before any performance'
        categories = {tag for r in reports+inherited if r['phase']<3 for pair in r['pair_checks'] for tag in pair['fixed_A_points_verified']}
        assert categories==set(read(PROPOSAL/'validation_plan.json')['diagnostic_categories'])-{'escort_dead_control'}
    assert diagnostic <= 24
    result = dict(status='complete_raw_verified' if len(reports)==30 and diagnostic==24 else 'incomplete',diagnostic_matches_verified=diagnostic,
        performance_matches_verified=len(rows),performance_samples_added=len(rows),replay_snapshots_verified=0,
        primary='no_candidate_selected',auto_adopt=False,selection_candidates=[],statistics_status='not_evaluable',statistics={},
        independent_confirmation_required=True)
    if len(rows)==160:
        assert diagnostic==24 and len(reports)==30,'all diagnostics required before performance statistics'
        result['statistics_status']='complete_exploration_only'
        for opponent in ('H4','BenchMark'):
            pairs=[];means={'A':[],'EP2':[]}
            for seed in p['performance_seeds']:
                group = [m for m in rows if m['seed']==seed and m['opponent']==opponent]
                assert len(group)==4
                values={mode:statistics.mean(m['score'] for m in group if m['variant']==mode) for mode in means}
                for mode in means: means[mode].append(values[mode])
                pairs.append(values['EP2']-values['A'])
            diff,se=statistics.mean(pairs),statistics.stdev(pairs)/math.sqrt(20)
            ratio=diff/se if se else None
            result['statistics'][opponent]=dict(seeds=20,matches_per_variant=40,
                A_mean=statistics.mean(means['A']),EP2_mean=statistics.mean(means['EP2']),paired_difference=diff,paired_se=se,difference_in_se=ratio)
        primary = result['statistics']['H4']
        positive = primary['paired_se'] > 0 and primary['paired_difference'] > 0 and primary['paired_difference'] >= 2*primary['paired_se']
        flags=[]
        for opponent in ('H4','BenchMark'):
            for color in (None,'Red','Blue'):
                differences=[]
                for seed in p['performance_seeds']:
                    group=[m for m in rows if m['seed']==seed and m['opponent']==opponent and (color is None or m['color']==color)]
                    differences.append(statistics.mean(m['score'] for m in group if m['variant']=='EP2')-statistics.mean(m['score'] for m in group if m['variant']=='A'))
                difference,se=statistics.mean(differences),statistics.stdev(differences)/math.sqrt(20)
                if difference < 0 and difference <= -2*se: flags.append(dict(opponent=opponent,color=color,difference=difference,se=se))
        result['negative2SE_flags']=flags
        result['independent_confirmation_eligible']=bool(positive and not flags)
    return result


def verify_checker_receipts(run,state,p,job):
    from check_host import validate_receipt
    expected_modes=[];expected_results=[];expected_context=[]
    for index,row in enumerate(state['matches']):
        expected_modes.append('match');expected_results.append(check_match(run/row['directory'],row));expected_context.append(row)
        if index%2:
            expected_modes.append('diagnostic_pair' if job['phase']<3 else 'performance_pair')
            expected_results.append({k:v for k,v in state['pair_checks'][index//2].items() if k not in ('seed','color','opponent')})
            expected_context.append(state['matches'][index-1:index+1])
    assert len(state['checker_runs'])==len(expected_modes)
    assert len(list((run/'checks').glob('*')))==3*len(expected_modes)
    for receipt,mode,result,context in zip(state['checker_runs'],expected_modes,expected_results,expected_context):
        assert receipt['mode']==mode and receipt['checker_timeout_seconds']==600 and 0<receipt['elapsed_seconds']<=600
        req,res,log=[run/receipt[k] for k in ('request','response','log')]
        assert req.parent==res.parent==log.parent==run/'checks'
        for k,path in [('request',req),('response',res),('log',log)]:assert sha(path)==receipt[k+'_sha256']
        request=read(req);assert request['mode']==mode
        checked=validate_receipt(req,res,'/tmp/defence_submission_venv310/bin/python',run/'helpers',{**p['core_helper_sha256'],**p['extra_helper_sha256']})
        assert checked==result
        if mode=='match':
            row=context
            assert {k:v for k,v in row.items() if k not in ('files_sha256',*result.keys())}==request['row']
            assert Path(request['dest']).parts[-2:]==tuple(Path(row['directory']).parts)
        else:
            a,b=context
            if mode=='performance_pair':
                paths={r['variant']:r['directory'] for r in (a,b)}
                assert Path(request['a']).name==Path(paths['A']).name and Path(request['b']).name==Path(paths['EP2']).name
            else:
                assert Path(request['a']).name==Path(a['directory']).name and Path(request['b']).name==Path(b['directory']).name
            if mode=='diagnostic_pair':
                assert request['condition']==job['schedule'][0]['condition_spec'] and request['phase']==job['phase']
                anchor=p['anchors'][str(job['schedule'][0]['condition'])]
                assert str(Path(request['anchor'])).endswith('/'+anchor['source_match'])
