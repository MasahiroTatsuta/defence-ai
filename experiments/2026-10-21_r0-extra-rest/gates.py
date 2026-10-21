"""監査済み固定ペアを新R0統計へ接続。旧R1ゲートは変更しない。"""
import importlib.util
from pathlib import Path
from common import HERE, ROOT, read, save, sha, stamp

PHASES=('primary','extra')
DESIGN=ROOT/'experiments/2026-10-21_r0-confirmation-design'


def comparison():
    path=DESIGN/'evaluate.py'
    assert sha(path)==read(HERE/'build_manifest.json')['comparison_sha256']
    m=importlib.util.spec_from_file_location('fixed_r0_comparison',path)
    module=importlib.util.module_from_spec(m);m.loader.exec_module(module)
    return module


def normalize(attempt,job):
    from audit import inventory,verify
    attempt=Path(attempt);archive=attempt/'job01/recovered'
    report=read(attempt/'job01/recovery_report.json')
    # 監査部品を再実行し、自己申告verifiedから統計へ通さない。
    assert verify(archive,job['job'])==report
    inventory(archive,'inventory.json',{'inventory.json'})
    native,=(archive/'files').iterdir();rows=[]
    for pair in job['blocks']:
        for card in pair:
            folder=native/'run/matches'/card['card_id']
            result=read(folder/'0/validation_results.json');detail,=result['details'].values()
            rows.append(dict(card,score=detail['scores'][card['color']],error=None,verified=True,
                metrics_sha256=sha(folder/'metrics.json'),archive_inventory_sha256=report['archive_inventory_sha256'],
                recovery_report_sha256=sha(attempt/'job01/recovery_report.json')))
    return rows


def phase_report(spec,states,phase):
    selected=[j for j in spec['jobs'] if j['phase']==phase]
    if not selected or any(not states[j['id']].get('accepted_attempt') for j in selected):
        raise ValueError('phase incomplete; no performance gate from initial pair')
    rows=[]
    for job in selected:
        item=states[job['id']];a=HERE/item['accepted_attempt']
        assert sha(a/'job01/recovery_report.json')==item['accepted_report_sha256']
        rows.extend(normalize(a,job))
    expected=[c for j in spec['jobs'] for g in j['blocks'] for c in g]
    report=comparison().evaluate(rows,expected,phase)
    save(HERE/'gates'/(phase+'_rows.json'),rows)
    report.update(rows_sha256=sha(HERE/'gates'/(phase+'_rows.json')),completed_utc=stamp())
    save(HERE/'gates'/(phase+'.json'),report)
    return report


def prerequisites(spec,states,phase):
    if phase not in PHASES:raise ValueError('unknown phase')
    if phase=='extra':
        p=HERE/'gates/primary.json'
        if not p.exists() or read(p)['status']!='passed':raise ValueError('primary gate closed')
    return next(j['id'] for j in spec['jobs'] if j['phase']==phase)


def resource_reservation(spec,states,extra_job=None):
    r=spec['resource'];normal=extra=0
    for job in spec['jobs']:
        state=states[job['id']];accepted=state.get('accepted_attempt');attempts=state.get('attempts',[])
        chosen=accepted or (attempts[-1] if attempts else None)
        normal+=state['accepted_raw_bytes'] if accepted else job['all_raw_lease_bytes']
        for name in attempts:
            if name==chosen:continue
            a=HERE/name;p=a/'job01/recovered/inventory.json'
            if p.exists():extra+=sum(v['bytes'] for v in read(p).values())+p.stat().st_size
            elif (a/'job01/post_once.lock').exists():extra+=job['all_raw_lease_bytes']
        if not accepted and chosen:
            p=HERE/chosen/'job01/recovered/inventory.json'
            if p.exists():extra+=sum(v['bytes'] for v in read(p).values())+p.stat().st_size
    if extra_job is not None:extra+=extra_job['all_raw_lease_bytes']
    total=r['baseline_bytes']+r['artifact_zip_bytes']+r['future_zip_evidence_reserve_bytes']+max(r['retry_evidence_reserve_bytes'],extra)+normal
    return dict(total_reserved_bytes=total,cap_bytes=r['cap_bytes'],normal_reserved_or_retained_bytes=normal,
        retry_reserved_or_retained_bytes=max(r['retry_evidence_reserve_bytes'],extra),fits=total<=r['cap_bytes'])
