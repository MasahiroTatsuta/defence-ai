"""V1 の集計と判断（design.md 4章、初回POST前に固定）。
records：1試合ごとの dict(unit, arm, opponent, color, score, result, end_time)。
score はこちらの公式得点（0〜1）、result は 'Win'/'Lose'/'Draw'（こちらから見た結果）、end_time は終了時刻（秒）。"""
import math,statistics
ARMS=('R0','S1a','Q1','E1','S3','L1')
OPPONENTS=('BMF','BMR','BMA')
COLORS=('Red','Blue')
UNITS=12
T_CRIT=2.201  # t(11) 両側5%
PUBLIC_ONE_SECOND=dict(R0=dict(win=32,lose=116,draw=3),S1a=dict(win=71,lose=123,draw=6),Q1=dict(win=45,lose=65,draw=2),E1=dict(win=6,lose=22,draw=2),S3=dict(win=0,lose=6,draw=0))
WIN={'Win':1.0,'Draw':0.5,'Lose':0.0}


def check_records(records):
    keys=set()
    for r in records:
        assert r['arm'] in ARMS and r['opponent'] in OPPONENTS and r['color'] in COLORS and 0<=r['unit']<UNITS
        assert r['result'] in WIN and isinstance(r['score'],float) and 0.0<=r['score']<=1.0 and math.isfinite(r['end_time'])
        k=(r['unit'],r['arm'],r['opponent'],r['color']);assert k not in keys,k;keys.add(k)
    assert len(keys)==UNITS*len(ARMS)*len(OPPONENTS)*len(COLORS)


def cell(records,value):
    """unit×腕×相手ごとの2色の平均"""
    out={}
    for r in records:out.setdefault((r['unit'],r['arm'],r['opponent']),[]).append(value(r))
    assert all(len(v)==2 for v in out.values())
    return {k:sum(v)/2 for k,v in out.items()}


def paired(c,a,b,opponents):
    """腕a−腕b の unit ごとの差（相手は opponents の平均）。平均・SE・t"""
    d=[statistics.fmean(c[(u,a,o)] for o in opponents)-statistics.fmean(c[(u,b,o)] for o in opponents) for u in range(UNITS)]
    m=statistics.fmean(d);se=statistics.stdev(d)/math.sqrt(UNITS)
    return dict(mean=m,se=se,t=(m/se if se>0 else (math.inf if m>0 else -math.inf if m<0 else 0.0)),diffs=d)


def judge(records):
    check_records(records)
    s=cell(records,lambda r:r['score']);w=cell(records,lambda r:WIN[r['result']])
    groups={o:(o,) for o in OPPONENTS};groups['pooled']=OPPONENTS
    out=dict(calibration={},selection={},levels={},public_one_second=PUBLIC_ONE_SECOND)
    for g,ops in groups.items():
        a1=paired(s,'S1a','R0',ops);a2=paired(s,'Q1','E1',ops);a3=paired(s,'Q1','S3',ops)
        ok=a1['t']>=T_CRIT and a2['mean']>=0 and a3['mean']>=0
        out['calibration'][g]=dict(A1_S1a_minus_R0=a1,A2_Q1_minus_E1=a2,A3_Q1_minus_S3=a3,consistent_with_public=ok)
        sel={}
        for name,a in (('B1_L1_minus_Q1','L1'),('B2_S3_minus_Q1','S3')):
            p=paired(s,a,'Q1',ops);p['verdict']='helps_vs_one_second' if p['t']>=T_CRIT else 'hurts_vs_one_second' if p['t']<=-T_CRIT else 'unclear'
            sel[name]=p
        out['selection'][g]=sel
        out['levels'][g]={a:dict(score=statistics.fmean(s[(u,a,o)] for u in range(UNITS) for o in ops),win=statistics.fmean(w[(u,a,o)] for u in range(UNITS) for o in ops)) for a in ARMS}
    pooled=out['calibration']['pooled']['consistent_with_public'];l1=out['selection']['pooled']['B1_L1_minus_Q1']['verdict'];s3=out['selection']['pooled']['B2_S3_minus_Q1']['verdict']
    if not pooled:route='proxy_inconsistent'
    elif l1=='helps_vs_one_second':route='consistent_L1_helps'
    else:route='consistent_no_arm_helps'
    out['decision']=dict(route=route,S3_hurts_vs_one_second=(s3=='hurts_vs_one_second'),L1=l1,S3=s3)
    return out


if __name__=='__main__':
    import random
    # 模擬：S1a>R0、Q1≥E1・S3、L1がQ1より上 → consistent_L1_helps。得点の並びを崩すと経路が変わることを確かめる
    def sim(bias,seed=1):
        rnd=random.Random(seed);rec=[]
        for u in range(UNITS):
            base=rnd.uniform(-.1,.1)
            for a in ARMS:
                for o in OPPONENTS:
                    for c in COLORS:
                        x=min(1.0,max(0.0,.45+base+bias[a]+rnd.gauss(0,.08)))
                        rec.append(dict(unit=u,arm=a,opponent=o,color=c,score=float(x),result='Win' if x>.5 else 'Lose',end_time=500.0))
        return rec
    good=dict(R0=-.15,S1a=0,Q1=.02,E1=-.05,S3=-.03,L1=.12)
    assert judge(sim(good))['decision']['route']=='consistent_L1_helps'
    assert judge(sim(dict(good,L1=.02)))['decision']['route']=='consistent_no_arm_helps'
    assert judge(sim(dict(good,R0=.05)))['decision']['route']=='proxy_inconsistent'
    assert judge(sim(dict(good,S3=-.2)))['decision']['S3_hurts_vs_one_second']
    bad=sim(good);bad.pop()
    try:judge(bad);raise SystemExit('missing record not rejected')
    except AssertionError:pass
    dup=sim(good);dup[-1]=dict(dup[-2])
    try:judge(dup);raise SystemExit('duplicate not rejected')
    except AssertionError:pass
    print('judge self-test passed')
