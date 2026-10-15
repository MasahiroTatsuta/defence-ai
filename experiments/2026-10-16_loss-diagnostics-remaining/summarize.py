"""回収済み原本から件数/制限/支持を集約する。API/native/MLなし。"""
from collections import Counter
import hashlib
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SOURCE=ROOT/'experiments/2026-10-16_loss-diagnostics-retry2'


def read(p):return json.loads(p.read_text())
def sha(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def collect():
    spec=read(SOURCE/'campaign.json')
    results=[];cards=[];support=[];maximum=0.;rss=0;count=0;size=0
    for job in spec['jobs']:
        n=job['job'];report_path=SOURCE/f'job{n:02d}/recovery_report.json'
        audit_path=(ROOT/'experiments/2026-10-16_loss-diagnostics-cold-retry2/independent_audit.json') if n==1 else HERE/f'job{n:02d}/independent_audit.json'
        if not report_path.exists() or not audit_path.exists():break
        report=read(report_path);audit=read(audit_path);archive=report_path.parent/'recovered'
        assert report['status']=='job_complete_api_and_files_verified'
        assert audit['status'] in ('independently_verified','cold_pair_independently_verified')
        inventory=read(archive/'inventory.json')
        assert sha(archive/'inventory.json')==report['archive_inventory_sha256']
        actual={str(p.relative_to(archive)) for p in archive.rglob('*') if p.is_file() and p.name!='inventory.json'}
        assert actual==set(inventory)
        for name,record in inventory.items():
            p=archive/name
            assert not p.is_symlink() and p.resolve().is_relative_to(archive.resolve())
            assert sha(p)==record['sha256'] and p.stat().st_size==record['bytes'],(n,name)
        root,=(archive/'files').glob(job['run_prefix']+'*')
        receipt=read(root/'phase1_receipt.json')
        # ローカルは整形JSON、worker原本はcompact JSON。内容と各原本のSHAを別に検査する。
        assert read(root/'campaign.json')==spec
        assert receipt['campaign_sha256']==sha(root/'campaign.json') and receipt['campaign_id']==spec['campaign_id']
        assert receipt['job']==n and receipt['verification_python'][:2]==[3,10]
        assert receipt['verified_pairs']==len(job['cards'])//2 and receipt['performance_samples_added']==0
        assert receipt==report['worker_receipt']
        counts=Counter(c['phase'] for c in job['cards'])
        assert receipt['verified_cold_prefix']==counts['cold_prefix']
        assert receipt['verified_full_matches']==len(job['cards'])-counts['cold_prefix']
        for c in job['cards']:
            dest=root/'matches'/(c['phase']+'_'+c['pair_id']+'_'+c['variant'])
            m=read(dest/'metrics.json');assert m['completed'] and m['failure'] is None and m['card']==c
            assert m['shadow_only'] and m['performance_samples_added']==0
            assert m['includes_first_model_load'] and not m['model_warmup']
            assert len(m['cpu_affinity'])<=4 and 0<m['peak_rss_bytes']<7.5*1024**3
            rss=max(rss,m['peak_rss_bytes'])
            for key in ('team_action_seconds','conservative_team_seconds'):
                for values in m[key].values():
                    assert values and all(0<=v<3 for v in values)
                    maximum=max(maximum,*values)
            assert (dest/'0/validation_results.json').exists()==(c['phase']!='cold_prefix')
        if (root/'diagnosis.json').exists():support+=read(root/'diagnosis.json')['matches']
        count+=len(inventory);size+=sum(v['bytes'] for v in inventory.values());cards+=job['cards']
        results.append(dict(job=n,kernel_ref=report['kernel_ref'],version=report['version'],kernel_id=report['kernel_id'],
            cards=len(job['cards']),inventory_sha256=report['archive_inventory_sha256'],audit_sha256=sha(audit_path),
            receipt_sha256=sha(root/'phase1_receipt.json')))
    counts=Counter(c['phase'] for c in cards)
    result=dict(status='complete' if len(results)==8 else 'partial',jobs=results,
        verified_cold_prefix=counts['cold_prefix'],verified_full_matches=len(cards)-counts['cold_prefix'],
        planned_cold_prefix=12,planned_full_matches=20,archive_files=count,archive_bytes=size,
        max_seconds=maximum,peak_rss_bytes=rss,performance_samples_added=0,
        local_native_execution=False,cpp_internal_rng_captured=False,behavior_or_performance_experiments_started=0)
    if result['status']=='complete':
        assert (result['verified_cold_prefix'],result['verified_full_matches'])==(12,20)
        assert len(support)==10
        li={e['color'] for r in support for e in r['LI1_support_events'] if e['opponent']=='H4'}
        nr={e['color'] for r in support for e in r['NR1_support_events'] if e['opponent']=='BenchMark'}
        branch='LI1' if li>={'Red','Blue'} else 'NR1' if nr>={'Red','Blue'} else None
        last=SOURCE/'job08/recovered/files'
        root,=last.glob(spec['jobs'][7]['run_prefix']+'*')
        actual=read(root/'mechanical_support.json')
        assert actual['supported_branch']==branch and not actual['candidate_selected'] and not actual['behavior_implemented']
        result.update(mechanical_support=actual,LI1_support_events=sum(len(r['LI1_support_events']) for r in support),
            NR1_support_events=sum(len(r['NR1_support_events']) for r in support))
    (HERE/'summary.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='jobs'},ensure_ascii=False))


if __name__=='__main__':collect()
