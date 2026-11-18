"""手元の事前確認（Kaggle・seed消費なし）：
(1) verify.job_structure が全jobのカードを通し、欠け・seed違い・相手違い・腕違い・unit違いを拒否する。
(2) analyze.collect → judge.judge_stage の流れが、合成の受理票と validation_results.json（一時dir）で動き、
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
            win=rng.random()<(0.65 if card['block']=='G' else 0.5)+(effect if card['variant']=='F1' else 0)
            launched={own:rng.randint(4,14),opp:rng.randint(4,14)};hits={own:rng.randint(0,3),opp:rng.randint(0,3)}
            if card['variant']=='F1':launched[own]=max(1,launched[own]-4)
            rates={k:hits[k]/launched[k] for k in (own,opp)};winner=own if win else opp;loser=opp if win else own
            sw=0.6+0.3*rates[winner]+0.1;scores={winner:sw,loser:1-sw}
            d=out/'matches'/card['card_id']/'0';d.mkdir(parents=True)
            (d/'validation_results.json').write_text(json.dumps(dict(details={'0':dict(scores=scores,diagnostics=dict(hit_counts=hits,launched_missiles=launched,hit_rates=rates,spent_time=500.))})))
            checks.append(dict(status='passed',card=card,scores=scores,end_reason='ELIMINATION',max_action_seconds={'Red':.6,'Blue':.5},peak_rss_bytes=10**9))
            rules=dict(candidates=3,exempt=1,no_target=5,vetoed=1 if card['variant']=='F1' else 0,vetoed_by_striker=0,vetoed_by_support=1 if card['variant']=='F1' else 0,invalid=0,inflight_listed=2,same_listed=1)
            probes.append(dict(status='passed',F1_rules=rules))
        reports[job['id']]=dict(status='all_raw_independently_verified',verified_matches=len(job['cards']),checks=checks,probes=probes,output_root=str(out))
    return reports


def main():
    ranges=read(HERE/'f1_seed_binding.json')['reserved_ranges'];jobs=make_plan.build_jobs(ranges)
    assert len(jobs)==JOBS and all(verify.job_structure(j) for j in jobs)
    j=jobs[min(7,JOBS-1)];bad=[]
    m=copy.deepcopy(j);m['cards'].pop();bad.append(m)
    m=copy.deepcopy(j);m['cards'][0]['seed']=m['seeds'][0]['u'];bad.append(m)
    m=copy.deepcopy(j);m['cards'][9]['opponent']='B26';bad.append(m)
    m=copy.deepcopy(j);m['cards'][3]['variant']='S1a';bad.append(m)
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
        r=analyze.judge.judge_stage(records,PHASE);a=analyze.auxiliary(aux)
        assert r['units']==UNITS and r['K']['mean']>0 and a['F1_rule_totals']['vetoed']==8*UNITS
        broken=copy.deepcopy(reports);broken[jobs[0]['id']]['checks'][0]['scores']={'Red':0.5,'Blue':0.5}
        assert raises(analyze.collect,plan,broken)
        broken=copy.deepcopy(reports);c=broken[jobs[1]['id']]['checks'][2]['card'];p=Path(broken[jobs[1]['id']]['output_root'])/'matches'/c['card_id']/'0/validation_results.json'
        v=json.loads(p.read_text());g=v['details']['0']['diagnostics'];g['hit_rates'][c['color']]+=0.01;p.write_text(json.dumps(v))
        assert raises(analyze.collect,plan,reports)
        dup=copy.deepcopy(plan);dup['jobs'][1]=copy.deepcopy(dup['jobs'][0])
        assert raises(analyze.collect,dup,reports)
    print(dict(status='passed',phase=PHASE,jobs=len(jobs),structure_mutations_rejected=len(bad),synthetic_verdict=r['verdict'],synthetic_M=round(r['M']['mean'],4),synthetic_K=round(r['K']['mean'],4)))


if __name__=='__main__':main()
