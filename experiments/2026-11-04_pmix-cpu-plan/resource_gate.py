"""30件の全原票回収後、得点を使わず全780件/最終ZIPの容量・時計を再予約。"""
import copy,heapq,math,sys
from datetime import datetime
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp
MIB=1024**2

def size(p):return sum(f.stat().st_size for f in Path(p).rglob('*') if f.is_file() and '__pycache__' not in f.parts)
def makespan(values):
    first=values[0];lanes=[0.]*3
    for v in values[1:]:heapq.heappush(lanes,heapq.heappop(lanes)+v)
    return first+max(lanes)

def gate(resource_root,publication):
    root=Path(resource_root);spec=read(root/'campaign.json');state=read(root/'state.json');assert spec['phase']=='resource' and state['status']=='resource_passed' and not state['active_attempts']
    bounds=copy.deepcopy(read(ROOT/'experiments/2026-10-24_rcap-performance-exploration/case_resource_bounds.json'));observed=[];fixeds=[];fixed_times=[]
    for job in spec['jobs']:
        item=state['jobs'][job['id']];attempt=root/item['accepted_attempt'];report=read(attempt/'job01/recovery_report.json');assert report['status']=='api_and_all_files_verified' and report['performance_samples_added']==0 and sha(attempt/'job01/recovery_report.json')==item['accepted_report_sha256']
        raw=Path(report['run_root']);case_seconds=0;assert sha(attempt/'job01/recovered/inventory.json')==report['archive_inventory_sha256'];case_sum=0
        for card in job['cards']:
            folder=raw/card['card_id'];actual=size(folder);seconds=read(folder/'parent_wall.json')['seconds'];key=card['opponent']+':'+card['color'];case_sum+=actual;case_seconds+=seconds
            bounds[key]['case_bound_bytes']=max(bounds[key]['case_bound_bytes'],math.ceil(actual*1.5));bounds[key]['case_bound_seconds']=max(bounds[key]['case_bound_seconds'],seconds*1.5)
            observed.append(dict(card_id=card['card_id'],opponent=card['opponent'],color=card['color'],variant=card['variant'],case_bytes=actual,parent_seconds=seconds))
        fixeds.append(size(attempt)-case_sum)
        whole=(datetime.fromisoformat(read(attempt/'watch_state.json')['finished_utc'])-datetime.fromisoformat((attempt/'job01/post_once.lock').read_text().strip())).total_seconds()
        fixed_times.append(max(0,whole-case_seconds))
    assert len(observed)==30 and {(r['opponent'],r['color'],r['variant']) for r in observed}=={(o,c,a) for o in ('H4','C0','A25','B26','BenchMark') for c in ('Red','Blue') for a in ('R0','Ctrain','Pmix')}
    fixed=max(8*MIB,math.ceil(max(fixeds)*1.5)+2*MIB);fixed_seconds=max(900,math.ceil(max(fixed_times)*1.5)+60);jobs=read(HERE/'jobs.json');forecasts={}
    for phase in ('exploration','confirmation'):
        bystage=[];amount=0
        for stage in ('main','guard'):
            js=[j for j in jobs if j['phase']==phase and j['stage']==stage];times=[]
            for j in js:
                amount+=fixed+sum(bounds[c['opponent']+':'+c['color']]['case_bound_bytes'] for c in j['cards']);times.append(fixed_seconds+sum(bounds[c['opponent']+':'+c['color']]['case_bound_seconds'] for c in j['cards']))
            bystage.append(makespan(times))
        forecasts[phase]=dict(bytes=amount,hours=sum(bystage)/3600)
    pub=read(publication);full=read(pub['full_budget_file']);comps=copy.deepcopy(full['components'])
    for phase,key in [('exploration','cpu_exploration_three_arms'),('confirmation','cpu_independent_confirmation_three_arms')]:comps[key]=max(comps[key],forecasts[phase]['bytes'])
    total=sum(comps.values());fits=all(x['case_bound_seconds']<=1800 for x in bounds.values()) and total<=16*1024**3 and forecasts['exploration']['hours']<=30 and forecasts['confirmation']['hours']<=60
    result=dict(status='passed' if fits else 'not_passed',at=stamp(),verified_resource_matches=30,bounds=bounds,fixed_per_job_bound_bytes=fixed,fixed_per_job_bound_seconds=fixed_seconds,measured_job_nonmatch_seconds=fixed_times,observed=observed,forecasts=forecasts,total_reserved_bytes=total,components=comps,cap_bytes=16*1024**3,diagnostic_scores_used_for_gate=False,resource_raw_retained_at_full_reserved_cap=True,limits_unchanged=True)
    save(HERE/'resource_gate.json',result);return result

if __name__=='__main__':print(gate(sys.argv[1],sys.argv[2]))
