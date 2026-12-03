"""V2の判定（design.md 4章、初回POST前に固定）。stdlibのみ。
記録 1件＝1試合：unit（0〜11）、arm（7腕）、opponent（HS3・HK2）、color（Red・Blue）、score（こちらの公式得点）、result（Win・Lose・Draw）、
end_time（秒）、end_reason（ELIMINATION・TIMEUP など）。各 (unit, arm, opponent, color) はちょうど1件。
(A) 較正：相手ごとに C1 水準・C2 時刻・C3 並び（S1a−R0 の向き）。そろった相手を「公開と合う相手」とする。
   C3 を t≥2.201 にしないのは検出力のため（12 unit で SE 約.08 に対し、公開の差から見込む得点の差は約.09、t≥2.201 の検出力は約2割）。
   Q1−E1 は公開でも28戦（p≈.06）で確かな並びでないので使わない（2026-12-03、初回POST前・V2のデータ0件の時点で改めた）。
(B) 選び直し：合う相手をすべて合わせて、L1−Q1・S3G−S3・S3−Q1 を unit の対で比べる（t の自由度11、境 2.201）。
(C) 判断：route を返す。"""
import math,statistics as st
ARMS=('R0','S1a','Q1','E1','S3','L1','S3G')
FROZEN=('R0','S1a','Q1','E1','S3','L1')
HUNTERS=('HS3','HK2')
COLORS=('Red','Blue')
UNITS=12
T_CRIT=2.201  # t分布 自由度11 両側5%
LEVEL=(0.20,0.55)
TIMING=(400.0,560.0)
PUBLIC_ONE_SECOND=dict(R0=dict(win=32,lose=116,draw=3),S1a=dict(win=71,lose=123,draw=0),Q1=dict(win=45,lose=65,draw=0),E1=dict(win=6,lose=22,draw=0),S3=dict(win=0,lose=6,draw=0),
                       note='S1a以降の規則の段の公開明細（1秒ごとの相手、全滅判定）。R0は12/01の診断の値（TIMEUPの分けを含む）',loss_time_median_s=460,rule_era_win_rate=0.359)
SELECTION=dict(B1_L1_minus_Q1=('L1','Q1'),B2_S3G_minus_S3=('S3G','S3'),B3_S3_minus_Q1=('S3','Q1'))
GUARD_BASE={'L1':'Q1','S3G':'S3'}


def check_records(records):
    seen=set()
    for r in records:
        assert r['arm'] in ARMS and r['opponent'] in HUNTERS and r['color'] in COLORS and r['unit'] in range(UNITS),r
        assert r['result'] in ('Win','Lose','Draw') and 0<=r['score']<=1 and math.isfinite(r['end_time']) and r['end_time']>=0
        assert (r['result']=='Draw')==(r['score']==.5) and (r['result']=='Win')==(r['score']>.5)
        k=(r['unit'],r['arm'],r['opponent'],r['color']);assert k not in seen,k;seen.add(k)
    assert len(seen)==UNITS*len(ARMS)*len(HUNTERS)*len(COLORS)


def win_value(r):
    return {'Win':1.0,'Draw':0.5,'Lose':0.0}[r['result']]


def cell(records):
    """(unit, arm, opponent) → 2色の得点の平均"""
    acc={}
    for r in records:acc.setdefault((r['unit'],r['arm'],r['opponent']),[]).append(r['score'])
    assert all(len(v)==2 for v in acc.values())
    return {k:sum(v)/2 for k,v in acc.items()}


def paired(c,a,b,opponents):
    """unitごとに、相手（opponents）と2色の平均の差 a−b。平均・SE・t"""
    diffs=[st.fmean(c[(u,a,o)]-c[(u,b,o)] for o in opponents) for u in range(UNITS)]
    m=st.fmean(diffs);se=st.stdev(diffs)/math.sqrt(len(diffs))
    t=m/se if se>0 else (math.inf if m>0 else -math.inf if m<0 else 0.0)
    return dict(a=a,b=b,opponents=list(opponents),mean=m,se=se,t=t,n_units=len(diffs),diffs=diffs)


def verdict(p):
    return 'helps' if p['t']>=T_CRIT else 'hurts' if p['t']<=-T_CRIT else 'unclear'


def calibrate(records,c,h):
    rows=[r for r in records if r['opponent']==h]
    lv=[win_value(r) for r in rows if r['arm'] in ('S1a','Q1')]
    level=sum(lv)/len(lv)
    losses=[r['end_time'] for r in rows if r['arm'] in FROZEN and r['result']=='Lose' and r['end_reason']=='ELIMINATION']
    timing=st.median(losses) if losses else None
    order1=paired(c,'S1a','R0',(h,));order2=paired(c,'Q1','E1',(h,))
    C1=LEVEL[0]<=level<=LEVEL[1]
    C2=timing is not None and TIMING[0]<=timing<=TIMING[1]
    C3=order1['mean']>0
    return dict(C1_level=dict(S1a_Q1_win_rate=level,n=len(lv),range=list(LEVEL),holds=C1),
                C2_timing=dict(median_escort_lost_s=timing,n_losses=len(losses),range=list(TIMING),holds=C2),
                C3_order=dict(S1a_minus_R0={k:order1[k] for k in ('mean','se','t')},holds=C3,Q1_minus_E1_reference_only={k:order2[k] for k in ('mean','se','t')}),
                consistent=C1 and C2 and C3)


def levels(records):
    out={}
    for a in ARMS:
        for h in HUNTERS:
            rows=[r for r in records if r['arm']==a and r['opponent']==h]
            lost=sorted(r['end_time'] for r in rows if r['result']=='Lose' and r['end_reason']=='ELIMINATION')
            out[f'{a}|{h}']=dict(n=len(rows),win=sum(r['result']=='Win' for r in rows),lose=sum(r['result']=='Lose' for r in rows),draw=sum(r['result']=='Draw' for r in rows),
                                 score_mean=st.fmean(r['score'] for r in rows),win_rate=st.fmean(win_value(r) for r in rows),
                                 escort_lost_time_median=(st.median(lost) if lost else None))
    return out


def judge(records):
    check_records(records)
    c=cell(records)
    cal={h:calibrate(records,c,h) for h in HUNTERS}
    good=tuple(h for h in HUNTERS if cal[h]['consistent'])
    descriptive={name:{scope:{k:v for k,v in paired(c,a,b,opps).items() if k!='diffs'} for scope,opps in (('HS3',('HS3',)),('HK2',('HK2',)),('both',HUNTERS))}
                 for name,(a,b) in SELECTION.items()}
    selection={}
    if good:
        for name,(a,b) in SELECTION.items():
            p=paired(c,a,b,good);selection[name]=dict({k:v for k,v in p.items()},verdict=verdict(p))
    if not good:
        route='no_consistent_hunter';base=None
    else:
        helps=[g for g,name in (('L1','B1_L1_minus_Q1'),('S3G','B2_S3G_minus_S3')) if selection[name]['verdict']=='helps']
        if helps:
            route='guard_helps'
            if len(helps)==1:guard=helps[0]
            else:
                v3=selection['B3_S3_minus_Q1']['verdict']
                if v3=='helps':guard='S3G'
                elif v3=='hurts':guard='L1'
                else:
                    m={g:st.fmean(c[(u,g,o)] for u in range(UNITS) for o in good) for g in ('L1','S3G')}
                    guard='S3G' if m['S3G']>m['L1'] else 'L1'
            base=dict(guard_arm=guard,base=GUARD_BASE[guard])
        else:
            route='guard_no_help';base=None
    flags=dict(S3_hurts_vs_consistent_hunters=bool(good) and selection['B3_S3_minus_Q1']['verdict']=='hurts')
    return dict(calibration=cal,consistent_hunters=list(good),selection=selection,descriptive=descriptive,levels=levels(records),
                decision=dict(route=route,next_base=base,**flags),public_one_second=PUBLIC_ONE_SECOND,
                thresholds=dict(T_CRIT=T_CRIT,LEVEL=list(LEVEL),TIMING=list(TIMING)))


def _self_test():
    import random
    def make(effect,hunter_level,loss_t,s1a_gap,q1_e1,s3g_gap=0.0):
        rnd=random.Random(5);recs=[]
        for u in range(UNITS):
            for a in ARMS:
                for h in HUNTERS:
                    for col in COLORS:
                        base=hunter_level[h]+{'R0':-s1a_gap,'S1a':0.0,'Q1':0.02,'E1':0.02-q1_e1,'S3':0.0,'L1':0.02+effect,'S3G':s3g_gap}[a]+rnd.gauss(0,0.04)
                        win=rnd.random()<base
                        s=min(0.95,max(0.05,0.75 if win else 0.2)+rnd.gauss(0,0.01))
                        recs.append(dict(unit=u,arm=a,opponent=h,color=col,score=s,result='Win' if s>.5 else 'Lose',end_time=loss_t+rnd.gauss(0,30),end_reason='ELIMINATION'))
        return recs
    # 合う相手が2つ、L1が効く
    r=judge(make(0.30,dict(HS3=0.38,HK2=0.30),470,0.25,0.05))
    assert r['consistent_hunters']==['HS3','HK2'],r['calibration']
    assert r['selection']['B1_L1_minus_Q1']['verdict']=='helps' and r['decision']['route']=='guard_helps' and r['decision']['next_base']['base']=='Q1',r['decision']
    # 時刻が合わない（遅い）→ 合う相手なし
    r=judge(make(0.30,dict(HS3=0.38,HK2=0.30),700,0.25,0.05))
    assert r['consistent_hunters']==[] and r['decision']['route']=='no_consistent_hunter'
    # 水準が合わない（こちらが勝ちすぎ）→ 合う相手なし
    r=judge(make(0.0,dict(HS3=0.9,HK2=0.9),470,0.05,0.05))
    assert r['decision']['route']=='no_consistent_hunter'
    # 並びが合わない（S1a≦R0）
    r=judge(make(0.0,dict(HS3=0.38,HK2=0.38),470,-0.2,0.05))
    assert r['decision']['route']=='no_consistent_hunter'
    # Q1−E1 は参考だけ（E1がQ1より上でも較正は変わらない）
    r=judge(make(0.0,dict(HS3=0.38,HK2=0.38),470,0.25,-0.3))
    assert r['consistent_hunters']==['HS3','HK2'] and r['calibration']['HS3']['C3_order']['Q1_minus_E1_reference_only']['mean']<0
    # 合う相手があり、守りは効かない
    r=judge(make(0.0,dict(HS3=0.38,HK2=0.38),470,0.25,0.05))
    assert r['decision']['route']=='guard_no_help',r['selection']
    # S3Gだけが効く
    r=judge(make(0.0,dict(HS3=0.38,HK2=0.38),470,0.25,0.05,s3g_gap=0.30))
    assert r['decision']['route']=='guard_helps' and r['decision']['next_base']=={'guard_arm':'S3G','base':'S3'},r['decision']
    # 記録の欠け・重複は例外
    recs=make(0.0,dict(HS3=0.38,HK2=0.38),470,0.25,0.05)
    for bad in (recs[:-1],recs+[recs[0]]):
        try:judge(bad);raise SystemExit('bad records accepted')
        except AssertionError:pass
    print('V2 judge self-test passed')


if __name__=='__main__':_self_test()
