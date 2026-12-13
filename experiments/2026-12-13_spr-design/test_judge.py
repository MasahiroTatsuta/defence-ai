"""SPRの判定 J3（judge.py）の検査（LCD の J3 の検査と同じ項目、候補と仕組みの確認〈SPR の4つ〉だけ替えたもの）。stdlibのみ。t の臨界値は t 分布の密度の数値積分で独立に計算して照合する。
模擬の記録で、M・部分群・判定を、この検査内で独立に書いた式と照合し、記録の欠け・重複・形の誤りを拒否することを確かめる。"""
import json,math,random,statistics as st
import judge as J
OK=dict(sprint_match_rate=.98,sprint_applied_per_match=150.,sprint_altitude_median_m=11800.,hunter_race_rate=.85)


def t_cdf(x,df,n=20000):
    """t分布の累積（0からxまでの密度をSimpsonで積分）。"""
    c=math.exp(math.lgamma((df+1)/2)-math.lgamma(df/2))/math.sqrt(df*math.pi)
    f=lambda u:c*(1+u*u/df)**(-(df+1)/2)
    h=x/n;s=f(0)+f(x)+sum((4 if i%2 else 2)*f(i*h) for i in range(1,n))
    return .5+s*h/3


def t_ppf(p,df):
    lo,hi=0.,10.
    for _ in range(80):
        mid=(lo+hi)/2
        if t_cdf(mid,df)<p:lo=mid
        else:hi=mid
    return (lo+hi)/2


def records(n,effect=0.0,bmr_effect=None,slow_effect=None,h_effect=0.0,red_bias=0.0,seed=1,noise=0.08,drop=None,dup=False):
    rnd=random.Random(seed);out=[]
    bmr_effect=effect if bmr_effect is None else bmr_effect
    slow_effect=effect if slow_effect is None else slow_effect
    for u in range(n):
        s=900000+u   # 模擬のseed（予約したseedの数値は書かない）
        for o in ('HS3','HK2','BMR','B26','A25'):
            for c in ('Red','Blue'):
                base=min(.95,max(.05,.45+rnd.gauss(0,.2)))
                eff=(effect if o in ('HS3','HK2') else bmr_effect if o=='BMR' else slow_effect)+(red_bias if c=='Red' else -red_bias)
                cand=min(1.,max(0.,base+eff+rnd.gauss(0,noise)))
                for v,sc in (('LC',base),('SPR',cand)):
                    out.append(dict(block='G',unit=u,seed=s,opponent=o,color=c,variant=v,score=sc,hit_rate=rnd.uniform(.1,.5),opponent_hit_rate=rnd.uniform(.1,.5)))
        for c in ('Red','Blue'):
            out.append(dict(block='H',unit=u,seed=s,opponent='LC',color=c,variant='SPR',score=min(1.,max(0.,.5+h_effect+rnd.gauss(0,.15))),hit_rate=.3,opponent_hit_rate=.3))
    if drop is not None:out.pop(drop)
    if dup:out.append(dict(out[0]))
    return out


def independent_M(recs):
    by=[]
    for u in sorted({r['unit'] for r in recs}):
        g={(r['opponent'],r['color'],r['variant']):r['score'] for r in recs if r['unit']==u and r['block']=='G'}
        diff=lambda os:[g[(o,c,'SPR')]-g[(o,c,'LC')] for o in os for c in ('Red','Blue')]
        h,b,s=diff(('HS3','HK2')),diff(('BMR',)),diff(('B26','A25'))
        by.append(.32*sum(h)/len(h)+.32*sum(b)/len(b)+.36*sum(s)/len(s))
    return by


def main():
    n=0
    for df,want in ((29,J.T_975[29]),(39,J.T_975[39])):
        got=t_ppf(.975,df);assert abs(got-want)<6e-5,(df,got,want);n+=1
    assert J.UNITS=={'exploration':30,'confirmation':40} and J.WEIGHTS=={'hunters':.32,'bmr':.32,'slow':.36} and abs(sum(J.WEIGHTS.values())-1)<1e-12;n+=1
    assert J.MARGIN==.02 and J.GUARD_SE==2. and J.MIN_SPRINT_MATCH_RATE==.9 and J.MIN_SPRINT_APPLIED_PER_MATCH==20. and J.MIN_SPRINT_ALTITUDE_M==9000. and J.MIN_HUNTER_RACE_RATE==.6 and J.OPPONENTS==('HS3','HK2','BMR','B26','A25');n+=1
    for stage in ('exploration','confirmation'):
        units=J.UNITS[stage]
        recs=records(units,effect=.06,seed=3)
        assert len(recs)==22*units;n+=1
        table=J.unit_table(recs,units)
        assert all(abs(a['M']-b)<1e-12 for a,b in zip(table,independent_M(recs)));n+=1
        r=J.judge_stage(recs,stage,OK)
        m=independent_M(recs);mean=st.mean(m);se=st.stdev(m)/math.sqrt(len(m))
        assert abs(r['M']['mean']-mean)<1e-12 and abs(r['M']['se']-se)<1e-12 and abs(r['lower_95']-(mean-J.T_975[units-1]*se))<1e-12;n+=1
        assert r['verdict']=='superior',r['verdict'];n+=1
        # 仕組みの確認：3つのどれかが欠けると、効果があっても stop。境界ちょうどは満たす
        for key,low,edge in (('sprint_match_rate',.8999,.9),('sprint_applied_per_match',19.99,20.),('sprint_altitude_median_m',8999.9,9000.),('hunter_race_rate',.5999,.6)):
            assert J.judge_stage(recs,stage,dict(OK,**{key:low}))['verdict']=='stop_SPR',key;n+=1
            assert J.judge_stage(recs,stage,dict(OK,**{key:edge}))['verdict']=='superior',key;n+=1
        assert J.judge_stage(recs,stage,dict(OK,sprint_altitude_median_m=None))['verdict']=='stop_SPR';n+=1
        # 効果0は noninferior（下限が −0.02 以上）か stop、効果 −0.06 は stop
        r0=J.judge_stage(records(units,effect=0.,seed=5,noise=.02),stage,OK)
        assert r0['verdict'] in ('noninferior','stop_SPR') and (r0['verdict']=='noninferior')==(r0['lower_95']>=-.02 and all(r0['guard_ok'].values()));n+=1
        assert J.judge_stage(records(units,effect=-.06,seed=6),stage,OK)['verdict']=='stop_SPR';n+=1
        # 歯止め：BMRで大きく悪いと stop（ほかで大きく良くても）
        rb=J.judge_stage(records(units,effect=.15,bmr_effect=-.15,slow_effect=.05,seed=7,noise=.03),stage,OK)
        assert not rb['guard_ok']['BMR'] and rb['verdict']=='stop_SPR',rb['guards']['BMR'];n+=1
        # 歯止め：B26・A25で大きく悪いと stop
        rs=J.judge_stage(records(units,effect=.15,slow_effect=-.12,seed=8,noise=.03),stage,OK)
        assert not rs['guard_ok']['B26_A25'] and rs['verdict']=='stop_SPR';n+=1
        # 歯止め：速攻型で大きく悪いと stop
        rh=J.judge_stage(records(units,effect=-.15,bmr_effect=.2,slow_effect=.05,seed=9,noise=.03),stage,OK)
        assert not rh['guard_ok']['hunters'] and rh['verdict']=='stop_SPR';n+=1
        # 歯止め：Hで大きく負けると stop
        rH=J.judge_stage(records(units,effect=.08,h_effect=-.2,seed=10),stage,OK)
        assert not rH['guard_ok']['H_vs_base'] and rH['verdict']=='stop_SPR';n+=1
        # 歯止め：色の偏り（赤で大きく良く、青で大きく悪い）
        rc=J.judge_stage(records(units,effect=.0,red_bias=.15,seed=11,noise=.03),stage,OK)
        assert not rc['guard_ok']['Blue'] and rc['verdict']=='stop_SPR';n+=1
        # 記録の欠け・重複は例外
        for bad in (records(units,drop=5),records(units,dup=True)):
            try:J.judge_stage(bad,stage,OK);raise AssertionError('bad records accepted')
            except ValueError:n+=1
    # 形の誤り：未知の相手、Hの相手がG2Hでない、腕の取り違え、得点の範囲外・非有限、unit内のseedの食い違い、unitの欠け
    good=records(30)
    def bad_with(fn):
        recs=[dict(r) for r in good];fn(recs)
        try:J.judge_stage(recs,'exploration',OK);return False
        except ValueError:return True
    assert bad_with(lambda R:R[0].update(opponent='BMF'));n+=1
    assert bad_with(lambda R:next(r for r in R if r['block']=='H').update(opponent='Q1'));n+=1
    assert bad_with(lambda R:R[0].update(variant='G2H'));n+=1
    assert bad_with(lambda R:next(r for r in R if r['block']=='H').update(variant='LC'));n+=1
    assert bad_with(lambda R:R[0].update(score=1.2));n+=1
    assert bad_with(lambda R:R[0].update(score=math.nan));n+=1
    assert bad_with(lambda R:R[3].update(seed=R[3]['seed']+1));n+=1
    assert bad_with(lambda R:[r.update(unit=30) for r in R if r['unit']==0]);n+=1
    for bad in (dict(OK,sprint_match_rate=math.nan),dict(OK,sprint_applied_per_match=math.inf),dict(OK,sprint_altitude_median_m=math.nan),
                dict(OK,sprint_match_rate=1.2),dict(OK,hunter_race_rate=-.1),{k:v for k,v in OK.items() if k!='sprint_applied_per_match'},{k:v for k,v in OK.items() if k!='hunter_race_rate'},dict(OK,hunter_race_rate=math.nan),dict(OK,extra=1.)):
        try:J.judge_stage(records(30),'exploration',bad);raise AssertionError('bad mechanism accepted: %r'%(bad,))
        except ValueError:n+=1
    # final_label：弱いほう
    assert J.final_label('superior','noninferior')=='noninferior' and J.final_label('noninferior','superior')=='noninferior' and J.final_label('superior','superior')=='superior';n+=1
    try:J.final_label('superior','stop_RCL');raise AssertionError('unknown verdict accepted')
    except ValueError:n+=1
    print(json.dumps(dict(status='passed',checks=n,t_975={str(df):round(t_ppf(.975,df),6) for df in (29,39)})))

if __name__=='__main__':main()
