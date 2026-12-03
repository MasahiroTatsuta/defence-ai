"""J2（judge.py）の検査。stdlibのみ。t の臨界値は t 分布の密度の数値積分で独立に計算して照合する。
模擬の記録で、M・部分群・判定を、この検査内で独立に書いた式と照合し、記録の欠け・重複・形の誤りを拒否することを確かめる。
CONFIG の3つの形（2相手、HS3だけ、HK2だけ）と、2つの組（S3G/G2H、L1/L1H）で行う。"""
import itertools,json,math,random,statistics as st
import judge as J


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


def records(config,n,effect=0.0,slow_effect=None,h_effect=0.0,red_bias=0.0,seed=1,noise=0.08,drop=None,dup=False):
    cfg=J.check_config(config);rnd=random.Random(seed);out=[]
    slow_effect=effect if slow_effect is None else slow_effect
    for u in range(n):
        seeds={'S':900000+u,'U':950000+u}   # 模擬のseed（予約したseedの数値は書かない）
        for o in cfg['hunters']+J.SLOW:
            for c in J.COLORS:
                for s in (cfg['hunter_slots'] if o in cfg['hunters'] else ('S',)):
                    base=min(.95,max(.05,.45+rnd.gauss(0,.2)))
                    eff=(effect if o in cfg['hunters'] else slow_effect)+(red_bias if c=='Red' else -red_bias)
                    cand=min(1.,max(0.,base+eff+rnd.gauss(0,noise)))
                    for v,sc in ((cfg['base'],base),(cfg['cand'],cand)):
                        out.append(dict(block='G',unit=u,slot=s,seed=seeds[s],opponent=o,color=c,variant=v,score=sc,hit_rate=rnd.uniform(.1,.5),opponent_hit_rate=rnd.uniform(.1,.5)))
        for c in J.COLORS:
            out.append(dict(block='H',unit=u,slot='S',seed=seeds['S'],opponent=cfg['base'],color=c,variant=cfg['cand'],score=min(1.,max(0.,.5+h_effect+rnd.gauss(0,.15))),hit_rate=.3,opponent_hit_rate=.3))
    if drop is not None:out.pop(drop)
    if dup:out.append(dict(out[0]))
    return out


def independent_M(recs,config):
    cfg=J.check_config(config);by=[]
    for u in sorted({r['unit'] for r in recs}):
        g={(r['opponent'],r['color'],r['slot'],r['variant']):r['score'] for r in recs if r['unit']==u and r['block']=='G'}
        hd=[g[(o,c,s,cfg['cand'])]-g[(o,c,s,cfg['base'])] for o in cfg['hunters'] for c in J.COLORS for s in cfg['hunter_slots']]
        sd=[g[(o,c,'S',cfg['cand'])]-g[(o,c,'S',cfg['base'])] for o in J.SLOW for c in J.COLORS]
        by.append(.64*sum(hd)/len(hd)+.36*sum(sd)/len(sd))
    return by


def main():
    n=0
    for df,want in ((29,J.T_975[29]),(39,J.T_975[39])):
        got=t_ppf(.975,df);assert abs(got-want)<6e-5,(df,got,want);n+=1
    assert J.UNITS=={'exploration':30,'confirmation':40} and J.WEIGHTS=={'hunters':.64,'slow':.36} and J.MARGIN==.02 and J.GUARD_SE==2.;n+=1
    configs=[dict(base='S3G',cand='G2H',hunters=('HS3','HK2')),dict(base='S3G',cand='G2H',hunters=('HS3',)),dict(base='L1',cand='L1H',hunters=('HK2',)),dict(base='L1',cand='L1H',hunters=('HS3','HK2'))]
    for config in configs:
        for stage in ('exploration','confirmation'):
            units=J.UNITS[stage]
            recs=records(config,units,effect=.06,seed=3)
            assert len(recs)==18*units;n+=1
            table=J.unit_table(recs,units,config)
            assert all(abs(a['M']-b)<1e-12 for a,b in zip(table,independent_M(recs,config)));n+=1
            r=J.judge_stage(recs,stage,config,120.,11800.)
            m=independent_M(recs,config);mean=st.mean(m);se=st.stdev(m)/math.sqrt(len(m))
            assert abs(r['M']['mean']-mean)<1e-12 and abs(r['M']['se']-se)<1e-12 and abs(r['lower_95']-(mean-J.T_975[units-1]*se))<1e-12;n+=1
            assert r['verdict']=='superior',r['verdict'];n+=1
            # 仕組みの確認が欠けると、効果があっても stop
            assert J.judge_stage(recs,stage,config,39.9,11800.)['verdict']=='stop_G2' and J.judge_stage(recs,stage,config,120.,9999.)['verdict']=='stop_G2';n+=1
            # 効果0は noninferior（下限が −0.02 以上）か stop、効果 −0.06 は stop
            r0=J.judge_stage(records(config,units,effect=0.,seed=5,noise=.02),stage,config,120.,11800.)
            assert r0['verdict'] in ('noninferior','stop_G2') and (r0['verdict']=='noninferior')==(r0['lower_95']>=-.02 and all(r0['guard_ok'].values()));n+=1
            assert J.judge_stage(records(config,units,effect=-.06,seed=6),stage,config,120.,11800.)['verdict']=='stop_G2';n+=1
            # 歯止め：速攻型で大きく効いても、B26・A25 で大きく悪いと stop（Mが正でも）
            rb=J.judge_stage(records(config,units,effect=.15,slow_effect=-.12,seed=7,noise=.03),stage,config,120.,11800.)
            assert not rb['guard_ok']['B26_A25'] and rb['verdict']=='stop_G2',rb['guards']['B26_A25'];n+=1
            # 歯止め：Hで大きく負けると stop
            rh=J.judge_stage(records(config,units,effect=.08,h_effect=-.2,seed=8),stage,config,120.,11800.)
            assert not rh['guard_ok']['H_vs_base'] and rh['verdict']=='stop_G2';n+=1
            # 歯止め：色の偏り（赤で大きく良く、青で大きく悪い）
            rc=J.judge_stage(records(config,units,effect=.0,red_bias=.15,seed=9,noise=.03),stage,config,120.,11800.)
            assert not rc['guard_ok']['Blue'] and rc['verdict']=='stop_G2';n+=1
            # 記録の欠け・重複は例外
            for bad in (records(config,units,drop=5),records(config,units,dup=True)):
                try:J.judge_stage(bad,stage,config,120.,11800.);raise AssertionError('bad records accepted')
                except ValueError:n+=1
    # 形の誤り：未知の相手、速攻型1つのときの slot U が無い、B26 に slot U、Hの相手が土台でない、組の取り違え、相手の順
    config=dict(base='S3G',cand='G2H',hunters=('HS3',))
    good=records(config,30)
    def bad_with(fn):
        recs=[dict(r) for r in good];fn(recs);
        try:J.judge_stage(recs,'exploration',config,120.,11800.);return False
        except ValueError:return True
    assert bad_with(lambda R:R[0].update(opponent='BMF'));n+=1
    assert bad_with(lambda R:[r.update(slot='S') for r in R if r['slot']=='U']);n+=1
    assert bad_with(lambda R:next(r for r in R if r['opponent']=='B26').update(slot='U'));n+=1
    assert bad_with(lambda R:next(r for r in R if r['block']=='H').update(opponent='S3'));n+=1
    assert bad_with(lambda R:R[0].update(variant='S3'));n+=1
    assert bad_with(lambda R:R[0].update(score=1.2));n+=1
    assert bad_with(lambda R:R[0].update(score=math.nan));n+=1
    assert bad_with(lambda R:next(r for r in R if r['slot']=='U').update(seed=next(r for r in R if r['slot']=='S')['seed']));n+=1   # u_u を s_u と同じにする（seedの数値は書かない：seed監査の対象）
    for bad in (dict(base='S3G',cand='L1H',hunters=('HS3',)),dict(base='S3',cand='G2H',hunters=('HS3',)),dict(base='S3G',cand='G2H',hunters=('HK2','HS3')),dict(base='S3G',cand='G2H',hunters=()),dict(base='S3G',cand='G2H')):
        try:J.check_config(bad);raise AssertionError(bad)
        except ValueError:n+=1
    assert J.final_label('superior','noninferior')=='noninferior' and J.final_label('noninferior','superior')=='noninferior' and J.final_label('superior','superior')=='superior';n+=1
    try:J.final_label('superior','maybe');raise AssertionError
    except ValueError:n+=1
    print(json.dumps(dict(status='passed',checks=n)))
    return n


if __name__=='__main__':main()
