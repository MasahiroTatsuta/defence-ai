"""手元の事前確認（Kaggle・seed消費なし）：
(1) verify.job_structure が全jobのカードを通し、欠け・seed違い・相手違い・腕違い・unit違いを拒否する。
(2) analyze.collect → analyze.auxiliary（S3の高度保持の差し替え行/試合・180秒以降の突破役の高度の中央値） → judge.judge_stage の流れが、合成の受理票と validation_results.json（一時dir）で動き、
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
            win=rng.random()<(0.65 if card['block']=='G' else 0.5)+(effect if card['variant']=='S3' else 0)
            launched={own:rng.randint(4,14),opp:rng.randint(4,14)};hits={own:rng.randint(0,3),opp:rng.randint(0,3)}
            if card['variant']=='S3':launched[own]=max(1,launched[own]-1)
            rates={k:hits[k]/launched[k] for k in (own,opp)};winner=own if win else opp;loser=opp if win else own
            sw=0.6+0.3*rates[winner]+0.1;scores={winner:sw,loser:1-sw}
            d=out/'matches'/card['card_id']/'0';d.mkdir(parents=True)
            (d/'validation_results.json').write_text(json.dumps(dict(details={'0':dict(scores=scores,diagnostics=dict(hit_counts=hits,launched_missiles=launched,hit_rates=rates,spent_time=500.))})))
            checks.append(dict(status='passed',card=card,scores=scores,end_reason='ELIMINATION',max_action_seconds={'Red':.6,'Blue':.5},peak_rss_bytes=10**9))
            keys=('rows','engaged','dual_extra','held','w2_applied','q1_applied','l1_applied','l1_records','l1_invalid','l2_applied_before_switch',
                  'e1_records','e1_applied','e1_invalid','e1_striker_applied','e1_high_limit_rows','e1_kept_beyond_40km','e1_striker_kept_beyond_40km',
                  'q2_records','q2_applied','q2_invalid',
                  's3_records','s3_applied','s3_changed','s3_eligible_rows','s3_applied_after_180s','s3_invalid','s3_boundary')
            rules={k:0 for k in keys};e=card['variant']=='S3'
            rules.update(rows=100,engaged=8,dual_extra=3,held=5,w2_applied=17,q1_applied=60,l1_applied=4,l1_records=100,e1_records=100,e1_applied=70 if not e else 50,
                         e1_kept_beyond_40km=6 if e else 0,q2_records=100,q2_applied=20,s3_records=100 if e else 0,s3_applied=60 if e else 0,s3_eligible_rows=60,
                         s3_applied_after_180s=40 if e else 0,s3_applied_altitudes_after_180s=[11800.+i for i in range(40)] if e else [],
                         striker_eligible_altitude_median_after_180s=11819.5 if e else 2235.)
            probes.append(dict(status='passed',rules=rules))
        reports[job['id']]=dict(status='all_raw_independently_verified',verified_matches=len(job['cards']),checks=checks,probes=probes,output_root=str(out))
    return reports


def main():
    ranges=read(HERE/'s3_seed_binding.json')['reserved_ranges'];jobs=make_plan.build_jobs(ranges)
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
        a=analyze.auxiliary(aux);r=analyze.judge.judge_stage(records,PHASE,a['S3_rows_per_match'],a['S3_striker_altitude_median_after_180s'])
        assert r['units']==UNITS and r['mechanism_ok'] and a['S3_rows_per_match']==60 and a['rule_totals']['Q2']['s3_applied']==0 and a['rule_totals']['S3']['s3_applied']==60*8*UNITS
        assert a['S3_striker_altitude_median_after_180s']==11819.5 and a['S3_applied_rows_after_180s']==40*8*UNITS
        assert a['E1_rows_per_match']=={'S3':50,'Q2':70} and a['E1_kept_beyond_40km_per_match']=={'S3':6,'Q2':0} and a['Q2_rows_per_match']=={'S3':20,'Q2':20}
        assert a['striker_eligible_altitude_median_of_match_medians_after_180s']=={'S3':11819.5,'Q2':2235.}
        low=copy.deepcopy(aux)
        for x in low:
            if x['card']['variant']=='S3':x['rules']['s3_applied']=39
        b=analyze.auxiliary(low);assert not analyze.judge.judge_stage(records,PHASE,b['S3_rows_per_match'],b['S3_striker_altitude_median_after_180s'])['mechanism_ok']
        lowalt=copy.deepcopy(aux)
        for x in lowalt:
            if x['card']['variant']=='S3':x['rules']['s3_applied_altitudes_after_180s']=[9000.+i for i in range(40)]
        b=analyze.auxiliary(lowalt);assert not analyze.judge.judge_stage(records,PHASE,b['S3_rows_per_match'],b['S3_striker_altitude_median_after_180s'])['mechanism_ok']
        broken=copy.deepcopy(reports);broken[jobs[0]['id']]['checks'][0]['scores']={'Red':0.5,'Blue':0.5}
        assert raises(analyze.collect,plan,broken)
        broken=copy.deepcopy(reports);c=broken[jobs[1]['id']]['checks'][2]['card'];p=Path(broken[jobs[1]['id']]['output_root'])/'matches'/c['card_id']/'0/validation_results.json'
        v=json.loads(p.read_text());g=v['details']['0']['diagnostics'];g['hit_rates'][c['color']]+=0.01;p.write_text(json.dumps(v))
        assert raises(analyze.collect,plan,reports)
        dup=copy.deepcopy(plan);dup['jobs'][1]=copy.deepcopy(dup['jobs'][0])
        assert raises(analyze.collect,dup,reports)
    print(dict(status='passed',phase=PHASE,jobs=len(jobs),structure_mutations_rejected=len(bad),synthetic_verdict=r['verdict'],synthetic_M=round(r['M']['mean'],4),synthetic_K=round(r['K_diagnostic']['mean'],4)))


if __name__=='__main__':main()
