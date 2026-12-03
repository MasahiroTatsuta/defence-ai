"""V2 の集計と判断（experiments/2026-12-03_v2-design/design.md 4章、初回POST前に固定）。全jobの受理（全回収・Host独立検査合格）の後に実行する。
判断の計算は書き直さず、受理済みの試合を judge.py の記録形式へ並べて experiments/2026-12-03_v2-design/judge.py の judge(records) を呼ぶだけ。
結果（勝ち・負け・分け）は公式得点から（.5なら分け、こちらが.5より上なら勝ち）。終了時刻は validation_results.json の diagnostics の spent_time。
補助集計（こちらの護衛が落ちた時刻、試合の終わりに残った戦闘機の数、発射・命中）は判断に使わない。"""
import json,statistics as st,sys
from pathlib import Path
from common import HERE,ROOT,read,save,sha
from stage import UNITS
sys.path.insert(0,str(ROOT/'experiments/2026-12-03_v2-design'))
import judge
JUDGE_SHA256='5785b7f20953bff30919d26f8746cd48eb7ad9ef2a0f9530e081a74ba7f37e1a'  # 2026-12-03に固定するV2のjudge.py（初回POST前に照合）


def result_of(score):
    return 'Draw' if score==.5 else 'Win' if score>.5 else 'Lose'


def collect(plan,reports):
    """受理票の各カードを judge.py の記録へ。カード・検査票の不一致、欠損、重複は例外。"""
    out=[];aux=[];seen=set()
    for job in plan['jobs']:
        rep=reports[job['id']];assert rep['status']=='all_raw_independently_verified' and rep['verified_matches']==len(job['cards'])==len(rep['checks'])
        for card,check in zip(job['cards'],rep['checks']):
            assert check['status']=='passed' and check['card']==card and card['card_id'] not in seen;seen.add(card['card_id'])
            d,=read(Path(rep['output_root'])/'matches'/card['card_id']/'0/validation_results.json')['details'].values()
            g=d['diagnostics'];own=card['color'];opp='Blue' if own=='Red' else 'Red'
            assert check['scores']==d['scores']
            for side in (own,opp):
                assert g['hit_rates'][side]==(g['hit_counts'][side]/g['launched_missiles'][side] if g['launched_missiles'][side]>0 else 0.0)
            score=float(check['scores'][own]);res=result_of(score)
            out.append(dict(unit=card['unit'],arm=card['variant'],opponent=card['opponent'],color=own,score=score,result=res,end_time=float(g['spent_time']),end_reason=d['endReason']))
            # 生き残り：負けた側は護衛が落ちているので、その側の numAlives は戦闘機だけ。勝った側は護衛を1機含む（TIMEUPは両方の護衛を含む）
            alive=d['numAlives'];end=d['endReason']
            own_f=alive[own]-(0 if res=='Lose' else 1);opp_f=alive[opp]-(0 if res=='Win' else 1)
            aux.append(dict(card=card,result=res,end_reason=end,spent_time=g['spent_time'],own_fighters_alive=own_f,opp_fighters_alive=opp_f,
                            launched=g['launched_missiles'][own],hits=g['hit_counts'][own],opp_launched=g['launched_missiles'][opp],opp_hits=g['hit_counts'][opp],
                            max_action_seconds=max(check['max_action_seconds'].values()),peak_rss_bytes=check['peak_rss_bytes']))
    assert len(out)==plan['matches']==28*UNITS
    return out,aux


def q(x):
    return [round(v,1) for v in st.quantiles(x,n=4)] if len(x)>=2 else x


def auxiliary(aux):
    table={}
    for arm in judge.ARMS:
        for o in judge.HUNTERS+('pooled',):
            rows=[a for a in aux if a['card']['variant']==arm and (o=='pooled' or a['card']['opponent']==o)]
            lose=[a['spent_time'] for a in rows if a['result']=='Lose' and a['end_reason']=='ELIMINATION']
            win=[a['spent_time'] for a in rows if a['result']=='Win' and a['end_reason']=='ELIMINATION']
            table[f'{arm}|{o}']=dict(n=len(rows),win=sum(a['result']=='Win' for a in rows),lose=sum(a['result']=='Lose' for a in rows),draw=sum(a['result']=='Draw' for a in rows),
                own_escort_lost_time_quartiles=q(lose),win_time_quartiles=q(win),
                own_fighters_alive_mean=st.fmean(a['own_fighters_alive'] for a in rows),opp_fighters_alive_mean=st.fmean(a['opp_fighters_alive'] for a in rows),
                shots_per_match=st.fmean(a['launched'] for a in rows),hits_per_match=st.fmean(a['hits'] for a in rows),
                opp_shots_per_match=st.fmean(a['opp_launched'] for a in rows),opp_hits_per_match=st.fmean(a['opp_hits'] for a in rows))
    return table


def main():
    assert sha(ROOT/'experiments/2026-12-03_v2-design/judge.py')==JUDGE_SHA256
    assert (HERE/'all_cases_completion.json').exists()
    plan=read(HERE/'plan.json');reports={p.stem:read(p) for p in (HERE/'accepted').glob('*.json')}
    assert set(reports)=={j['id'] for j in plan['jobs']}
    records,aux=collect(plan,reports)
    result=judge.judge(records)
    limits=dict(max_action_seconds=max(a['max_action_seconds'] for a in aux),peak_rss_bytes=max(a['peak_rss_bytes'] for a in aux))
    assert limits['max_action_seconds']<3 and limits['peak_rss_bytes']<7.5*1024**3
    save(HERE/'records.json',records)
    out=dict(status='V2_screen_judged',judge=dict(path='experiments/2026-12-03_v2-design/judge.py',SHA256=JUDGE_SHA256),records_SHA256=sha(HERE/'records.json'),
             route=result['decision']['route'],decision=result['decision'],calibration=result['calibration'],consistent_hunters=result['consistent_hunters'],
             selection=result['selection'],descriptive=result['descriptive'],levels=result['levels'],
             public_one_second=result['public_one_second'],limits=limits,auxiliary=auxiliary(aux),performance_samples_added=0)
    save(HERE/'analysis.json',out)
    print(json.dumps(dict(route=out['route'],decision=out['decision'],consistent_hunters=out['consistent_hunters'],limits=limits),ensure_ascii=False))


if __name__=='__main__':main()
