"""analyze.py の集計（collect・auxiliary・mechanism）と judge.judge への受け渡しを、模擬の受理票と試合記録で確かめる。新しい対戦0。
plan.json（凍結したもの）からカードを読み、各カードに模擬の validation_results.json・検査票・規則の集計（Hostの全行再計算の形）を作る。
- 記録の形（unit・arm・opponent・color・score・result・end_time）がカードと公式の集計どおり。
- 仕組みの確認の値（T1の腕の試合数と、T1が当たった行の合計）が規則の集計から計算どおり。
- 植えた差（G2Hだけ低い・T1は高い）が、固定した経路 G2H_collapses_T1_fixes まで届く（腕・unitの取り違えがあれば届かない）。
- 欠け・重複・カードの食い違い・公式の得点や命中率の食い違い・T1の行の欠けを拒否する。"""
import copy,json,random,statistics as st,tempfile
from pathlib import Path
import analyze
from common import HERE,read

PLANTED={'L2':.62,'G2H':.42,'T1':.66,'L1H':.60}


def fake(plan,seed=1,planted=None):
    rnd=random.Random(seed);root=Path(tempfile.mkdtemp());reports={};truth=dict(t1=[],t1_matches=0)
    for job in plan['jobs']:
        checks=[];probes=[]
        for card in job['cards']:
            own=card['color'];opp='Blue' if own=='Red' else 'Red';arm=card['variant']
            if planted:s=round(min(.98,max(.02,planted[arm]+rnd.uniform(-.05,.05))),6)
            else:s=round(rnd.choice((rnd.uniform(.6,.95),rnd.uniform(.05,.4),.5)),6)
            scores={own:s,opp:round(1-s,6)}
            lo,ho=rnd.randint(4,14),rnd.randint(4,14);hl,hh=rnd.randint(0,lo),rnd.randint(0,ho)
            g=dict(launched_missiles={own:lo,opp:ho},hit_counts={own:hl,opp:hh},hit_rates={own:hl/lo,opp:hh/ho},spent_time=rnd.uniform(300,1200))
            d=root/'out'/job['id']/'matches'/card['card_id']/'0';d.mkdir(parents=True)
            (d/'validation_results.json').write_text(json.dumps(dict(details={'0':dict(scores=scores,diagnostics=g,endReason='ELIMINATION',numAlives={own:3,opp:2})})))
            rules=dict(rows=100)
            if arm=='T1':
                t=rnd.randint(20,90);truth['t1'].append(t);truth['t1_matches']+=1
                rules.update(t1_applied=t,t1_altitude_median_when_applied=rnd.uniform(6000,9000))
            if arm!='L2':rules.update(g2_applied=rnd.randint(50,160),g2_altitude_median_after_180s=rnd.uniform(11000,12500))
            if arm in ('G2H','T1'):rules.update(s3_altitude_median_after_180s=rnd.uniform(9000,12000))
            checks.append(dict(status='passed',card=card,scores=scores,max_action_seconds={own:.5,opp:.4},peak_rss_bytes=1.1e9))
            probes.append(dict(status='passed',rules=rules))
        reports[job['id']]=dict(status='all_raw_independently_verified',verified_matches=len(job['cards']),checks=checks,probes=probes,output_root=str(root/'out'/job['id']))
    return reports,truth


def main():
    plan=read(HERE/'plan.json');n=0
    reports,truth=fake(plan)
    records,aux=analyze.collect(plan,reports);assert len(records)==plan['matches']==128;n+=1
    cards=[c for job in plan['jobs'] for c in job['cards']]
    for r,a,c in zip(records,aux,cards):
        assert a['card']==c and (r['unit'],r['arm'],r['opponent'],r['color'])==(c['unit'],c['variant'],c['opponent'],c['color'])
        assert r['result']==('Draw' if r['score']==.5 else 'Win' if r['score']>.5 else 'Lose')
    n+=1
    m=analyze.mechanism(aux);assert m==dict(t1_matches=32,t1_applied_rows=sum(truth['t1']))==dict(t1_matches=truth['t1_matches'],t1_applied_rows=sum(truth['t1']));n+=1
    x=analyze.auxiliary(aux);assert set(x)==set(analyze.judge.ARMS) and all(v['n']==32 for v in x.values())
    assert abs(x['T1']['t1_rows_per_match']-st.mean(truth['t1']))<1e-12 and x['L2']['g2_rows_per_match'] is None and x['L1H']['striker_hold_altitude_median_after_180s'] is None;n+=1
    j=analyze.judge.judge(records,m);assert j['decision']['route'] in analyze.judge.ROUTES;n+=1
    # 植えた差：G2HはL2より低く、T1はG2Hより高く、L2より悪くない → G2H_collapses_T1_fixes
    rp,tp=fake(plan,seed=2,planted=PLANTED);rr,ra=analyze.collect(plan,rp);jp=analyze.judge.judge(rr,analyze.mechanism(ra))
    assert jp['decision']['route']=='G2H_collapses_T1_fixes' and jp['decision']['C1_G2H_vs_L2']=='worse' and jp['decision']['T1']=='T1_helps',jp['decision'];n+=1
    # 仕組みが足りないとき（T1の行が1試合平均10未満）は、得点が上でも T1_helps にしない
    low=copy.deepcopy(rp)
    for rep in low.values():
        for p,c in zip(rep['probes'],rep['checks']):
            if c['card']['variant']=='T1':p['rules']['t1_applied']=3
    lr,la=analyze.collect(plan,low);jl=analyze.judge.judge(lr,analyze.mechanism(la))
    assert jl['decision']['T1']=='mechanism_failed' and jl['decision']['route']=='G2H_collapses',jl['decision'];n+=1
    # 拒否：欠け・重複・カードの食い違い・公式の得点や命中率の食い違い・T1の行の欠け
    def rejects(mut,stage='collect'):
        r=copy.deepcopy(reports);mut(r)
        try:
            rec,ax=analyze.collect(plan,r)
            if stage=='mechanism':analyze.mechanism(ax)
            return False
        except (AssertionError,KeyError,ValueError,TypeError,AttributeError):return True
    jid=plan['jobs'][0]['id']
    assert rejects(lambda r:r[jid]['checks'].pop());n+=1
    assert rejects(lambda r:r[jid].update(status='partial'));n+=1
    assert rejects(lambda r:r[jid]['checks'][0]['card'].update(color='Blue' if r[jid]['checks'][0]['card']['color']=='Red' else 'Red'));n+=1
    assert rejects(lambda r:r[jid]['checks'][0].update(scores={k:.5 for k in r[jid]['checks'][0]['scores']}));n+=1
    assert rejects(lambda r:r[jid]['probes'][0].update(rules=None));n+=1
    def dup(r):
        r[jid]['checks'][1]=copy.deepcopy(r[jid]['checks'][0])
    assert rejects(dup);n+=1
    def bad_rate(r):
        card=plan['jobs'][0]['cards'][0];p=Path(r[jid]['output_root'])/'matches'/card['card_id']/'0/validation_results.json'
        v=json.loads(p.read_text());g=v['details']['0']['diagnostics'];g['hit_rates'][card['color']]+=.01;p.write_text(json.dumps(v))
    assert rejects(bad_rate);n+=1
    def no_t1(r):
        for p,c in zip(r[jid]['probes'],r[jid]['checks']):
            if c['card']['variant']=='T1':p['rules'].pop('t1_applied');break
    assert rejects(no_t1,'mechanism');n+=1
    out=dict(status='passed',checks=n,route_on_random_scores=j['decision']['route'],planted_route=jp['decision']['route'],performance_claimed=False)
    (HERE/'analyze_test.json').write_text(json.dumps(out,indent=1)+'\n');print(json.dumps(out))

if __name__=='__main__':main()
