"""Recheck full archived bytes and raw traces before starting later phases."""
import itertools
import math
import statistics
import sys
from collections import Counter
from campaign_common import *
from remote import verify_archive,directory,OWNER
sys.path.append(str(FROZEN/'helpers'))
from shared_verify import check_match,equal_full,candidate_pair
from check_result import check_result


def anchor(p,case,variant):
    entry=p['anchors'][str(case)][variant];dest=ROOT/entry['path']
    for n,h in entry['files_sha256'].items():assert sha(dest/n)==h,(case,n)
    return dest


def verify_job(job):
    if job.get('reuse_completed_diagnostics'):
        from reuse_diagnostics import verify_reuse
        return verify_reuse()
    p=plan();spec=read(RESUME/'manifest.json');run=verify_archive(job);state=read(run/'summary.json')
    assert read(run/'comparison_spec.json')==state['comparison']==spec
    assert read(run/'tf2_execution.json')==read(HERE/'execution.json')
    assert state['execution_id']==p['execution_id'] and state['job']==job['job'] and state['phase']==job['phase']
    assert state['run_id']==run.name and state['status']=='batch_complete_pending_recovery'
    assert state['error_matches']==0 and state['active_match'] is None
    assert state['planned_matches']==len(state['matches'])==job['planned_matches']
    assert state['auto_adopt'] is False and state['performance_samples_added']==0
    assert state['zip_sha256']==spec['base_spec']['zip_sha256']
    for n,h in {**p['core_helper_sha256'],**p['extra_helper_sha256']}.items():assert sha(run/'helpers'/n)==h,n
    for n,h in spec['base_spec']['base_files'].items():assert sha(run/'payload'/n)==h,n
    assert sha(run/spec['base_spec']['zip_name'])==spec['base_spec']['zip_sha256']
    assert read(run/'environment.json')==state['environment']==read(FROZEN/'environment.json')
    assert read(run/'weights_input/cpu_weights_manifest.json')==spec['weight_manifest']
    for v in spec['weight_manifest']['candidates'].values():
        f=run/'weights_input'/v['file'];assert sha(f)==v['sha256'] and f.stat().st_size==v['bytes']
    expected=expected_agent(spec)
    for n,h in expected.items():assert sha(run/'payload/eval/SubmissionAgent'/n)==h,n
    replay=[]
    for i,(r,c) in enumerate(zip(state['matches'],job['schedule'])):
        assert all(r[k]==v for k,v in c.items()) and r['job']==job['job'] and r['execution_id']==p['execution_id']
        assert r['candidate']=='L50' and r['weight_sha256']==p['fixed_weight_sha256']
        assert math.isfinite(r['score']) and 0<=r['score']<=1 and r['outcome'] in ('win','loss','draw')
        assert math.isfinite(r['elapsed_seconds']) and 0<r['elapsed_seconds']<=1800
        assert r['directory']==f"matches/{i:02d}_{r['seed']}_{r['color']}_{r['opponent']}_{r['variant']}"
        dest=run/r['directory']
        assert read(dest/'agent_manifest.json')==expected
        assert (dest/'active_checkpoint.json').read_text()==spec['checkpoint_text']['L50']
        actual_files={str(f.relative_to(dest)):sha(f) for f in dest.rglob('*') if f.is_file()}
        assert actual_files==r['files_sha256'],'match raw SHA mismatch'
        checked=dict(check_result(dest,r['color']),**check_match(dest,r))
        assert all(r[k]==v for k,v in checked.items()),'saved checker result mismatch'
        if job['phase']==1:
            replay.append(dict(case=r['case'],variant=r['variant'],**equal_full(anchor(p,r['case'],'TF1'),dest)))
        elif job['phase']==2 and r['variant']=='A':
            replay.append(dict(case=r['case'],variant='A',**equal_full(anchor(p,r['case'],'A'),dest)))
    pairs=[]
    for a,b in zip(state['matches'][::2],state['matches'][1::2]):
        assert all(a[k]==b[k] for k in ('phase','seed','color','opponent'))
        paths={r['variant']:run/r['directory'] for r in (a,b)}
        checked=equal_full(paths['TF1'],paths['TF1S']) if job['phase']==1 else candidate_pair(paths['A'],paths['TF2'])
        pairs.append(dict(seed=a['seed'],color=a['color'],opponent=a['opponent'],**checked))
    assert pairs==state['pair_checks']
    launch=read(directory(job)/'launch/launch_report.json')
    return dict(status='job_complete_raw_verified',job=job['job'],phase=job['phase'],run_id=run.name,
        campaign_id=p['campaign_id'],completed_matches_verified=len(state['matches']),error_matches=0,
        inventory_sha256=sha(directory(job)/'recovered/inventory.json'),saved_anchor_replays=replay,
        kernel=OWNER+'/'+job['slug'],version=job['version'],kernel_id=launch['kernel_id'],
        auto_adopt=False,matches=state['matches'])


def estimate(values):
    assert len(values)>=2 and all(math.isfinite(x) for x in values)
    return dict(n=len(values),mean=statistics.mean(values),se=statistics.stdev(values)/math.sqrt(len(values)))


def aggregate(reports,p):
    assert len({r['job'] for r in reports})==len(reports),'duplicate report'
    assert all(r['status']=='job_complete_raw_verified' and r['error_matches']==0 and r['campaign_id']==p['campaign_id'] for r in reports)
    rows=[r for report in reports if report['phase']==3 for r in report['matches']]
    cards=[c for j in p['jobs'] if j['phase']==3 for c in j['schedule']]
    key=lambda r:tuple(r[k] for k in ('phase','seed','color','opponent','variant'))
    assert len({key(r) for r in rows})==len(rows) and set(map(key,rows))<=set(map(key,cards))
    out=dict(status='incomplete_not_for_selection',primary='not_evaluable',performance_matches_verified=len(rows),
        diagnostic_matches_verified=sum(r['completed_matches_verified'] for r in reports if r['phase']<3),
        auto_adopt=False,selection_candidates=[],groups={},comparisons={})
    if len(rows)!=160 or out['diagnostic_matches_verified']!=24:return out
    assert {r['job'] for r in reports}==set(range(1,27)), 'all diagnostic and performance reports required'
    assert set(map(key,rows))==set(map(key,cards))
    lookup={key(r):r for r in rows}
    def score(v,o,s,c):return lookup[(3,s,c,o,v)]['score']
    seeds=range(26100410,26100430)
    adverse=False
    for v in ('A','TF2'):
        out['groups'][v]={}
        for o in ('H4','BenchMark'):
            out['groups'][v][o]=dict(seed_balanced_score=estimate([statistics.mean(score(v,o,s,c) for c in ('Red','Blue')) for s in seeds]),
                outcomes=dict(Counter(r['outcome'] for r in rows if r['variant']==v and r['opponent']==o)))
    for o in ('H4','BenchMark'):
        by_color={c:estimate([score('TF2',o,s,c)-score('A',o,s,c) for s in seeds]) for c in ('Red','Blue')}
        delta=estimate([statistics.mean(score('TF2',o,s,c)-score('A',o,s,c) for c in ('Red','Blue')) for s in seeds])
        for d in (delta,*by_color.values()):
            if d['mean']<0 and (d['se']==0 or d['mean']<=-2*d['se']):adverse=True
        out['comparisons'][o]=dict(delta=delta,by_color=by_color)
    main=out['comparisons']['H4']['delta']
    selected=main['mean']>0 and main['se']>0 and main['mean']>=2*main['se'] and not adverse
    out.update(status='complete_raw_verified',primary='independent_retest_candidate' if selected else 'no_candidate_selected',
        selection_candidates=['TF2'] if selected else [],adverse_signal=adverse,error_matches=0,independent_confirmation_required=True)
    return out
