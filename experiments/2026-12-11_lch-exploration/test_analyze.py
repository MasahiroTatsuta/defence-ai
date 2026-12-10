"""analyze.py（LCH 探索・独立追試の判定）の手元検査。偽の受理票（全カード、乱数の得点・命中・規則の集計）で：
- judge.py の記録へ全カードが並び、カードと記録が一致する。
- 仕組みの確認の3つの値（verify.mechanism_values）が規則の集計から計算どおり（GブロックのLCHの試合だけ、HブロックのLCHの行は入れない）。
- 欠け・重複・カードの食い違い・公式の命中率の食い違い・LCの試合に HG の集計があること・LCHの試合に無いこと・整数でないことを拒否する。"""
import copy,json,random,statistics as st,tempfile
from pathlib import Path
import analyze
from common import HERE,read


def fake(plan,seed=1):
    rnd=random.Random(seed);root=Path(tempfile.mkdtemp());reports={};truth=dict(g=[],h=0)
    for job in plan['jobs']:
        checks=[];probes=[]
        for card in job['cards']:
            own=card['color'];opp='Blue' if own=='Red' else 'Red'
            s=round(rnd.choice((rnd.uniform(.6,.95),rnd.uniform(.05,.4),.5)),6);scores={own:s,opp:round(1-s,6)}
            lo,ho=rnd.randint(4,14),rnd.randint(4,14);hl,hh=rnd.randint(0,lo),rnd.randint(0,ho)
            g=dict(launched_missiles={own:lo,opp:ho},hit_counts={own:hl,opp:hh},hit_rates={own:hl/lo,opp:hh/ho},spent_time=rnd.uniform(300,1200))
            d=root/'out'/job['id']/'matches'/card['card_id']/'0';d.mkdir(parents=True)
            (d/'validation_results.json').write_text(json.dumps(dict(details={'0':dict(scores=scores,diagnostics=g,endReason='ELIMINATION',numAlives={own:2,opp:2})})))
            rules=dict(rows=600,l1_applied=rnd.randint(0,30),e2_applied=rnd.randint(0,200),evf_early_applied=rnd.randint(0,9),pd_applied=rnd.randint(0,9),rc_applied=rnd.randint(0,80))
            if card['variant']=='LCH':
                tr=rnd.random()<(.9 if card['opponent'] in ('HS3','HK2') else .2);n=rnd.randint(20,140) if tr else 0
                alts=[rnd.uniform(8000,12500) for _ in range(rnd.randint(0,n))]
                rules.update(hg_triggered=tr,hg_trigger_time=(rnd.uniform(120,300) if tr else None),g2_applied=n,hold_altitudes_after_trigger_180=alts)
                if card['block']=='G':truth['g'].append((card['opponent'],tr,n,alts))
                else:truth['h']+=1
            checks.append(dict(status='passed',card=card,scores=scores,max_action_seconds={own:.5,opp:.4},peak_rss_bytes=1.1e9))
            probes.append(dict(status='passed',rules=rules))
        reports[job['id']]=dict(status='all_raw_independently_verified',verified_matches=len(job['cards']),checks=checks,probes=probes,output_root=str(root/'out'/job['id']))
    return reports,truth


def main():
    plan=read(HERE/'plan.json');n=0
    reports,truth=fake(plan)
    records,aux=analyze.collect(plan,reports);assert len(records)==plan['matches']==22*analyze.UNITS;n+=1
    for r,a in zip(records,aux):
        c=a['card'];assert (r['block'],r['unit'],r['seed'],r['opponent'],r['color'],r['variant'])==(c['block'],c['unit'],c['seed'],c['opponent'],c['color'],c['variant'])
    n+=1
    x=analyze.auxiliary(aux)
    hunters=[t for t in truth['g'] if t[0] in ('HS3','HK2')];trig=[t for t in truth['g'] if t[1]];alts=sorted(a for t in trig for a in t[3])
    want=dict(hunter_trigger_rate=sum(t[1] for t in hunters)/len(hunters),hold_rows_per_triggered=st.mean([t[2] for t in trig]),hold_altitude_median_m=st.median(alts))
    m=x['mechanism'];assert len(truth['g'])==x['HG_G_matches']==10*analyze.UNITS and set(m)==set(want) and all(abs(m[k]-want[k])<1e-9 for k in want),(m,want);n+=1
    assert truth['h']==2*analyze.UNITS   # HブロックのLCHの行は仕組みの確認に入れない（上の値はGだけ）
    by=x['by_block_opponent_variant'];assert by['G/BMR/LC']['hold_rows_per_match'] is None and by['G/BMR/LC']['hg_triggered_matches'] is None and by['G/BMR/LCH']['hold_rows_per_match'] is not None and 'H/LC/LCH' in by;n+=1
    assert by['G/HS3/LC']['hg_trigger_time_quartiles'] is None and by['G/HS3/LCH']['hg_triggered_matches']>0;n+=1
    j=analyze.judge.judge_stage(records,analyze.PHASE,x['mechanism'])
    parts=analyze.judge.mechanism_check(want)
    assert j['verdict'] in analyze.judge.VERDICTS and j['units']==analyze.UNITS and j['mechanism_ok']==all(parts.values());n+=1
    # 拒否：欠け・重複・カードの食い違い・公式の命中率の食い違い
    def rejects(mut,stage='collect'):
        r=copy.deepcopy(reports);mut(r)
        try:
            rec,ax=analyze.collect(plan,r)
            if stage=='aux':analyze.auxiliary(ax)
            return False
        except (AssertionError,KeyError,ValueError,TypeError):return True
    jid=plan['jobs'][0]['id']
    assert rejects(lambda r:r[jid]['checks'].pop());n+=1
    assert rejects(lambda r:r[jid].update(status='partial'));n+=1
    assert rejects(lambda r:r[jid]['checks'][0]['card'].update(color='Blue' if r[jid]['checks'][0]['card']['color']=='Red' else 'Red'));n+=1
    assert rejects(lambda r:r[jid]['checks'][0].update(scores={k:.5 for k in r[jid]['checks'][0]['scores']}));n+=1
    assert rejects(lambda r:r[jid]['probes'][0].update(rules=None));n+=1
    card0=plan['jobs'][0]['cards'][0];vpath=Path(reports[jid]['output_root'])/'matches'/card0['card_id']/'0/validation_results.json';original=vpath.read_text()
    def bad_rate(r):
        v=json.loads(original);g=v['details']['0']['diagnostics'];g['hit_rates'][card0['color']]+=.01;vpath.write_text(json.dumps(v))
    assert rejects(bad_rate);n+=1
    vpath.write_text(original);analyze.collect(plan,reports)   # 書き換えたファイルを戻す（以後の拒否の検査が別の理由で落ちないように）
    # LC の試合に HG の集計がある・LCH の試合に無い・整数でない・働いていないのに保持の行がある
    i_lc=next(i for i,c in enumerate(plan['jobs'][0]['cards']) if c['variant']=='LC');i_hg=next(i for i,c in enumerate(plan['jobs'][0]['cards']) if c['variant']=='LCH' and c['block']=='G')
    assert rejects(lambda r:r[jid]['probes'][i_lc]['rules'].update(hg_triggered=True),'aux');n+=1
    assert rejects(lambda r:r[jid]['probes'][i_lc]['rules'].update(g2_applied=3),'aux');n+=1
    assert rejects(lambda r:r[jid]['probes'][i_hg]['rules'].pop('g2_applied'),'collect');n+=1
    assert rejects(lambda r:r[jid]['probes'][i_hg]['rules'].update(g2_applied=True,hg_triggered=True),'aux');n+=1
    assert rejects(lambda r:r[jid]['probes'][i_hg]['rules'].update(g2_applied=2.0,hg_triggered=True),'aux');n+=1
    assert rejects(lambda r:r[jid]['probes'][i_hg]['rules'].update(hg_triggered=False,g2_applied=5),'aux');n+=1
    assert rejects(lambda r:r[jid]['probes'][i_hg]['rules'].update(hg_triggered=True,hold_altitudes_after_trigger_180=[float('nan')]),'aux');n+=1
    print(json.dumps(dict(status='passed',checks=n,verdict_on_random_scores=j['verdict'],mechanism=m)))

if __name__=='__main__':main()
