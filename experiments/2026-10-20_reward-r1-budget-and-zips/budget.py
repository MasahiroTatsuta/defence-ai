"""固定1770カードを変更せず、24疎通の時間/原票bytesから資源を試算する。"""
from collections import Counter
from datetime import datetime
import hashlib
import heapq
import json
import math
from pathlib import Path
import shutil
HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PREP=ROOT/'experiments/2026-10-20_reward-r1-cpu-prepare'
CPU=ROOT/'experiments/2026-10-20_reward-r1-cpu-completion'
read=lambda p:json.loads(p.read_bytes())


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for part in iter(lambda:f.read(1024*1024),b''):h.update(part)
    return h.hexdigest()


def batches(original_jobs,groups_per_job):
    phases=[]
    for phase in ('exploration_primary','exploration_extra','confirmation_primary','confirmation_extra'):
        groups=[g for j in original_jobs if j['phase']==phase for g in j['blocks']]
        schedule=[[groups[0]]]+[groups[k:k+groups_per_job] for k in range(1,len(groups),groups_per_job)]
        assert [c for job in schedule for group in job for c in group]==[c for group in groups for c in group]
        phases.append(dict(phase=phase,stage_prerequisites=next(j['stage_prerequisites'] for j in original_jobs if j['phase']==phase),jobs=schedule))
    return phases


def makespan(durations,parallel=5):
    # 各phaseの最初の3者を全回収後に後続を解放。2phaseは直列。
    assert parallel<=5 and durations
    slots=[0.]*parallel;heapq.heapify(slots)
    for seconds in durations[1:]:heapq.heappush(slots,heapq.heappop(slots)+seconds)
    return durations[0]+max(slots)


def main():
    spec=read(PREP/'campaign.json');build=read(PREP/'build_manifest.json');complete=read(CPU/'completion.json')
    assert sha(PREP/'campaign.json')==build['campaign_sha256'] and complete['verified_matches']==24 and complete['errors']==0
    assert sha(ROOT/'experiments/2026-10-19_seminar-gap-review/cards.csv')=='595255775e21a357d35dcbdd0a05421ac3c9dbdbadea666cf31cbd58360f170a'
    # 失敗/中断も含めR1関連の既回収原票を保守的に全て算入。別archiveの同一bytesも残す。
    prior=[]
    for directory in sorted((ROOT/'experiments').glob('*reward*')):
        for path in sorted(directory.glob('job*/recovered/inventory.json')):
            entries=read(path)
            for name,pin in entries.items():
                f=(path.parent/name).resolve()
                assert f.is_relative_to(path.parent.resolve()) and f.stat().st_size==pin['bytes'] and sha(f)==pin['sha256']
            prior.append(dict(path=str(path.relative_to(ROOT)),inventory_sha256=sha(path),raw_files=len(entries),
                retained_bytes=sum(v['bytes'] for v in entries.values())+path.stat().st_size))
    known={};job_overhead=[];time_overhead=[];leases=[];sources=[]
    for n in (1,2,3,4,5):
        directory='2026-10-20_reward-r1-cpu-first' if n==1 else f'2026-10-20_reward-r1-cpu-rest-j{n:02d}'
        p=ROOT/'experiments'/directory;archive=p/'job01/recovered';inventory=read(archive/'inventory.json')
        source=complete['sources'][n-1];assert sha(archive/'inventory.json')==source['inventory_sha256']
        run,=(archive/'files').glob('r1_cpu_smoke_*');job=read(run/'job.json')
        match_total=0;wall_total=0
        for g in job['blocks']:
            for card in g:
                folder=run/'run/matches'/card['card_id'];wall=read(folder/'wall.json')['seconds']
                prefix=str(folder.relative_to(archive))+'/'
                size=sum(v['bytes'] for k,v in inventory.items() if k.startswith(prefix))
                known[(card['variant'],card['opponent'],card['color'])]=dict(seconds=wall,bytes=size)
                match_total+=size;wall_total+=wall
        raw_bytes=sum(v['bytes'] for v in inventory.values())
        overhead=raw_bytes-match_total+ (archive/'inventory.json').stat().st_size
        job_overhead.append(overhead)
        started=datetime.fromisoformat((p/'job01/post_once.lock').read_text().strip())
        ended=datetime.fromisoformat(read(p/'watch_state.json')['finished_utc'])
        overhead_seconds=(ended-started).total_seconds()-wall_total
        time_overhead.append(overhead_seconds)
        sources.append(dict(kernel_ref=source['kernel_ref'],match_seconds=wall_total,match_bytes=match_total,
            fixed_and_api_bytes=overhead,post_to_recovery_overhead_seconds=overhead_seconds))
        count=sum(map(len,job['blocks']));planned=next(j['output_lease_bytes'] for j in spec['jobs'][5:] if sum(map(len,j['blocks']))==count)
        leases.append(dict(kernel_ref=source['kernel_ref'],matches=count,native_bytes=source['native_output_bytes'],old_performance_lease_bytes=planned,exceeds=source['native_output_bytes']>planned))
    assert len(known)==24
    worst=dict(seconds=max(v['seconds'] for v in known.values()),bytes=max(v['bytes'] for v in known.values()))
    fixed_bytes=math.ceil(max(job_overhead));fixed_seconds=math.ceil(max(time_overhead))
    retained=sum(x['retained_bytes'] for x in prior)
    packages=read(HERE/'packages.json');zip_bytes=sum(x['zip_bytes'] for x in packages.values())
    # 将来の実ZIP14戦と無応答/失敗原票に各128MiBを試算予約。実測済みとはしない。
    future_zip_reserve=128*1024**2;retry_reserve=128*1024**2
    base=retained+zip_bytes+future_zip_reserve+retry_reserve
    proposals=[]
    for label,count,reference_c0 in [('current_6',2,False),('proposed_12',4,False),('proposed_12_reference_c0',4,True)]:
        schedule=batches(spec['jobs'][5:],count);scenarios=[]
        for factor in (1.,1.25,1.5):
            phase_rows=[];total_bytes=base
            for phase in schedule:
                durations=[];size=0;cards=unknown=0
                for job in phase['jobs']:
                    elapsed=fixed_seconds;bytes_=fixed_bytes-(spec['l50_zip_bytes'] if reference_c0 else 0)
                    for group in job:
                        for card in group:
                            key=(card['variant'],card['opponent'],card['color']);value=known.get(key,worst)
                            cards+=1;unknown+=key not in known
                            elapsed+=value['seconds']*factor;bytes_+=math.ceil(value['bytes']*factor)
                    durations.append(elapsed);size+=bytes_
                phase_rows.append(dict(phase=phase['phase'],cards=cards,jobs=len(durations),unmeasured_benchmark_cards=unknown,
                    makespan_hours=makespan(durations)/3600,projected_output_bytes=size))
                total_bytes+=size
            hours={stage:sum(x['makespan_hours'] for x in phase_rows if x['phase'].startswith(stage)) for stage in ('exploration','confirmation')}
            scenarios.append(dict(match_time_and_bytes_multiplier=factor,phases=phase_rows,stage_hours=hours,
                projected_total_retained_bytes=total_bytes,projected_total_gib=total_bytes/1024**3,
                time_within_caps=hours['exploration']<=24 and hours['confirmation']<=48,
                output_within_cap=total_bytes<=spec['output_cap_bytes']))
        hard=[]
        for phase in schedule:
            hard.append(dict(phase=phase['phase'],hours=makespan([fixed_seconds+sum(map(len,j))*1800 for j in phase['jobs']])/3600))
        proposals.append(dict(name=label,max_matches_per_job=count*3,first_triple_api_gate_preserved=True,
            jobs=sum(len(p['jobs']) for p in schedule),reference_existing_c0_zip=reference_c0,
            max_notebook_reserved_seconds=count*3*1800+2700+300+600,
            individual_notebook_8h_reservation_fits=count*3*1800+2700+300+600<=28800,scenarios=scenarios,
            outer_match_timeout_scenario_stage_hours={stage:sum(x['hours'] for x in hard if x['phase'].startswith(stage)) for stage in ('exploration','confirmation')}))
        if label=='proposed_12':
            # あくまで再配置案。実行入口/旧campaign/Notebookは変更しない。
            payload=dict(status='proposal_only_not_released',max_parallel=5,phases=schedule,performance_started=False)
            (HERE/'batch12_proposal.json').write_text(json.dumps(payload,ensure_ascii=False,indent=2)+'\n')
    report=dict(status='no_go_current_plan',performance_released=False,performance_started=False,
        source_cpu_completion_sha256=sha(CPU/'completion.json'),source_campaign_sha256=sha(PREP/'campaign.json'),
        local_only=True,local_model_loads=0,api_posts=0,
        fixed_caps=dict(exploration_hours=24,confirmation_hours=48,max_parallel=5,output_bytes=spec['output_cap_bytes'],free_space_bytes=10*1024**3,action_seconds=3,memory_gib=7.5,outer_match_seconds=1800),
        local_free_bytes=shutil.disk_usage(ROOT).free,known_prior_retained_bytes=retained,prior_sources=prior,
        zip_artifact_bytes=zip_bytes,desktop_duplicate_bytes=zip_bytes,
        assumed_future_zip_evidence_reserve_bytes=future_zip_reserve,assumed_retry_evidence_reserve_bytes=retry_reserve,
        observed_sources=sources,observed_max_job_overhead_seconds=fixed_seconds,observed_max_job_fixed_and_api_bytes=fixed_bytes,
        benchmark_measured=False,benchmark_proxy=worst,
        assumptions=['各opponent/color/variantで1seedのみ。別seedの分布/最大値を推定できない',
            'BM90戦は未実測。シナリオでは全24戦の最大時間/最大bytesで代用し実測と区別',
            '既回収D0/GPU/CPU成功失敗を含む全R1関連archiveを保守的に5GiBへ算入',
            '準備/待機/検査/回収を含む実測最大の固定時間とAPI等固定bytesを各jobへ算入',
            '各phase初回3者の全回収後に最大5並列、primary→extraのゲートを直列に保持',
            '125/150%は感度シナリオで信頼上限ではない。将来の待機/再試行は保証できない',
            '12戦案は未実装・native未検証。8h内の個別job外側予約可能性だけ確認',
            'reference_c0案は既存InputのC0 ZIPを/tmpで検証・展開し、出力にはSHA参照だけ保存する仮定。既存原本は削除しない',
            '性能1770戦の全段階を通過した場合の最大計画を試算し、得点による件数削減はしない',
            '最大5並列の枠を確保できるという試算。現在の利用枠・将来の待機時間は未確認'],
        observed_lease_checks=leases,proposals=proposals,
        blockers=['実測3戦および一部6戦の全出力が既定lease超過',
            'BM未実測で容量/時間成立を認定できない',
            '現行案は将来ZIP検査/再試行の各128MiB予約を含む容量試算が5GiB超過',
            '代替案の実装・nativeでの挙動/全回収/参照SHA検証と、BMの資源実測が必要'])
    (HERE/'budget_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print('retained prior',retained,'bytes /',len(prior),'archives; fixed job',fixed_seconds,'s',fixed_bytes,'bytes')
    for x in proposals:
        print(x['name'],x['jobs'],'jobs')
        for s in x['scenarios']:print(s['match_time_and_bytes_multiplier'],s['stage_hours'],round(s['projected_total_gib'],3),'GiB',s['time_within_caps'],s['output_within_cap'])
    print(report['status'],'BM measured:',report['benchmark_measured'])

if __name__=='__main__':main()
