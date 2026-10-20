"""終了済み原票の全SHA・最終GET・seed集計を独立確認。追加対戦/ML起動なし。"""
import csv
from datetime import datetime,timezone
import hashlib
import json
import math
import os
from pathlib import Path
import statistics
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CAMPAIGN=ROOT/'experiments/2026-10-21_reward-r1-performance'
sys.path.insert(0,str(CAMPAIGN))
import launch


def read(p):return json.loads(p.read_bytes())
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024**2),b''):h.update(b)
    return h.hexdigest()
def save(p,x):p.write_text(json.dumps(x,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def estimate(xs):
    return dict(n=len(xs),mean=statistics.mean(xs),se=statistics.stdev(xs)/math.sqrt(len(xs)))
def alive(pid):
    if not pid:return False
    try:os.kill(pid,0);return True
    except ProcessLookupError:return False


def main():
    state=read(CAMPAIGN/'state.json');spec=read(CAMPAIGN/'campaign.json');gate=read(CAMPAIGN/'gates/exploration_primary.json')
    assert state['status']=='not_passed' and state['stop_reason']=='performance_gate_not_passed'
    assert state['verified_matches']==240 and not state['active_attempts'] and not state['errors']
    assert gate['status']=='not_passed' and gate['rows']==240 and gate['seed_units']==20
    manifest=read(CAMPAIGN/'build_manifest.json')
    for name,pin in manifest['sources_sha256'].items():assert sha(CAMPAIGN/name)==pin
    for name,pin in manifest['helpers_sha256'].items():assert sha(CAMPAIGN/'runtime'/name)==pin
    assert read(CAMPAIGN/'verification.json')['tests']==16
    canonical=[];original_count=original_bytes=retained_bytes=0;scores={};outcomes={};timing=[];rss=[];walls=[];pids=[]
    for job in spec['jobs']:
        item=state['jobs'][job['id']]
        if job['phase']!='exploration_primary':
            assert not item['attempts'] and not item.get('accepted_attempt');continue
        assert len(item['attempts'])==1 and item['accepted_attempt']==item['attempts'][0]
        attempt=CAMPAIGN/item['accepted_attempt'];archive=attempt/'job01/recovered';receipt=read(attempt/'job01/recovery_report.json');inv=read(archive/'inventory.json')
        assert receipt['status']=='api_and_all_files_verified' and receipt['c0_reference_verified'] and receipt['no_duplicate_zip']
        assert sha(attempt/'job01/recovery_report.json')==item['accepted_report_sha256']
        assert sha(archive/'inventory.json')==receipt['archive_inventory_sha256']
        assert set(inv)=={str(f.relative_to(archive)) for f in archive.rglob('*') if f.is_file() and f.name!='inventory.json'} or set(inv)=={str(f.relative_to(archive)) for f in archive.rglob('*') if f.is_file() and f!=archive/'inventory.json'}
        for name,pin in inv.items():
            f=(archive/name).resolve();assert f.is_relative_to(archive.resolve())
            assert f.stat().st_size==pin['bytes'] and sha(f)==pin['sha256']
        size=sum(v['bytes'] for v in inv.values());retained=size+(archive/'inventory.json').stat().st_size
        assert retained==item['accepted_raw_bytes'] and retained<=job['all_raw_lease_bytes']
        original_count+=len(inv);original_bytes+=size;retained_bytes+=retained
        native,=(archive/'files').iterdir();assert not list(native.rglob('*.zip'))
        for block_no,group in enumerate(job['blocks'],1):
            block=read(native/'run'/f'block_{block_no:03d}.json')
            assert block['same_cpu'] and block['initial_state_rng_equal'] and not block['cpp_rng_internal_state_captured']
            for card in group:
                d=native/'run/matches'/card['card_id'];result=read(d/'0/validation_results.json');m=read(d/'metrics.json')
                detail,=result['details'].values();key=(card['stage'],card['seed'],card['opponent'],card['color'],card['variant'])
                assert key not in scores and result['status']=='success' and m['completed'] and m['failure'] is None
                scores[key]=detail['scores'][card['color']];outcomes[key]=(result['win'],result['loss'],result['draw'])
                rss.append(m['peak_rss_bytes']/1024**3);walls.append(read(d/'wall.json')['seconds'])
        timing.extend(t for r in receipt['timing'] for t in r['teams'].values())
        watch=read(attempt/'watch_state.json');assert watch['status']=='complete'
        pids.extend(watch.get(k) for k in ('pid','sse_pid','response_watch_pid'))
        # Fresh GETs validate current saved version/code/environment without changing raw snapshots.
        current=launch.current(attempt);assert current['status']=='complete'
        canonical.append(dict(job_id=job['id'],kernel_ref=receipt['kernel_ref'],version=1,matches=receipt['verified_matches'],
            originals=len(inv),original_bytes=size,retained_with_inventory_bytes=retained,
            recovery_report_sha256=sha(attempt/'job01/recovery_report.json'),archive_inventory_sha256=sha(archive/'inventory.json'),
            final_metadata_sha256=sha(attempt/'job01/latest-metadata.json'),final_status_sha256=sha(attempt/'job01/latest-status.json')))
        time.sleep(1.1)
    plan=ROOT/'experiments/2026-10-19_seminar-gap-review/cards.csv'
    assert sha(plan)==spec['cpu_binding']['cards_sha256']
    with plan.open(newline='') as f:
        expected={(r['stage'],int(r['seed']),r['opponent'],r['color'],r['variant']) for r in csv.DictReader(f)
            if r['stage']=='exploration' and r['opponent'] in ('H4','C0')}
    assert set(scores)==expected and len(scores)==240 and len(canonical)==21
    normalized=read(CAMPAIGN/'gates/exploration_primary_rows.json')
    assert sha(CAMPAIGN/'gates/exploration_primary_rows.json')==gate['rows_sha256']
    for r in normalized:
        key=(r['stage'],r['seed'],r['opponent'],r['color'],r['variant'])
        assert scores[key]==r['score'] and r['verified'] and not r['error']
    seeds=sorted({k[1] for k in scores})
    def deltas(arm,baseline,ops=('H4','C0'),colors=('Red','Blue')):
        return [statistics.mean(scores['exploration',s,o,c,arm]-scores['exploration',s,o,c,baseline] for o in ops for c in colors) for s in seeds]
    for label,reported in gate['estimates'].items():
        contrast,*subset=label.split('/');baseline=contrast.split('-')[1]
        ops=('H4','C0') if subset[0]=='primary' else (subset[0],);colors=('Red','Blue') if len(subset)==1 else (subset[1],)
        actual=estimate(deltas('R1',baseline,ops,colors))
        assert actual['n']==reported['n'] and abs(actual['mean']-reported['mean'])<1e-14 and abs(actual['se']-reported['se'])<1e-14
    summaries={}
    for arm in ('C0','R0','R1'):
        seed_means=[statistics.mean(scores['exploration',s,o,c,arm] for o in ('H4','C0') for c in ('Red','Blue')) for s in seeds]
        vals=[v for k,v in scores.items() if k[-1]==arm]
        result=estimate(seed_means);result.update(matches=len(vals),win=sum(v[0] for k,v in outcomes.items() if k[-1]==arm),
            loss=sum(v[1] for k,v in outcomes.items() if k[-1]==arm),draw=sum(v[2] for k,v in outcomes.items() if k[-1]==arm),
            opponents={o:statistics.mean(v for k,v in scores.items() if k[-1]==arm and k[2]==o) for o in ('H4','C0')})
        summaries[arm]=result
    contrasts={a+'-'+b:estimate(deltas(a,b)) for a,b in (('R1','R0'),('R1','C0'),('R0','C0'))}
    for x in contrasts.values():x['difference_in_se']=x['mean']/x['se'] if x['se'] else None
    pids.extend(state.get(k) for k in ('pid','caffeinate_pid'));remaining=[pid for pid in pids if alive(pid)]
    assert not remaining,('monitor PIDs still alive',remaining)
    elapsed=(datetime.fromisoformat(state['finished_utc'])-datetime.fromisoformat(state['started_utc'])).total_seconds()
    result=dict(status='completed_with_preregistered_performance_gate_stop',completed_utc=datetime.now(timezone.utc).isoformat(),
        conditionally_authorized_target_matches=1770,verified_matches=240,unstarted_matches=1530,executed_jobs=21,unstarted_jobs=131,
        execution_errors=0,reuploads=0,failed_native_attempts=0,raw_files=original_count,raw_bytes=original_bytes,
        raw_retained_with_inventories_bytes=retained_bytes,prior_raw_retained_bytes=spec['resource']['baseline_bytes'],
        actual_retained_raw_plus_existing_zips_bytes=spec['resource']['baseline_bytes']+retained_bytes+spec['resource']['artifact_zip_bytes'],
        cap_bytes=spec['resource']['cap_bytes'],elapsed_seconds_including_initial_preparation=elapsed,
        total_match_wall_seconds=sum(walls),max_official_action_seconds=max(t['official_max_seconds'] for t in timing),
        max_factory_plus_first_seconds=max(t['cold_first_seconds'] for t in timing),max_peak_rss_gib=max(rss),
        same_cpu_initial_physics_public_rng_verified_triples=80,cpp_rng_internal_state_captured=False,
        c0_reference_all_jobs_verified=True,duplicate_output_zips=0,final_get_all21_complete_v1=True,monitor_pids_all_exited=True,
        running_or_recovery_pending=0,active_output_reservations=0,planned_unstarted_leases_released_after_gate_stop=True,
        primary_seed_units=20,gate_status='not_passed',failed_checks=[k for k,v in gate['checks'].items() if not v],
        statistics=summaries,contrasts=contrasts,R1_adopted=False,R0_adopted=False,
        R0_vs_C0_interpretation='exploratory contrast on training opponents; fresh-seed/heldout confirmation required, no candidate replacement',
        heldout_and_benchmark_measured=False,independent_confirmation_started=False,final_zip_native_verified=False,competition_submission_started=False,
        gate_sha256=sha(CAMPAIGN/'gates/exploration_primary.json'),rows_sha256=sha(CAMPAIGN/'gates/exploration_primary_rows.json'),
        terminal_state_sha256=sha(CAMPAIGN/'state.json'),campaign_sha256=sha(CAMPAIGN/'campaign.json'),jobs=canonical)
    save(HERE/'completion.json',result)
    with (HERE/'scores.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['stage','seed','opponent','color','variant','score','win','loss','draw'])
        for k in sorted(scores):w.writerow([*k,scores[k],*outcomes[k]])
    print('240 verified / 1530 not started / 21 final GET complete / all monitors exited')
    print('summary',summaries);print('contrasts',contrasts)
    print('raw',original_count,original_bytes,'seconds',elapsed,'cold',result['max_factory_plus_first_seconds'],'rss',max(rss))


if __name__=='__main__':main()
