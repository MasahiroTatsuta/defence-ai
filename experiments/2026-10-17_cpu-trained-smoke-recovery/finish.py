"""CPU18戦の全回収を束ね、最新APIと全原票から完了記録を作る。stdlibのみ。"""
from datetime import datetime,timezone
import ast,csv,hashlib,json,os,shutil,socket,sys,urllib.parse
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
RUNTIME=ROOT/'experiments/2026-10-17_cpu-trained-smoke-retry1'
sys.path[:0]=[str(RUNTIME),str(ROOT/'kaggle_nb')]
from pool_data import read,save,sha,blocks
from audit import audit_job
from audit_failed import audit_failed
from launch import current
from fetch_kernel import API,get,token,fetch_files

def main():
    watch=read(RUNTIME/'watch_state.json');spec=read(RUNTIME/'campaign.json')
    if watch['status'] not in ('complete','failed') or watch['active_jobs'] or set(watch['completed_jobs']+watch['failed_jobs'])!={1,2,3,4}:raise ValueError('not all four CPU jobs terminal/recovered')
    matches=[];api=[];raw_count=raw_bytes=outputs=0;qualified=0;unstarted=[];violations=[]
    for number in (1,2,3,4):
        dest=RUNTIME/f'job{number:02d}';archive=dest/'recovered'
        if number in watch['completed_jobs']:
            saved=read(dest/'audit.json');audit=audit_job(number)
            if saved!=audit:raise ValueError('independent raw audit changed')
            report=read(dest/'recovery_report.json')
        else:
            audit=audit_failed(number);report=audit
            unstarted+=audit['unstarted_cards'];violations+=audit['timing_violations']
        qualified+=audit['verified_matches'];matches+=audit['matches']
        actual=current(number)
        expected_status='error' if number in watch['failed_jobs'] else 'complete'
        if actual['status']!=expected_status:raise ValueError('live saved CPU version status changed')
        slug=report['kernel_ref'].split('/')[1]
        items,log=fetch_files('masahirotatsuta',slug,token())
        safe=[{k:v for k,v in item.items() if k not in ('url','urlNullable')} for item in items]
        if safe!=read(archive/'output-list.json'):raise ValueError('live output listing changed')
        if hashlib.sha256((log or '[]').encode()).hexdigest()!=sha(archive/'kernel-log.json'):raise ValueError('live execution log changed')
        api.append(dict(job=number,kernel_ref=report['kernel_ref'],version=1,kernel_id=report['kernel_id'],status=expected_status,
            output_files=len(items),archive_inventory_sha256=report['archive_inventory_sha256']))
        inventory=read(archive/'inventory.json');raw_count+=len(inventory);raw_bytes+=sum(i['bytes'] for i in inventory.values());outputs+=len(items)
    expected=[c for group in blocks(ROOT/'experiments/2026-10-16_pool-and-training-plan/cards.csv','T1','trained_weight_diagnostic') for c in group]
    done_cards=[m['card'] for m in matches]
    if len({c['card_id'] for c in done_cards+unstarted})!=18 or {c['card_id'] for c in done_cards+unstarted}!={c['card_id'] for c in expected}:raise ValueError('fixed eighteen card accounting failed')
    canonical={c['card_id']:c for c in expected}
    if any(canonical[c['card_id']]!=c for c in done_cards+unstarted):raise ValueError('card conditions changed')
    for f in ('A','B'):
        item=spec['cpu_binding']['trained'][f]
        if item['checkpoint']['sha256']!=read(ROOT/'experiments/2026-10-17_gpu-main-recovery/weights_manifest.json')[f]['sha256']:raise ValueError('selected GPU weight changed')
    # 271の失敗/部分C0は除外のまま。実累計の費用は消さない。
    old=read(ROOT/'experiments/2026-10-17_cpu-trained-smoke/failure_audit.json')
    if old['status']!='failed_fully_recovered' or old['completed_partial_matches']!=1:raise ValueError('lost prior failed attempt')
    free=shutil.disk_usage(ROOT).free
    if free<10*1024**3:raise ValueError('local reserve below 10GiB')
    result=dict(status='stopped_not_evaluable' if violations else 'complete',active_session=False,finished_utc=datetime.now(timezone.utc).isoformat(),
        requested_matches=18,completed_matches=len(matches),verified_matches=qualified,unstarted_cards=unstarted,
        timing_violations=violations,battle_program_errors=0,failed_notebooks=watch['failed_jobs'],performance_samples_added=0,smoke_seed=26101801,
        max_team_action_seconds=max(m['max_seconds'] for m in matches),
        max_conservative_seconds=max(m['max_conservative_seconds'] for m in matches),
        peak_rss_bytes=max(m['rss_bytes'] for m in matches),nn_calls=sum(m['nn_calls'] for m in matches),
        cold_model_loads=sum(sum(m['cold_loads'].values()) for m in matches),
        api_output_files=outputs,raw_files_excluding_inventory=raw_count,raw_bytes_excluding_inventory=raw_bytes,
        raw_inventory_files=4,raw_inventory_bytes=sum((RUNTIME/f'job{n:02d}/recovered/inventory.json').stat().st_size for n in (1,2,3,4)),
        failed_prior_attempts=1,failed_prior_battle_actions=0,prior_partial_complete_matches=1,
        all_diagnostic_completions_including_prior_partial=len(matches)+1,local_free_bytes=free,
        selected_weights={a:spec['cpu_binding']['trained'][a]['checkpoint'] for a in ('A','B')},
        cpu_binding_sha256=spec['cpu_binding']['binding_sha256'],fresh_api_verified=api,submissions_changed=False,
        next_stage='timing cause diagnostic prepared, unlaunched; three BenchMark Red cards unstarted; 270 exploration not launched',local_native_model_loads=0)
    save(HERE/'completion.json',result)
    rows=[dict(card_id=m['card']['card_id'],variant=m['card']['variant'],opponent=m['card']['opponent'],color=m['card']['color'],seed=m['card']['seed'],
        own_score=m['scores'][m['card']['color']],win=m['win'],loss=m['loss'],draw=m['draw'],max_team_seconds=m['max_seconds'],
        max_conservative_seconds=m['max_conservative_seconds'],rss_bytes=m['rss_bytes'],cold_loads=sum(m['cold_loads'].values()),nn_calls=m['nn_calls']) for m in matches]
    with (HERE/'matches.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
    save(HERE/'source_manifest.json',{str(p.relative_to(ROOT)):sha(p) for p in [RUNTIME/'campaign.json',RUNTIME/'cpu_binding.json',RUNTIME/'verification.json',HERE/'finish.py',ROOT/'experiments/2026-10-17_public-batch-2100/audit.json']})
    print(json.dumps({k:v for k,v in result.items() if k not in ('selected_weights','fresh_api_verified')},ensure_ascii=False,indent=2))
if __name__=='__main__':socket.setdefaulttimeout(45);main()
