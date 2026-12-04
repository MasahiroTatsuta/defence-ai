"""analyze.py の集計（collect・auxiliary）と judge.judge_stage への受け渡しを、模擬の受理票と試合記録で確かめる。新しい対戦0。
plan.json と g2_config.json（凍結したもの）からカードを読み、各カードに模擬の validation_results.json・検査票・規則の集計を作る。
- 記録の形（block・unit・slot・seed・opponent・color・variant・score・hit_rate・opponent_hit_rate）がカードと公式の集計どおり。
- 仕組みの確認の値（G2Hの差し替え行/候補の試合、180秒以降の守り役の高度の中央値）が規則の集計から計算どおり。
- 欠け・重複・カードの食い違い・公式の命中率の食い違いを拒否する。"""
import copy,json,math,random,statistics as st,tempfile
from pathlib import Path
import analyze
from common import HERE,read


def fake(plan,cfg,seed=1):
    rnd=random.Random(seed);root=Path(tempfile.mkdtemp());reports={};truth=dict(rows=[],alts=[])
    for job in plan['jobs']:
        checks=[];probes=[]
        for card in job['cards']:
            own=card['color'];opp='Blue' if own=='Red' else 'Red'
            s=round(rnd.choice((rnd.uniform(.6,.95),rnd.uniform(.05,.4),.5)),6);scores={own:s,opp:round(1-s,6)}
            lo,ho=rnd.randint(4,14),rnd.randint(4,14);hl,hh=rnd.randint(0,lo),rnd.randint(0,ho)
            g=dict(launched_missiles={own:lo,opp:ho},hit_counts={own:hl,opp:hh},hit_rates={own:hl/lo,opp:hh/ho},spent_time=rnd.uniform(300,1200))
            d=root/'out'/job['id']/'matches'/card['card_id']/'0';d.mkdir(parents=True)
            (d/'validation_results.json').write_text(json.dumps(dict(details={'0':dict(scores=scores,diagnostics=g,endReason='ELIMINATION',numAlives={own:2,opp:2})})))
            cand=card['variant']==cfg['cand'];rows=rnd.randint(60,160) if cand else 0;alts=[rnd.uniform(11000,12800) for _ in range(rows//2)] if cand else []
            if cand:truth['rows'].append(rows);truth['alts']+=alts
            rules=dict(g2_applied=rows,g2_applied_altitudes_after_180s=alts,guard_eligible_altitudes_after_180s=[rnd.uniform(1500,3500) for _ in range(5)],
                       guard_eligible_rows=rnd.randint(100,170),guard_launch_rows=rnd.randint(0,3),guard_changes=rnd.randint(0,2),l1_applied=rnd.randint(10,90))
            checks.append(dict(status='passed',card=card,scores=scores,max_action_seconds={own:.5,opp:.4},peak_rss_bytes=1.1e9))
            probes.append(dict(status='passed',rules=rules))
        reports[job['id']]=dict(status='all_raw_independently_verified',verified_matches=len(job['cards']),checks=checks,probes=probes,output_root=str(root/'out'/job['id']))
    return reports,truth


def main():
    plan=read(HERE/'plan.json');cfg=read(HERE/'g2_config.json');n=0
    reports,truth=fake(plan,cfg)
    records,aux=analyze.collect(plan,reports);assert len(records)==plan['matches'];n+=1
    for r,a in zip(records,aux):
        c=a['card'];assert (r['block'],r['unit'],r['slot'],r['seed'],r['opponent'],r['color'],r['variant'])==(c['block'],c['unit'],c['slot'],c['seed'],c['opponent'],c['color'],c['variant'])
    n+=1
    x=analyze.auxiliary(aux,cfg)
    assert abs(x['G2_rows_per_cand_match']-st.mean(truth['rows']))<1e-12 and abs(x['G2_guard_altitude_median_after_180s']-st.median(truth['alts']))<1e-9;n+=1
    config=dict(base=cfg['base'],cand=cfg['cand'],hunters=tuple(cfg['hunters']))
    j=analyze.judge.judge_stage(records,analyze.PHASE,config,x['G2_rows_per_cand_match'],x['G2_guard_altitude_median_after_180s'])
    assert j['verdict'] in analyze.judge.VERDICTS and j['units']==analyze.UNITS and j['mechanism_ok'];n+=1
    # 拒否：欠け・重複・カードの食い違い・公式の命中率の食い違い
    def rejects(mut):
        r=copy.deepcopy(reports);mut(r)
        try:analyze.collect(plan,r);return False
        except (AssertionError,KeyError,ValueError):return True
    jid=plan['jobs'][0]['id']
    assert rejects(lambda r:r[jid]['checks'].pop());n+=1
    assert rejects(lambda r:r[jid].update(status='partial'));n+=1
    assert rejects(lambda r:r[jid]['checks'][0]['card'].update(color='Blue' if r[jid]['checks'][0]['card']['color']=='Red' else 'Red'));n+=1
    assert rejects(lambda r:r[jid]['checks'][0].update(scores={k:.5 for k in r[jid]['checks'][0]['scores']}));n+=1
    assert rejects(lambda r:r[jid]['probes'][0].update(rules=None));n+=1
    def bad_rate(r):
        card=plan['jobs'][0]['cards'][0];p=Path(r[jid]['output_root'])/'matches'/card['card_id']/'0/validation_results.json'
        v=json.loads(p.read_text());g=v['details']['0']['diagnostics'];g['hit_rates'][card['color']]+=.01;p.write_text(json.dumps(v))
    assert rejects(bad_rate);n+=1
    print(json.dumps(dict(status='passed',checks=n,verdict_on_random_scores=j['verdict'])))

if __name__=='__main__':main()
