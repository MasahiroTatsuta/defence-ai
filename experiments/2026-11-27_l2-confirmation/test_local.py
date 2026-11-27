"""手元の事前確認（Kaggle・seed消費なし）：
(1) verify.job_structure が全jobのカードを通し、欠け・seed違い・相手違い・腕違い・unit違いを拒否する。
(2) analyze.collect → analyze.auxiliary（仕組みの確認の値） → judge.judge_stage の流れが、合成の受理票と validation_results.json（一時dir）で動き、
    スコアの不一致・命中率の不一致・カードの重複を判定に通さない。"""
import copy,json,random,tempfile
from pathlib import Path
from common import HERE,read
from stage import PHASE,UNITS,JOBS
import make_plan,verify,analyze


def raises(fn,*a):
    try:fn(*a)
    except (AssertionError,KeyError,IndexError,ValueError):return True
    return False


def synthetic(jobs,root,effect=0.02,seed=7):
    rng=random.Random(seed);reports={}
    for job in jobs:
        out=Path(root)/job['id'];checks=[];probes=[]
        for card in job['cards']:
            own=card['color'];opp='Blue' if own=='Red' else 'Red'
            win=rng.random()<(0.65 if card['block']=='G' else 0.5)+(effect if card['variant']=='L2' else 0)
            launched={own:rng.randint(4,14),opp:rng.randint(4,14)};hits={own:rng.randint(0,3),opp:rng.randint(0,3)}
            if card['variant']=='L2':launched[own]=max(1,launched[own]-1)
            rates={k:hits[k]/launched[k] for k in (own,opp)};winner=own if win else opp;loser=opp if win else own
            sw=0.6+0.3*rates[winner]+0.1;scores={winner:sw,loser:1-sw}
            d=out/'matches'/card['card_id']/'0';d.mkdir(parents=True)
            (d/'validation_results.json').write_text(json.dumps(dict(details={'0':dict(scores=scores,diagnostics=dict(hit_counts=hits,launched_missiles=launched,hit_rates=rates,spent_time=(700. if card['unit']%3==0 else 500.)))})))
            checks.append(dict(status='passed',card=card,scores=scores,end_reason='ELIMINATION',max_action_seconds={'Red':.6,'Blue':.5},peak_rss_bytes=10**9))
            keys=('rows','striker','no_roles','own_mws','unknown_mws','no_incoming','other_assigned','beyond','engaged','retargeted','retargeted_from_no_target','turned','invalid','boundary','other',
                  'dual_extra','w1_records','held','held_under_own_MWS','escort_kept','striker_low_ammo_rows','w1_invalid','w1_boundary',
                  'n1_records','w2_records','w2_applied','w2_under_own_MWS','w2_escort_kept','w2_incoming_kept','w2_assigned_kept','w2_unknown_assignment','support_low_ammo_rows','w2_invalid','w2_boundary',
                  'assigned_rows','assigned_zero_ammo_rows',
                  'q1_records','q1_applied','q1_under_own_MWS','q1_assigned_applied','q1_opening_applied','q1_escort_kept','q1_fast_kept','q1_after_w2_hold','support_target_rows','q1_invalid','q1_boundary',
                  'l1_records','l1_applied','l1_same_turn','l1_guard_rows','l1_within_leash','l1_not_guard','l1_assigned_guard','l1_mws_guard','l1_no_armed','l1_guard_launch_rows','l1_guard_changes','l1_invalid','l1_boundary','l2_before_rows','l2_after_rows','l2_applied_before_switch')
            rules={k:0 for k in keys};l1=card['variant']=='L2'
            rules.update(rows=100,engaged=8,turned=6,dual_extra=3,w1_records=100,held=5,w2_records=100,w2_applied=17,q1_records=100,q1_applied=60,
                         l1_records=100 if l1 else 0,l1_applied=40 if l1 else 0,l1_guard_changes=2 if l1 else 0,assigned_rows=25,assigned_zero_ammo_rows=3 if l1 else 8)
            # 合成：unitが3の倍数の試合だけ630秒を越え、守りが働く（L2は差し替え30行・90秒で+30km、Q1は−30km）
            past=card['unit']%3==0
            rules.update(l1_applied=30 if l1 and past else 0,l2_active=past,l2_closing_km=(30.0 if l1 else -30.0) if past else None,
                         station_distances_t630=([20000,25000,90000] if l1 else [100000,110000]) if past else [])

            probes.append(dict(status='passed',rules=rules))
        reports[job['id']]=dict(status='all_raw_independently_verified',verified_matches=len(job['cards']),checks=checks,probes=probes,output_root=str(out),
                                pair_identity=dict(pairs_checked=12,pair_mismatch_before_switch=0,mismatched=[],switch_time_s=630.0))
    return reports


def main():
    ranges=read(HERE/'l2_seed_binding.json')['reserved_ranges'];jobs=make_plan.build_jobs(ranges)
    assert len(jobs)==JOBS and all(verify.job_structure(j) for j in jobs)
    j=jobs[min(7,JOBS-1)];bad=[]
    m=copy.deepcopy(j);m['cards'].pop();bad.append(m)
    m=copy.deepcopy(j);m['cards'][0]['seed']=m['seeds'][0]['u'];bad.append(m)
    m=copy.deepcopy(j);m['cards'][9]['opponent']='B26';bad.append(m)
    m=copy.deepcopy(j);m['cards'][3]['variant']='W1';bad.append(m)
    m=copy.deepcopy(j);m['cards'][13]['unit']=m['cards'][0]['unit'];bad.append(m)
    m=copy.deepcopy(j);m['seeds'][1]['u']=m['seeds'][0]['u'];bad.append(m)
    m=copy.deepcopy(j);m['index']=j['index']+1;bad.append(m)
    m=copy.deepcopy(j);m['cards'][1]['mode']='measured';bad.append(m)
    m=copy.deepcopy(j);m['cards'][10]['block']='G';bad.append(m)
    m=copy.deepcopy(j);m['phase']='native';bad.append(m)
    assert all(raises(verify.job_structure,x) for x in bad)
    plan=dict(jobs=jobs,matches=12*UNITS)
    with tempfile.TemporaryDirectory() as root:
        reports=synthetic(jobs,root);records,aux=analyze.collect(plan,reports)
        a=analyze.auxiliary(aux);mech=lambda x,mis=0:dict(x['mechanism_by_arm']['L2'],pair_mismatch_before_switch=mis)
        r=analyze.judge.judge_stage(records,PHASE,mech(a))
        L2n=8*UNITS;act=L2n//3
        assert r['units']==UNITS and r['mechanism_ok'] and a['mechanism_by_arm']['L2']==dict(active_games=act,rows_per_active_game=30.0,closing_games=act,closing_median_km=30.0,applied_before_switch=0),a['mechanism_by_arm']
        assert a['mechanism_by_arm']['Q1']['closing_median_km']==-30.0 and a['rule_totals']['Q1']['l1_applied']==0 and a['Q1_rows_per_match']=={'L2':60,'Q1':60}
        assert a['station_t630']['L2']['median_m']==25000 and a['station_t630']['Q1']['median_m']==105000 and a['W2_hold_rows_per_match']=={'L2':17,'Q1':17}
        assert a['assigned_zero_ammo_share']=={'L2':3/25,'Q1':8/25} and a['matches_past_switch']['L2']==act and a['H_pairs']['pairs']==2*UNITS
        low=copy.deepcopy(aux)
        for x in low:
            if x['card']['variant']=='L2' and x['rules']['l2_active']:x['rules']['l1_applied']=7
        b=analyze.auxiliary(low);assert not analyze.judge.judge_stage(records,PHASE,mech(b))['mechanism_rows_ok']
        far=copy.deepcopy(aux)
        for x in far:
            if x['card']['variant']=='L2' and x['rules']['l2_closing_km'] is not None:x['rules']['l2_closing_km']=5.0
        b=analyze.auxiliary(far);assert b['mechanism_by_arm']['L2']['closing_median_km']==5.0 and not analyze.judge.judge_stage(records,PHASE,mech(b))['mechanism_closing_ok']
        assert raises(analyze.judge.judge_stage,records,PHASE,mech(a,1))   # Gの組の切り替え前の食い違い → 判定しない
        early=copy.deepcopy(aux)
        next(x for x in early if x['card']['variant']=='L2')['rules']['l2_applied_before_switch']=1
        assert raises(analyze.judge.judge_stage,records,PHASE,mech(analyze.auxiliary(early)))
        broken=copy.deepcopy(reports);broken[jobs[0]['id']]['checks'][0]['scores']={'Red':0.5,'Blue':0.5}
        assert raises(analyze.collect,plan,broken)
        broken=copy.deepcopy(reports);c=broken[jobs[1]['id']]['checks'][2]['card'];p=Path(broken[jobs[1]['id']]['output_root'])/'matches'/c['card_id']/'0/validation_results.json'
        v=json.loads(p.read_text());g=v['details']['0']['diagnostics'];g['hit_rates'][c['color']]+=0.01;p.write_text(json.dumps(v))
        assert raises(analyze.collect,plan,reports)
        dup=copy.deepcopy(plan);dup['jobs'][1]=copy.deepcopy(dup['jobs'][0])
        assert raises(analyze.collect,dup,reports)
    print(dict(status='passed',phase=PHASE,jobs=len(jobs),structure_mutations_rejected=len(bad),synthetic_verdict=r['verdict'],synthetic_M=round(r['M']['mean'],4),synthetic_K=round(r['K_diagnostic']['mean'],4)))


if __name__=='__main__':main()
