"""全回収済み原票だけを採否計算へ接続。途中の良い得点では進行しない。"""
from datetime import datetime,timezone
import importlib.util
from pathlib import Path
from common import HERE,ROOT,read,save,sha

PHASES=('exploration_primary','exploration_extra','confirmation_primary','confirmation_extra')


def comparison():
    path=ROOT/'experiments/2026-10-19_reward-r1/compare_scores.py'
    assert sha(path)==read(HERE/'build_manifest.json')['comparison_sha256']
    modspec=importlib.util.spec_from_file_location('fixed_comparison',path)
    module=importlib.util.module_from_spec(modspec);modspec.loader.exec_module(module)
    return module


def normalize(attempt,job):
    attempt=Path(attempt);archive=attempt/'job01/recovered';report=read(attempt/'job01/recovery_report.json')
    assert report['status']=='api_and_all_files_verified' and report['verified_matches']==sum(map(len,job['blocks']))
    assert sha(archive/'inventory.json')==report['archive_inventory_sha256']
    from audit import inventory
    inventory(archive,'inventory.json',{'inventory.json'})
    native,=(archive/'files').iterdir();rows=[]
    for group in job['blocks']:
        for card in group:
            d=native/'run/matches'/card['card_id'];m=read(d/'metrics.json');result=read(d/'0/validation_results.json')
            detail,=result['details'].values();timing=read(d/'timing_gate.json')
            rows.append(dict(stage=card['stage'],seed=card['seed'],opponent=card['opponent'],color=card['color'],variant=card['variant'],
                score=detail['scores'][card['color']],error=False,verified=True,offline=True,cold=True,
                action_max_seconds=max(max(t['official_max_seconds'],t['cold_first_seconds']) for t in timing['teams'].values()),
                peak_rss_gib=m['peak_rss_bytes']/1024**3,artifact_sha256=sha(d/'metrics.json'),
                archive_inventory_sha256=report['archive_inventory_sha256'],recovery_report_sha256=sha(attempt/'job01/recovery_report.json')))
    return rows


def phase_report(spec,states,phase):
    selected=[j for j in spec['jobs'] if j['phase']==phase]
    if any(not states[j['id']].get('accepted_attempt') for j in selected):raise ValueError('phase incomplete')
    stage,part=phase.split('_',1);phases=[stage+'_primary']+([stage+'_extra'] if part=='extra' else [])
    rows=[];sources=[]
    for job in spec['jobs']:
        if job['phase'] not in phases:continue
        a=HERE/states[job['id']]['accepted_attempt']
        assert sha(a/'job01/recovery_report.json')==states[job['id']]['accepted_report_sha256']
        rows.extend(normalize(a,job))
        sources.append(dict(job_id=job['id'],attempt=str(a.relative_to(HERE)),recovery_report_sha256=sha(a/'job01/recovery_report.json')))
    report=comparison().evaluate(rows,stage,'all' if part=='extra' else 'primary')
    dest=HERE/'gates';dest.mkdir(exist_ok=True)
    save(dest/(phase+'_rows.json'),rows)
    report.update(rows_sha256=sha(dest/(phase+'_rows.json')),sources=sources,completed_utc=datetime.now(timezone.utc).isoformat())
    save(dest/(phase+'.json'),report)
    return report


def prerequisites(spec,states,phase):
    index=PHASES.index(phase)
    if index:
        previous=HERE/'gates'/(PHASES[index-1]+'.json')
        if not previous.exists() or read(previous)['status']!='passed':raise ValueError('previous performance gate closed')
    first=next(j for j in spec['jobs'] if j['phase']==phase)
    return first['id']


def resource_reservation(spec,states,extra_job=None):
    """未完了カード全件を予約。追加試行/失敗原本はretry枠を消費する。"""
    r=spec['resource'];normal=extra=0
    for job in spec['jobs']:
        state=states[job['id']];accepted=state.get('accepted_attempt');attempts=state.get('attempts',[])
        chosen=accepted or (attempts[-1] if attempts else None)
        normal+=state.get('accepted_raw_bytes',job['all_raw_lease_bytes']) if accepted else job['all_raw_lease_bytes']
        for name in attempts:
            if name==chosen:continue
            a=HERE/name;inv=a/'job01/recovered/inventory.json'
            if inv.exists():extra+=sum(v['bytes'] for v in read(inv).values())+inv.stat().st_size
            elif (a/'job01/post_once.lock').exists():extra+=job['all_raw_lease_bytes']
        # A failed latest attempt remains retained while the planned lease reserves its replacement.
        if not accepted and chosen and (HERE/chosen/'job01/recovered/inventory.json').exists():
            p=HERE/chosen/'job01/recovered/inventory.json';extra+=sum(v['bytes'] for v in read(p).values())+p.stat().st_size
    if extra_job is not None:extra+=extra_job['all_raw_lease_bytes']
    total=r['baseline_bytes']+r['artifact_zip_bytes']+r['future_zip_evidence_reserve_bytes']+max(r['retry_evidence_reserve_bytes'],extra)+normal
    return dict(total_reserved_bytes=total,cap_bytes=r['cap_bytes'],normal_reserved_or_retained_bytes=normal,
        retry_reserved_or_retained_bytes=max(r['retry_evidence_reserve_bytes'],extra),fits=total<=r['cap_bytes'])
