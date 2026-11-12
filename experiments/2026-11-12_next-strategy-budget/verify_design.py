"""設計生成器をimportせず、原票・予約量・期限・seed個数を独立再計算。"""
import csv
import hashlib
import heapq
import json
import math
import statistics
from collections import Counter
from datetime import datetime, timedelta
from decimal import Decimal, localcontext
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
MIB=1048576


def read(p): return json.loads(p.read_bytes())
def digest(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        for chunk in iter(lambda:f.read(1048576),b''):h.update(chunk)
    return h.hexdigest()


def main():
    pins=read(HERE/'source_pins.json')
    for name,pin in pins.items():assert digest(ROOT/name)==pin,name
    rows=list(csv.DictReader((HERE/'existing_cases.csv').open()))
    assert len(rows)==160 and len({r['card_id'] for r in rows})==160
    grouped={}; scoremap={}
    for row in rows:
        raw=ROOT/row['raw_path'];assert digest(raw)==row['raw_sha256']
        data=json.loads(raw.read_bytes(),parse_float=Decimal); own=data['own'];d=data['details']['0'];diag=d['diagnostics']
        assert own==row['color'] and d['error'] is False and Decimal(row['score'])==d['scores'][own]
        result='Win' if data['win'] else ('Lose' if data['loss'] else 'Draw')
        assert result==row['result'] and d['endReason']==row['end_reason']
        assert Decimal(row['own_alive'])==d['numAlives'][own]
        assert int(row['own_shots'])==diag['launched_missiles'][own] and int(row['own_hits'])==diag['hit_counts'][own]
        sign=Decimal(data['win']-data['loss'])
        rate=diag['winner_hit_rate'];bonus=diag['time_bonus']
        terms=(sign/10,sign*Decimal('.3')*rate,sign*bonus)
        assert abs(Decimal('.5')+sum(terms)-d['scores'][own])<Decimal('1e-13')
        for k,v in zip(('outcome_part','accuracy_part','time_part'),terms):assert abs(Decimal(row[k])-v)<Decimal('1e-13')
        grouped.setdefault(row['opponent']+'/'+row['variant'],[]).append(row)
        scoremap[int(row['seed']),row['opponent'],own,row['variant']]=d['scores'][own]
    diagnosis=read(HERE/'existing_case_diagnosis.json')
    for k,rs in grouped.items():
        g=diagnosis['groups'][k];assert len(rs)==g['n']==40
        assert Counter(r['result'] for r in rs)==g['results']
        assert sum(r['result']=='Lose' and float(r['own_alive'])>=3 for r in rs)==g['losses_at_least_3_alive']
        for field,value in g['mean'].items():assert math.isclose(statistics.mean(float(r[field]) for r in rs),value,abs_tol=1e-13)
    paired={}
    with localcontext() as ctx:
        ctx.prec=60
        for op in ('B26','A25'):
            seeds=sorted({k[0] for k in scoremap if k[1]==op});assert len(seeds)==20
            ds=[sum(scoremap[s,op,c,'SwitchResidual']-scoremap[s,op,c,'R0'] for c in ('Red','Blue'))/2 for s in seeds]
            mean=sum(ds)/20;se=(sum((d-mean)**2 for d in ds)/19/20).sqrt()
            stored=read(ROOT/'experiments/2026-11-12_half-performance/exploration_gate.json')['contrasts'][op]
            assert abs(mean-Decimal(str(stored['mean'])))<Decimal('1e-13') and abs(se-Decimal(str(stored['se'])))<Decimal('1e-13')
            paired[op]=dict(n=20,mean=str(mean),se=str(se))
    carry=read(HERE/'carry_inventory.json')
    for name,pin in carry.items():
        path=Path(name) if name.startswith('/') else ROOT/name
        assert path.stat().st_size==pin['bytes'] and digest(path)==pin['sha256'],name
    realloc=read(HERE/'retention_reallocation_proposal.json')
    assert digest(HERE/'carry_inventory.json')==realloc['carry_inventory_sha256']
    for scope in realloc['scopes']:
        root=ROOT/'experiments'/scope['study']
        actual={str(p.relative_to(ROOT)) for p in root.rglob('*') if p.is_file()}
        if scope['study'].endswith('half-performance'):
            actual|={'submissions/learnerr0_v120_20261112_ready.zip',str(Path.home()/'Desktop/learnerr0_v120_20261112_ready.zip')}
        selected={k for k in carry if k.startswith(str(root.relative_to(ROOT))+'/')}
        if scope['study'].endswith('half-performance'):
            selected|={k for k in carry if k.endswith('/learnerr0_v120_20261112_ready.zip')}
        assert actual==selected and len(selected)==scope['files']
        assert sum(carry[k]['bytes'] for k in selected)==scope['actual_bytes']<scope['proposed_kept_bytes']
    budget=read(HERE/'next_budget.json');n=budget['N1_single_residual_2h'];active=read(HERE/'analysis_budget.json')
    expected_allocations={'diagnostic_saved_replay':64,'zero_Source_CPU_contract':16,'zero_native12':12*2+6,
        'GPU_normal_smoke_and_main':128,'GPU_verification_retry':64,'CPU_real_loss_contract':8,
        'trained_Source_CPU_contract':16,'trained_native12':12*2+6,'resource20':20*2+4,
        'exploration160':160*2+21,'confirmation360':360*2+46,'actual_ZIP7':7*2+2,
        'exports_review':32,'metadata_seed_audit':32,'CPU_retry_one_largest_job':8*2+1}
    assert expected_allocations==n['allocations_MiB']
    total_new=sum(expected_allocations.values())*MIB
    released=sum(x['old_reserved_bytes']-x['proposed_kept_bytes'] for x in realloc['scopes'])
    assert released==1671*MIB==realloc['released_bytes']
    total=active['global_reserved_bytes']-released+total_new
    assert total==n['global_retention_bytes']==realloc['proposed_global_reserved_bytes']<16*1024**3
    assert n['new_parameters']==(279*32+32)+(32*31+31)+2*((279*32+32)+(32+1))
    assert n['CPU_jobs_normal']==1+1+6+1+1+6+4+21+46+2==89
    assert n['CPU_normal_matches']==12+12+20+160+360+7==571
    assert n['GPU_additional_seconds']==2400+10200+1800==14400
    used=Decimal(budget['GPU_used_seconds']);assert used+14400==Decimal(n['GPU_upper_seconds'])>79200
    assert used+14400<90000 and used+5100<79200
    wall=sum(Decimal(v)*3600 for v in n['phase_wall_hours'].values())
    assert wall==Decimal(n['total_wall_seconds'])==276000
    deadline=datetime.fromisoformat(budget['deadline_utc']);start=datetime.fromisoformat(budget['at'])
    assert start+timedelta(seconds=float(wall))==datetime.fromisoformat(n['not_authorized_earliest_completion_if_started_at_design'])
    assert deadline-timedelta(seconds=float(wall))==datetime.fromisoformat(n['latest_start_for_current_deadline'])
    assert wall>Decimal(budget['remaining_seconds_at_design'])
    assert budget['execution_released'] is False and n['launch_ready'] is False and budget['reallocation_activated'] is False
    seed=read(HERE/'seed_proposal.json');unique={seed['initialization']}
    for key in ('smoke','main','zero_native','trained_native','resource','exploration','confirmation','actual_ZIP'):
        begin,end=seed[key];values=set(range(begin,end+1));assert not unique&values;unique|=values
    assert len(unique)==seed['values']==2143
    ref=read(HERE/'resource_reference.json')
    for phase in ('exploration','confirmation'):
        jobs=[p for p in ref['job_predictions'] if p['job_id'].startswith(phase+'_')]
        first=jobs[0]['seconds'];queue=[first,first,first];heapq.heapify(queue)
        for job in jobs[1:]:
            ready=heapq.heappop(queue)
            heapq.heappush(queue,ready+job['seconds'])
        assert math.isclose(max(queue),ref['estimates'][phase]['wall_seconds'],abs_tol=1e-8)
        assert math.ceil(max(queue)/3600)==int(n['phase_wall_hours'][phase+('160' if phase=='exploration' else '360')])
    proof=dict(status='independent_originals_statistics_budget_and_deadline_passed',source_files=len(pins),retained_files=len(carry),
        raw_comparison_cases=160,paired_Decimal=paired,N1_retention_bytes=total,N1_new_GPU_seconds=14400,
        N1_wall_seconds=int(wall),N1_current_GPU_cap_pass=False,N1_current_deadline_pass=False,
        D0_current_caps_fit=True,seed_proposed_count=len(unique),global_seed_collision_audit_performed=False,
        verification_did_not_release_execution=True)
    (HERE/'independent_check.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(proof,ensure_ascii=False))


if __name__=='__main__':main()
