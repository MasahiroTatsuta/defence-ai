"""analyze.py の集計（collect・auxiliary）と judge.judge_stage への受け渡しを、模擬の受理票と試合記録で確かめる。新しい対戦0。
plan.json（凍結したもの）からカードを読み、各カードに模擬の validation_results.json・検査票・規則の集計を作る。
- 記録の形（block・unit・seed・opponent・color・variant・score・hit_rate・opponent_hit_rate）がカードと公式の集計どおり。
- 仕組みの確認の値（4因子それぞれの当たった行/GブロックのLCの試合）が規則の集計から計算どおり（HブロックのLCの行は入れない）。
- 欠け・重複・カードの食い違い・公式の命中率の食い違い・L2の試合に因子の集計があること・LCの試合に無いこと・整数でないことを拒否する。"""
import copy,json,random,statistics as st,tempfile
from pathlib import Path
import analyze
from common import HERE,read


def fake(plan,seed=1):
    rnd=random.Random(seed);root=Path(tempfile.mkdtemp());reports={};truth=dict(g={f:[] for f in analyze.FACTOR_COUNTER},h=[])
    for job in plan['jobs']:
        checks=[];probes=[]
        for card in job['cards']:
            own=card['color'];opp='Blue' if own=='Red' else 'Red'
            s=round(rnd.choice((rnd.uniform(.6,.95),rnd.uniform(.05,.4),.5)),6);scores={own:s,opp:round(1-s,6)}
            lo,ho=rnd.randint(4,14),rnd.randint(4,14);hl,hh=rnd.randint(0,lo),rnd.randint(0,ho)
            g=dict(launched_missiles={own:lo,opp:ho},hit_counts={own:hl,opp:hh},hit_rates={own:hl/lo,opp:hh/ho},spent_time=rnd.uniform(300,1200))
            d=root/'out'/job['id']/'matches'/card['card_id']/'0';d.mkdir(parents=True)
            (d/'validation_results.json').write_text(json.dumps(dict(details={'0':dict(scores=scores,diagnostics=g,endReason='ELIMINATION',numAlives={own:2,opp:2})})))
            rules=dict(rows=600,l1_applied=rnd.randint(0,30),evf_rows=0)
            if card['variant']=='LC':
                v=dict(E2=rnd.randint(0,150),EVF=rnd.randint(0,12),PD=rnd.randint(0,30),RC=rnd.randint(0,40))
                rules.update({analyze.FACTOR_COUNTER[f]:x for f,x in v.items()},evf_rows=rnd.randint(500,900),evf_applied=rnd.randint(50,300),rc_blocked_rows=rnd.randint(0,6),rc_launch_rows=rnd.randint(0,3))
                if card['block']=='G':
                    for f,x in v.items():truth['g'][f].append(x)
                else:truth['h'].append(v)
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
    assert x['G_matches']==10*analyze.UNITS and set(x['rows_per_match'])==set(analyze.judge.MIN_ROWS_PER_MATCH);n+=1
    for f in analyze.FACTOR_COUNTER:assert len(truth['g'][f])==10*analyze.UNITS and abs(x['rows_per_match'][f]-st.mean(truth['g'][f]))<1e-12,f
    n+=1
    assert len(truth['h'])==2*analyze.UNITS   # HブロックのLCの行は仕組みの確認に入れない（上の平均はGだけ）
    by=x['by_block_opponent_variant'];assert by['G/BMR/L2']['rc_applied_per_match'] is None and by['G/BMR/LC']['rc_applied_per_match'] is not None and 'H/L2/LC' in by;n+=1
    assert by['G/BMR/L2']['e2_applied_per_match'] is None and by['G/BMR/LC']['evf_early_applied_per_match'] is not None;n+=1
    j=analyze.judge.judge_stage(records,analyze.PHASE,x['rows_per_match'])
    want={f:x['rows_per_match'][f]>=analyze.judge.MIN_ROWS_PER_MATCH[f] for f in analyze.FACTOR_COUNTER}
    assert j['verdict'] in analyze.judge.VERDICTS and j['units']==analyze.UNITS and j['mechanism_by_factor']==want and j['mechanism_ok']==all(want.values());n+=1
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
    # L2 の試合に因子の集計がある・LC の試合に無い・整数でない
    i_l2=next(i for i,c in enumerate(plan['jobs'][0]['cards']) if c['variant']=='L2');i_rc=next(i for i,c in enumerate(plan['jobs'][0]['cards']) if c['variant']=='LC' and c['block']=='G')
    for k in analyze.FACTOR_COUNTER.values():
        assert rejects(lambda r,k=k:r[jid]['probes'][i_l2]['rules'].update({k:3}),'aux'),k
        assert rejects(lambda r,k=k:r[jid]['probes'][i_rc]['rules'].pop(k),'aux'),k
        assert rejects(lambda r,k=k:r[jid]['probes'][i_rc]['rules'].update({k:True}),'aux'),k
        assert rejects(lambda r,k=k:r[jid]['probes'][i_rc]['rules'].update({k:2.0}),'aux'),k
        n+=4
    print(json.dumps(dict(status='passed',checks=n,verdict_on_random_scores=j['verdict'],mechanism={k:round(v,3) for k,v in x['rows_per_match'].items()})))

if __name__=='__main__':main()
