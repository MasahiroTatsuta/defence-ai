"""V3 の judge.py の検査。stdlibのみ。t の臨界値は t 分布の密度の数値積分で独立に計算して照合する。seedの数値は書かない。"""
import itertools,json,math,random,statistics as st
import judge as J


def t_cdf(x,df):
    """t分布の累積分布（密度の台形＋Simpson積分）"""
    c=math.gamma((df+1)/2)/(math.sqrt(df*math.pi)*math.gamma(df/2))
    f=lambda u:c*(1+u*u/df)**(-(df+1)/2)
    n=200000;h=x/n;s=f(0)+f(x)
    for i in range(1,n):s+=(4 if i%2 else 2)*f(i*h)
    return .5+s*h/3


def make(scores,rng=None):
    """scores：腕→unit→(赤の得点, 青の得点)。得点から結果を決める"""
    out=[]
    for a in J.ARMS:
        for u in range(J.UNITS):
            for color,sc in zip(J.COLORS,scores[a][u]):
                res='Draw' if sc==.5 else 'Win' if sc>.5 else 'Lose'
                out.append(dict(unit=u,arm=a,opponent='BMR',color=color,score=float(sc),result=res,end_time=600.0))
    if rng:rng.shuffle(out)
    return out


def base(level,noise,rng):
    return [(min(1.,max(0.,level+rng.uniform(-noise,noise))),min(1.,max(0.,level+rng.uniform(-noise,noise)))) for _ in range(J.UNITS)]


def scenario(levels,seed=1,noise=.1):
    rng=random.Random(seed);common=[rng.uniform(-.1,.1) for _ in range(J.UNITS)]
    return {a:[(min(1.,max(0.,levels[a]+common[u]+rng.uniform(-noise,noise))),min(1.,max(0.,levels[a]+common[u]+rng.uniform(-noise,noise)))) for u in range(J.UNITS)] for a in J.ARMS}


def main():
    n=0
    # 臨界値：t(15) の両側5%
    df=J.UNITS-1;p=t_cdf(J.T_CRIT,df);assert abs(p-.975)<5e-4,(p);assert t_cdf(J.T_CRIT-.01,df)<.975<t_cdf(J.T_CRIT+.01,df);n+=1
    mech=lambda rows_per_match:dict(t1_matches=J.UNITS*2,t1_applied_rows=int(round(rows_per_match*J.UNITS*2)))
    # 経路：4つすべてが出る
    cases={'G2H_collapses_T1_fixes':(dict(L2=.85,G2H=.55,T1=.85,L1H=.85),50),'G2H_collapses':(dict(L2=.85,G2H=.55,T1=.55,L1H=.85),50),
           'G2H_ok_T1_helps':(dict(L2=.6,G2H=.6,T1=.9,L1H=.6),50),'G2H_ok':(dict(L2=.8,G2H=.8,T1=.8,L1H=.8),50)}
    for route,(lv,rows) in cases.items():
        r=J.judge(make(scenario(lv),random.Random(3)),mech(rows))
        assert r['decision']['route']==route,(route,r['decision']);n+=1
    # 仕組みの確認 M1：行が足りなければ T1 は 'mechanism_failed'（得点が上でも T1_helps にしない）
    r=J.judge(make(scenario(dict(L2=.85,G2H=.55,T1=.85,L1H=.85))),mech(9.9))
    assert r['decision']['T1']=='mechanism_failed' and r['decision']['route']=='G2H_collapses' and not r['decision']['M1']['passed'];n+=1
    r=J.judge(make(scenario(dict(L2=.85,G2H=.55,T1=.85,L1H=.85))),mech(10.0));assert r['decision']['M1']['passed'] and r['decision']['T1']=='T1_helps';n+=1
    # T1がL2より有意に悪ければ、G2Hが崩れてT1が直しても 'G2H_collapses_T1_fixes' にしない
    r=J.judge(make(scenario(dict(L2=.95,G2H=.35,T1=.65,L1H=.95),noise=.02)),mech(50))
    assert r['decision']['C3_T1_vs_L2']=='worse' and r['decision']['T1']=='T1_helps' and r['decision']['route']=='G2H_collapses',r['decision'];n+=1
    # 差・SE・t を独立に計算して照合
    sc=scenario(dict(L2=.7,G2H=.6,T1=.65,L1H=.72),seed=9);r=J.judge(make(sc),mech(30))
    for key,(a,b) in dict(C1_G2H_minus_L2=('G2H','L2'),C2_T1_minus_G2H=('T1','G2H'),C3_T1_minus_L2=('T1','L2'),C4_L1H_minus_L2=('L1H','L2')).items():
        d=[sum(sc[a][u])/2-sum(sc[b][u])/2 for u in range(J.UNITS)];m=st.fmean(d);se=st.stdev(d)/math.sqrt(J.UNITS)
        got=r['pairs'][key];assert abs(got['mean']-m)<1e-12 and abs(got['se']-se)<1e-12 and abs(got['t']-m/se)<1e-9;n+=1
    for a in J.ARMS:
        assert abs(r['levels'][a]['score']-st.fmean(x for u in range(J.UNITS) for x in sc[a][u]))<1e-12;n+=1
    # 境界：t がちょうど T_CRIT なら better、ちょうど −T_CRIT なら worse（式の向き）
    c={(u,'A'):0.0 for u in range(J.UNITS)}
    d=[1.0 if u%2 else -1.0 for u in range(J.UNITS)];m=st.fmean(d);se=st.stdev(d)/math.sqrt(J.UNITS)
    shift=J.T_CRIT*se
    for u in range(J.UNITS):c[(u,'B')]=d[u]+shift
    got=J.paired(c,'B','A');assert abs(got['t']-J.T_CRIT)<1e-9;n+=1
    # 記録の不備は例外
    good=make(scenario(dict(L2=.7,G2H=.7,T1=.7,L1H=.7)))
    bads=[good[:-1],good+[good[0]],[dict(good[0],arm='S3')]+good[1:],[dict(good[0],opponent='BMF')]+good[1:],[dict(good[0],score=1.5)]+good[1:],
          [dict(good[0],score=.5,result='Win')]+good[1:],[dict(good[0],unit=J.UNITS)]+good[1:],[dict(good[0],unit=True)]+good[1:],[dict(good[0],end_time=math.nan)]+good[1:],
          [dict(good[0],color='Green')]+good[1:]]
    for bad in bads:
        try:J.judge(bad,mech(30));raise AssertionError('accepted a bad record set')
        except (AssertionError,KeyError,TypeError) as e:
            assert str(e)!='accepted a bad record set';n+=1
    for bad_mech in (dict(t1_matches=J.UNITS*2-1,t1_applied_rows=10),dict(t1_matches=J.UNITS*2,t1_applied_rows=-1),dict(t1_matches=J.UNITS*2,t1_applied_rows=1.5),dict(t1_matches=J.UNITS*2,t1_applied_rows=True)):
        try:J.judge(good,bad_mech);raise AssertionError('accepted a bad mechanism')
        except AssertionError as e:assert str(e)!='accepted a bad mechanism';n+=1
    # 定数
    assert J.ARMS==('L2','G2H','T1','L1H') and J.OPPONENTS==('BMR',) and J.UNITS==16 and J.MIN_T1_ROWS_PER_MATCH==10.0;n+=1
    print(json.dumps(dict(status='passed',checks=n,T_CRIT=J.T_CRIT,t_cdf_at_T_CRIT=p)))


if __name__=='__main__':main()
