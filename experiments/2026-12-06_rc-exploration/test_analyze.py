"""analyze.py の集計（collect・auxiliary）と judge.judge_stage への受け渡しを、模擬の受理票と試合記録で確かめる。新しい対戦0。
plan.json（凍結したもの）からカードを読み、各カードに模擬の validation_results.json・検査票・規則の集計を作る。
- 記録の形（block・unit・seed・opponent・color・variant・score・hit_rate・opponent_hit_rate）がカードと公式の集計どおり。
- 仕組みの確認の値（RCが当たった行/GブロックのRCLの試合）が規則の集計から計算どおり（HブロックのRCLの行は入れない）。
- 欠け・重複・カードの食い違い・公式の命中率の食い違い・L2の試合にRCの集計があること・RCLの試合に無いこと・整数でないことを拒否する。"""
import copy,json,random,statistics as st,tempfile
from pathlib import Path
import analyze
from common import HERE,read


def fake(plan,seed=1):
    rnd=random.Random(seed);root=Path(tempfile.mkdtemp());reports={};truth=dict(g_rows=[],h_rows=[])
    for job in plan['jobs']:
        checks=[];probes=[]
        for card in job['cards']:
            own=card['color'];opp='Blue' if own=='Red' else 'Red'
            s=round(rnd.choice((rnd.uniform(.6,.95),rnd.uniform(.05,.4),.5)),6);scores={own:s,opp:round(1-s,6)}
            lo,ho=rnd.randint(4,14),rnd.randint(4,14);hl,hh=rnd.randint(0,lo),rnd.randint(0,ho)
            g=dict(launched_missiles={own:lo,opp:ho},hit_counts={own:hl,opp:hh},hit_rates={own:hl/lo,opp:hh/ho},spent_time=rnd.uniform(300,1200))
            d=root/'out'/job['id']/'matches'/card['card_id']/'0';d.mkdir(parents=True)
            (d/'validation_results.json').write_text(json.dumps(dict(details={'0':dict(scores=scores,diagnostics=g,endReason='ELIMINATION',numAlives={own:2,opp:2})})))
            rules=dict(rows=600,l1_applied=rnd.randint(0,30))
            if card['variant']=='RCL':
                n=rnd.randint(0,40);rules.update(rc_applied=n,rc_blocked_rows=rnd.randint(0,min(n,6)),rc_launch_rows=rnd.randint(0,min(n,3)),rc_high=rnd.randint(0,30))
                (truth['g_rows'] if card['block']=='G' else truth['h_rows']).append(n)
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
    assert len(truth['g_rows'])==x['RC_G_matches']==10*analyze.UNITS and abs(x['RC_rows_per_match']-st.mean(truth['g_rows']))<1e-12;n+=1
    assert len(truth['h_rows'])==2*analyze.UNITS   # HブロックのRCLの行は仕組みの確認に入れない（上の平均はGだけ）
    by=x['by_block_opponent_variant'];assert by['G/BMR/L2']['rc_rows_per_match'] is None and by['G/BMR/RCL']['rc_rows_per_match'] is not None and 'H/L2/RCL' in by;n+=1
    assert by['G/BMR/L2']['rc_blocked_rows_per_match'] is None and by['G/BMR/RCL']['rc_blocked_rows_per_match'] is not None;n+=1
    j=analyze.judge.judge_stage(records,analyze.PHASE,x['RC_rows_per_match'])
    assert j['verdict'] in analyze.judge.VERDICTS and j['units']==analyze.UNITS and j['mechanism_ok']==(x['RC_rows_per_match']>=10.0);n+=1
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
    # L2 の試合に RC の集計がある・RCL の試合に無い・整数でない
    i_l2=next(i for i,c in enumerate(plan['jobs'][0]['cards']) if c['variant']=='L2');i_rc=next(i for i,c in enumerate(plan['jobs'][0]['cards']) if c['variant']=='RCL' and c['block']=='G')
    assert rejects(lambda r:r[jid]['probes'][i_l2]['rules'].update(rc_applied=3),'aux');n+=1
    assert rejects(lambda r:r[jid]['probes'][i_rc]['rules'].pop('rc_applied'),'aux');n+=1
    assert rejects(lambda r:r[jid]['probes'][i_rc]['rules'].update(rc_applied=True),'aux');n+=1
    assert rejects(lambda r:r[jid]['probes'][i_rc]['rules'].update(rc_applied=2.0),'aux');n+=1
    print(json.dumps(dict(status='passed',checks=n,verdict_on_random_scores=j['verdict'],mechanism=round(x['RC_rows_per_match'],3))))

if __name__=='__main__':main()
