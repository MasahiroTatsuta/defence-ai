"""analyze.py の集計（collect・auxiliary）と judge.judge_stage への受け渡しを、模擬の受理票と試合記録で確かめる。新しい対戦0。
plan.json（凍結したもの）からカードを読み、各カードに模擬の validation_results.json・検査票・規則の集計を作る。
- 記録の形（block・unit・seed・opponent・color・variant・score・hit_rate・opponent_hit_rate）がカードと公式の集計どおり。
- 仕組みの確認の値（早まった行/Gブロックの候補の試合）が規則の集計から計算どおり（Hブロックの候補の行は入れない）。組は pair.json。
- 欠け・重複・カードの食い違い・公式の命中率の食い違い・土台の試合に control の集計があること・候補の試合に無いことを拒否する。"""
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
            rules=dict(rows=600,l1_applied=rnd.randint(0,30),evf_rows=0)
            if card['variant'] in ('EVL','EVF'):rules.update(ev1_applied=rnd.randint(0,9),ev1_changed=0,ev1_mws_rows=rnd.randint(20,70))
            if card['variant']==analyze.CAND:
                n=rnd.randint(0,4);u=rnd.randint(10,90);rules.update(evf_rows=u+n+30,evf_deploy_tick=30,evf_update=u,evf_early_first=n,evf_early_cont=0,evf_degenerate=0,evf_applied=u+n,
                    evf_early_applied=n,evf_ev1_changed_early=rnd.randint(0,n) if analyze.CAND=='EVF' else 0,evf_reached=u+n,evf_corrected=0,evf_consecutive_checked=u,evf_fighters=3)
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
    assert len(truth['g_rows'])==x['candidate_G_matches']==10*analyze.UNITS and abs(x['early_rows_per_match']-st.mean(truth['g_rows']))<1e-12;n+=1
    assert len(truth['h_rows'])==2*analyze.UNITS   # Hブロックの候補の行は仕組みの確認に入れない（上の平均はGだけ）
    B,C=analyze.BASE,analyze.CAND;assert x['pair']==dict(base=B,cand=C)
    by=x['by_block_opponent_variant'];assert by[f'G/BMR/{B}']['evf_early_per_match'] is None and by[f'G/BMR/{C}']['evf_early_per_match'] is not None and f'H/{B}/{C}' in by;n+=1
    j=analyze.judge.judge_stage(records,analyze.PHASE,x['early_rows_per_match'],(B,C))
    assert j['verdict'] in analyze.judge.VERDICTS and j['units']==analyze.UNITS and j['mechanism_ok']==(x['early_rows_per_match']>=1.0);n+=1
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
    # 土台の試合に control の集計がある・候補の試合に無い・候補の早まった行が整数でない
    cards0=plan['jobs'][0]['cards']
    i_b=next(i for i,c in enumerate(cards0) if c['variant']==B);i_c=next(i for i,c in enumerate(cards0) if c['variant']==C and c['block']=='G')
    assert rejects(lambda r:r[jid]['probes'][i_b]['rules'].update(evf_rows=5,evf_early_applied=2),'aux');n+=1
    assert rejects(lambda r:r[jid]['probes'][i_c]['rules'].pop('evf_early_applied'),'aux');n+=1
    assert rejects(lambda r:r[jid]['probes'][i_c]['rules'].update(evf_early_applied=True),'aux');n+=1
    # 判定へ渡す組の取り違え（もう一方の組）は judge が拒否する
    other=next(p for p in analyze.judge.PAIRS if p!=(B,C))
    try:analyze.judge.judge_stage(records,analyze.PHASE,x['early_rows_per_match'],other);raise SystemExit('other pair accepted')
    except (AssertionError,ValueError,TypeError):n+=1
    print(json.dumps(dict(status='passed',checks=n,pair=x['pair'],verdict_on_random_scores=j['verdict'],mechanism=round(x['early_rows_per_match'],3))))

if __name__=='__main__':main()
