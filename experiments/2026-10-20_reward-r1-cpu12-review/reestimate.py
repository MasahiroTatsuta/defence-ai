"""BM実測と12戦C0参照出力を反映。実測前に固定した資源境界で再判定。"""
from collections import defaultdict
from datetime import datetime,timezone
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PILOT=ROOT/json.loads((HERE/'current.json').read_text())['experiment']
OLD=ROOT/'experiments/2026-10-20_reward-r1-budget-and-zips'
read=lambda p:json.loads(p.read_bytes())


def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()


def main():
    module_spec=importlib.util.spec_from_file_location('frozen_budget',OLD/'budget.py')
    old=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(old)
    spec=read(PILOT/'campaign.json');accept=read(PILOT/'acceptance.json');rule=accept['resource_review']
    report=read(PILOT/'job01/recovery_report.json');assert report['verified_matches']==12
    assert report['status']=='api_and_all_files_verified' and report['c0_reference_verified'] and report['no_duplicate_zip']
    assert read(PILOT/'watch_state.json')['status']=='complete'
    known=defaultdict(list);sources=[];fixed_bytes=[];fixed_seconds=[];rows=[]
    for n in (1,2,3,4,5,6):
        directory=('2026-10-20_reward-r1-cpu-first' if n==1 else f'2026-10-20_reward-r1-cpu-rest-j{n:02d}') if n<6 else PILOT.name
        p=ROOT/'experiments'/directory;a=p/'job01/recovered';inv=read(a/'inventory.json');receipt=read(p/'job01/recovery_report.json')
        assert sha(a/'inventory.json')==receipt['archive_inventory_sha256']
        root,=(a/'files').iterdir();match_bytes=wall=0
        for d in sorted((root/'run/matches').iterdir()):
            m=read(d/'metrics.json');c=m['card'];t=read(d/'wall.json')['seconds'];prefix=str(d.relative_to(a))+'/'
            size=sum(v['bytes'] for k,v in inv.items() if k.startswith(prefix));match_bytes+=size;wall+=t
            known[(c['variant'],c['opponent'],c['color'])].append(dict(seconds=t,bytes=size))
            rows.append(dict(card=c,seconds=t,bytes=size,peak_rss_gib=m['peak_rss_bytes']/1024**3))
        raw=sum(v['bytes'] for v in inv.values());old_zip=spec['l50_zip_bytes'] if n<6 else 0
        fixed=raw-match_bytes+(a/'inventory.json').stat().st_size-old_zip
        fixed_bytes.append(fixed)
        started=datetime.fromisoformat((p/'job01/post_once.lock').read_text().strip());ended=datetime.fromisoformat(read(p/'watch_state.json')['finished_utc'])
        seconds=(ended-started).total_seconds()-wall;fixed_seconds.append(seconds)
        sources.append(dict(kernel_ref=receipt['kernel_ref'],matches=receipt['verified_matches'],raw_bytes=raw,
            native_bytes=sum(v['bytes'] for k,v in inv.items() if k.startswith('files/')),
            match_bytes=match_bytes,match_wall_seconds=wall,fixed_and_api_bytes_without_c0_zip=fixed,
            post_to_recovery_overhead_seconds=seconds,inventory_sha256=sha(a/'inventory.json')))
    assert len(rows)==36 and len(known)==30
    measured={k:dict(seconds=max(v['seconds'] for v in values),bytes=max(v['bytes'] for v in values)) for k,values in known.items()}
    assert len([r for r in rows if r['card']['opponent']=='BenchMark'])==6
    prior=[]
    for directory in sorted((ROOT/'experiments').glob('*reward*')):
        for path in directory.glob('job*/recovered/inventory.json'):
            entries=read(path)
            for name,pin in entries.items():
                f=(path.parent/name).resolve()
                assert f.is_relative_to(path.parent.resolve()) and f.stat().st_size==pin['bytes'] and sha(f)==pin['sha256']
            prior.append(dict(path=str(path.relative_to(ROOT)),inventory_sha256=sha(path),retained_bytes=sum(v['bytes'] for v in entries.values())+path.stat().st_size))
    retained=sum(x['retained_bytes'] for x in prior)
    zip_bytes=sum(x['zip_bytes'] for x in read(OLD/'packages.json').values())
    base=retained+zip_bytes+rule['future_zip_evidence_reserve_bytes']+rule['retry_evidence_reserve_bytes']
    fixed=math.ceil(max(fixed_bytes));overhead=math.ceil(max(fixed_seconds))
    original=read(ROOT/'experiments/2026-10-20_reward-r1-cpu-prepare/campaign.json')
    phases=old.batches(original['jobs'][5:],4)
    assert [c for p in phases for j in p['jobs'] for g in j for c in g]==[c for j in spec['jobs'][1:] for g in j['blocks'] for c in g]
    scenarios=[];per_job=[]
    for factor in (1.,rule['primary_sensitivity_multiplier'],rule['stress_multiplier']):
        summary=[];total=base
        for phase in phases:
            durations=[];bytes_=0;count=0
            for i,groups in enumerate(phase['jobs'],1):
                seconds=overhead;size=fixed
                for group in groups:
                    for c in group:
                        v=measured[(c['variant'],c['opponent'],c['color'])]
                        seconds+=factor*v['seconds'];size+=math.ceil(factor*v['bytes']);count+=1
                durations.append(seconds);bytes_+=size
                if factor==rule['primary_sensitivity_multiplier']:
                    per_job.append(dict(job_id=phase['phase']+f'_{i:03d}',cards=sum(map(len,groups)),projected_all_raw_bytes=size,projected_seconds=seconds))
            summary.append(dict(phase=phase['phase'],cards=count,jobs=len(durations),projected_hours=old.makespan(durations)/3600,projected_all_raw_bytes=bytes_));total+=bytes_
        hours={stage:sum(x['projected_hours'] for x in summary if x['phase'].startswith(stage)) for stage in ('exploration','confirmation')}
        scenarios.append(dict(multiplier=factor,phases=summary,stage_hours=hours,total_retained_bytes=total,total_gib=total/1024**3,
            output_within_cap=total<=rule['output_cap_bytes'],time_within_caps=all(hours[k]<=v for k,v in rule['time_caps_hours'].items())))
    fit=all(x['output_within_cap'] and x['time_within_caps'] for x in scenarios[:2])
    result=dict(status='native_verified_resource_scenarios_fit' if fit else 'native_verified_resource_scenarios_do_not_fit',
        completed_utc=datetime.now(timezone.utc).isoformat(),native_diagnostic_matches=12,benchmark_matches=6,errors=0,
        performance_released=False,performance_started=False,performance_samples_added=0,
        source_acceptance_sha256=sha(PILOT/'acceptance.json'),source_recovery_report_sha256=sha(PILOT/'job01/recovery_report.json'),
        observed_sources=sources,prior_sources=prior,prior_retained_bytes=retained,artifact_zip_bytes=zip_bytes,
        future_zip_evidence_reserve_bytes=rule['future_zip_evidence_reserve_bytes'],retry_evidence_reserve_bytes=rule['retry_evidence_reserve_bytes'],
        max_job_fixed_and_api_bytes=fixed,max_job_overhead_seconds=overhead,benchmark_measured=True,
        resource_primary_scenarios_fit=fit,scenarios=scenarios,local_free_bytes=shutil.disk_usage(ROOT).free,
        limitations=['少数診断seed。1.25倍は信頼上限や完走保証ではない','5並列の実行枠/将来の待機時間は性能起動前にlive再確認が必要',
            '旧非BMデータと新診断がある条件では時間/bytesそれぞれ観測最大を採用し、速い試合だけで予算を下げない',
            '性能1770カードの起動/段階判定/出力leaseは未解放。最終R0/R1 ZIPの展開検査は別工程'],matches=rows)
    (HERE/'resource_review.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    (HERE/'job_estimates_x125.json').write_text(json.dumps(dict(status='estimates_only_not_released',jobs=per_job),ensure_ascii=False,indent=2)+'\n')
    print(result['status'],'BM6 measured / 1770 not started')
    for x in scenarios:print(x['multiplier'],x['stage_hours'],round(x['total_gib'],3),'GiB',x['time_within_caps'],x['output_within_cap'])
    print('pilot',sources[-1])

if __name__=='__main__':main()
