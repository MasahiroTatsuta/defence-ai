"""診断（判定に使わない、新しい対戦0）：公開の1秒ごとの相手との試合の勝ち方・負け方を、手元の相手との試合と並べる。
- 公開：パッチ原票（重複を除く）のうち、S1a以降の規則の段（S1a・P1・W1・D2・W2・Q1・L2・E1・S3）で、1秒ごとの相手との全滅判定の試合（12/01診断の刻みの決め方）。
  命中率は勝者の得点 0.6＋0.3×命中率＋時間点 から逆算（負けた側の命中率は分からない）。
- 手元の1秒相手：V1（配布BenchMark系統 BMF・BMR・BMA、6腕）。受理済みのjobだけ。
- 手元の速攻型の代理：S3探索・追試の直接対決H（S3対Q2）を、Q2の側から見る（相手S3は高度12,000mの突破役1機で相手護衛へ早く届く）。
- 手元の3秒相手：S3探索・追試のG（Q2・S3 対 B26・A25）。
各群で、勝ち・負けの数、終了時刻の四分位、終了時の自軍と相手の戦闘機の数（護衛を除く）、勝者の命中率の四分位を出す。出力 diagnose.json。"""
import json,statistics as st,sys
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'experiments/2026-12-01_public-opponent-diagnostic'))
import public_opponents as po
RULE_ERA=('s1a','p1','w1','d2','w2','q1','l2','e1','s3')  # S1a以降の規則の段（公開に出した提出）


def q(x):
    return [round(v,2) for v in st.quantiles(x,n=4)] if len(x)>=4 else sorted(round(v,2) for v in x)


def summarize(rows):
    out=dict(n=len(rows),win=sum(r['result']=='Win' for r in rows),lose=sum(r['result']=='Lose' for r in rows),draw=sum(r['result']=='Draw' for r in rows))
    for res,key in (('Lose','loss_profile'),('Win','win_profile')):
        e=[r for r in rows if r['result']==res and r['end']=='ELIMINATION']
        if not e:continue
        out[key]=dict(n=len(e),time_quartiles=q([r['t'] for r in e]),
            own_fighters_alive=dict(mean=round(st.fmean(r['own_f'] for r in e),2),dist=sorted(Counter(r['own_f'] for r in e).items())),
            opp_fighters_alive=dict(mean=round(st.fmean(r['opp_f'] for r in e),2),dist=sorted(Counter(r['opp_f'] for r in e).items())),
            winner_hit_rate_quartiles=q([r['winner_hr'] for r in e if r['winner_hr'] is not None]),
            before_600=sum(r['t']<600 for r in e))
    return out


def public_rows():
    rows=[]
    for g,p,r in po.load_rows().values():
        d=r['detail']
        if g not in RULE_ERA or po.seconds_per_step(d)!=1 or d['endReason']!='ELIMINATION' or r['result'] not in ('Win','Lose'):continue
        own=r['own'];opp='Blue' if own=='Red' else 'Red';t=d['step_count'];win=r['result']=='Win'
        ws=d['scores'][own if win else opp]
        rows.append(dict(src='public',arm=g,result=r['result'],end='ELIMINATION',t=t,
            own_f=int(d['numAlives'][own])-(1 if win else 0),opp_f=int(d['numAlives'][opp])-(0 if win else 1),winner_hr=(ws-0.6-po.bonus(t))/0.3))
    return rows


def local_rows(run_dir,select,perspective):
    """受理済みjobの試合。select(card)で選び、perspective(card)で「こちら側の色と腕」を返す。"""
    run=ROOT/run_dir;plan=json.load(open(run/'plan.json'));rows=[]
    for job in plan['jobs']:
        a=run/'accepted'/(job['id']+'.json')
        if not a.exists():continue
        rep=json.load(open(a));out=Path(rep['output_root'])
        for card in job['cards']:
            if not select(card):continue
            d,=json.load(open(out/'matches'/card['card_id']/'0/validation_results.json'))['details'].values()
            own,arm,opponent=perspective(card);opp='Blue' if own=='Red' else 'Red';g=d['diagnostics']
            s=float(d['scores'][own]);res='Draw' if s==.5 else 'Win' if s>.5 else 'Lose';win=res=='Win'
            w=own if win else opp
            hr=g['hit_counts'][w]/g['launched_missiles'][w] if g['launched_missiles'][w] else 0.0
            rows.append(dict(src=run_dir,arm=arm,opponent=opponent,result=res,end=d['endReason'],t=float(g['spent_time']),
                own_f=int(d['numAlives'][own])-(0 if res=='Lose' else 1),opp_f=int(d['numAlives'][opp])-(0 if res=='Win' else 1),winner_hr=hr if res!='Draw' else None))
    return rows


def main():
    pub=public_rows()
    v1=local_rows('experiments/2026-12-03_v1-screen',lambda c:True,lambda c:(c['color'],c['variant'],c['opponent']))
    flip=lambda c:('Blue' if c['color']=='Red' else 'Red','Q2','S3')
    h=[]
    for d in ('experiments/2026-12-01_s3-exploration','experiments/2026-12-02_s3-confirmation'):
        h+=local_rows(d,lambda c:c['block']=='H',flip)
    g=[]
    for d in ('experiments/2026-12-01_s3-exploration','experiments/2026-12-02_s3-confirmation'):
        g+=local_rows(d,lambda c:c['block']=='G',lambda c:(c['color'],c['variant'],c['opponent']))
    out=dict(note='diagnostic only; no decision uses these numbers',
        public_one_second=summarize(pub),
        public_one_second_by_arm={a:summarize([r for r in pub if r['arm']==a]) for a in sorted({r['arm'] for r in pub})},
        v1_benchmark_family=summarize(v1),
        v1_by_opponent={o:summarize([r for r in v1 if r['opponent']==o]) for o in sorted({r['opponent'] for r in v1})},
        v1_by_arm={a:summarize([r for r in v1 if r['arm']==a]) for a in sorted({r['arm'] for r in v1})},
        v1_jobs_included=sorted({p.stem for p in (ROOT/'experiments/2026-12-03_v1-screen/accepted').glob('*.json')}),
        q2_vs_s3_striker_H=summarize(h),
        q2_s3_vs_B26_A25_G={f'{a}|{o}':summarize([r for r in g if r['arm']==a and r['opponent']==o]) for a in ('Q2','S3') for o in ('B26','A25')})
    Path(__file__).with_name('diagnose.json').write_text(json.dumps(out,indent=1,ensure_ascii=False)+'\n')
    for k in ('public_one_second','v1_benchmark_family','q2_vs_s3_striker_H'):
        v=out[k];print(k,'n',v['n'],'W',v['win'],'L',v['lose'],'D',v['draw'])
        for key in ('loss_profile','win_profile'):
            if key in v:x=v[key];print('  ',key,x['n'],'t',x['time_quartiles'],'own_f',x['own_fighters_alive']['mean'],'opp_f',x['opp_fighters_alive']['mean'],'hr',x['winner_hit_rate_quartiles'],'<600',x['before_600'])
    for k,v in out['q2_s3_vs_B26_A25_G'].items():
        print(k,'n',v['n'],'W',v['win'],'L',v['lose'],'loss t',v.get('loss_profile',{}).get('time_quartiles'),'win t',v.get('win_profile',{}).get('time_quartiles'))


if __name__=='__main__':main()
