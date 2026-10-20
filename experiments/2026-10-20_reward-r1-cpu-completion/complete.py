"""全5保存版・固定24カードの最終集約。モデル/ML/Rayは読まない。"""
import hashlib
import json
import os
from pathlib import Path
from datetime import datetime,timezone
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
read=lambda p:json.loads(p.read_text())
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def complete():
    original=read(ROOT/'experiments/2026-10-20_reward-r1-cpu-prepare/campaign.json')
    expected=[c for j in original['jobs'][:5] for g in j['blocks'] for c in g]
    rows=[];sources=[];cards=[];raw_count=raw_bytes=0
    for n in (1,2,3,4,5):
        name='2026-10-20_reward-r1-cpu-first' if n==1 else f'2026-10-20_reward-r1-cpu-rest-j{n:02d}'
        p=ROOT/'experiments'/name;w=read(p/'watch_state.json');r=read(p/'job01/recovery_report.json')
        assert w['status']=='complete' and not w['active_session'] and r['status']=='api_and_all_files_verified'
        for key in ('pid','sse_pid','response_watch_pid','caffeinate_pid'):
            try:os.kill(w[key],0)
            except ProcessLookupError:pass
            else:raise AssertionError('monitor still active: '+key)
        a=p/'job01/recovered';inv=read(a/'inventory.json')
        assert sha(a/'inventory.json')==r['archive_inventory_sha256']
        assert {str(x.relative_to(a)) for x in a.rglob('*') if x.is_file() and x!=a/'inventory.json'}==set(inv)
        for key,pin in inv.items():
            f=(a/key).resolve();assert f.is_relative_to(a.resolve())
            assert f.stat().st_size==pin['bytes'] and sha(f)==pin['sha256']
        raw_count+=len(inv);raw_bytes+=sum(v['bytes'] for v in inv.values())
        run,=(a/'files').glob(f'r1_cpu_smoke_{n:03d}_*')
        job=read(run/'job.json');timings=iter(r['timing'])
        assert job['blocks']==original['jobs'][n-1]['blocks']
        for b,g in enumerate(job['blocks'],1):
            block=read(run/f'run/block_{b:03d}.json')
            assert block['same_cpu'] and block['initial_state_rng_equal'] and block['cards']==g
            for c,result in zip(g,block['matches']):
                d=run/'run/matches'/c['card_id'];m=read(d/'metrics.json');t=next(timings)
                assert m['completed'] and m['failure'] is None and len(m['cpu_affinity'])==4 and not m['model_warmup']
                assert t==read(d/'timing_gate.json') and t['status']=='passed' and not t['legacy_upper_used_for_acceptance']
                cards.append(c)
                rows.append(dict(card=c,score=result['checked']['scores'][c['color']],wall_seconds=read(d/'wall.json')['seconds'],
                    peak_rss_gib=m['peak_rss_bytes']/1024**3,
                    official_max_seconds=max(x['official_max_seconds'] for x in t['teams'].values()),
                    factory_plus_first_max_seconds=max(x['cold_first_seconds'] for x in t['teams'].values())))
        sources.append(dict(kernel_ref=r['kernel_ref'],version=1,matches=r['verified_matches'],raw_files=len(inv),raw_bytes=sum(v['bytes'] for v in inv.values()),native_output_bytes=sum(v['bytes'] for k,v in inv.items() if k.startswith('files/')),inventory_sha256=r['archive_inventory_sha256']))
    assert cards==expected and len({c['card_id'] for c in cards})==24
    assert {(c['variant'],c['opponent'],c['color']) for c in cards}=={(v,o,s) for v in ('C0','R0','R1') for o in ('H4','C0','A25','B26') for s in ('Red','Blue')}
    result=dict(status='all_24_cpu_smoke_matches_recovered_and_verified',completed_utc=datetime.now(timezone.utc).isoformat(),verified_matches=24,new_matches=21,errors=0,raw_files=raw_count,raw_bytes=raw_bytes,
        max_official_seconds=max(x['official_max_seconds'] for x in rows),max_factory_plus_first_seconds=max(x['factory_plus_first_max_seconds'] for x in rows),max_rss_gib=max(x['peak_rss_gib'] for x in rows),
        match_wall_seconds=sum(x['wall_seconds'] for x in rows),active_monitors=0,awaiting_recovery=0,performance_samples_added=0,performance_started=False,submitted=False,
        initial_physics_and_public_rng_equal_per_triple=True,cpp_rng_internal_state_captured=False,sources=sources,matches=rows)
    (HERE/'completion.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('sources','matches')},ensure_ascii=False,indent=2))

if __name__=='__main__':complete()
