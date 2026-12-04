"""V3 の集計と判断（design.md 3章、初回POST前に固定。以後は閾値・戦数・式を変えない）。stdlibのみ。
records：1試合ごとの dict(unit, arm, opponent, color, score, result, end_time)。score はこちらの公式得点（0〜1）、
result は 'Win'/'Lose'/'Draw'（こちらから見た結果）、end_time は終了時刻（秒）。
mechanism：dict(t1_matches, t1_applied_rows)。T1の腕の試合数と、その全試合で t1 の記録が applied の行の合計（Hostが t1_reference で全行を照合した後の値）。"""
import math,statistics
ARMS=('L2','G2H','T1','L1H')
OPPONENTS=('BMR',)
COLORS=('Red','Blue')
UNITS=16
T_CRIT=2.131   # t(15) 両側5%（test_judge.py で t 分布の密度の数値積分から独立に照合）
MIN_T1_ROWS_PER_MATCH=10.0   # 仕組みの確認 M1：T1の腕で、T1が当たった行の1試合平均（診断Aの見込みは対BMRで53行/試合以上）
WIN={'Win':1.0,'Draw':0.5,'Lose':0.0}
ROUTES=('G2H_collapses_T1_fixes','G2H_collapses','G2H_ok_T1_helps','G2H_ok')


def check_records(records):
    keys=set()
    for r in records:
        assert r['arm'] in ARMS and r['opponent'] in OPPONENTS and r['color'] in COLORS
        assert isinstance(r['unit'],int) and not isinstance(r['unit'],bool) and 0<=r['unit']<UNITS
        assert r['result'] in WIN and isinstance(r['score'],float) and math.isfinite(r['score']) and 0.0<=r['score']<=1.0
        assert isinstance(r['end_time'],float) and math.isfinite(r['end_time']) and r['end_time']>=0
        assert (r['result']=='Draw')==(r['score']==.5) and (r['result']=='Win')==(r['score']>.5)
        k=(r['unit'],r['arm'],r['opponent'],r['color']);assert k not in keys,k;keys.add(k)
    assert len(keys)==UNITS*len(ARMS)*len(OPPONENTS)*len(COLORS)


def cell(records,value):
    """unit×腕ごとの2色の平均（相手はBMRだけ）"""
    out={}
    for r in records:out.setdefault((r['unit'],r['arm']),[]).append(value(r))
    assert all(len(v)==2 for v in out.values()) and len(out)==UNITS*len(ARMS)
    return {k:sum(v)/2 for k,v in out.items()}


def paired(c,a,b):
    """腕a−腕b の unit ごとの差。平均・SE・t・分類（better：t≥T_CRIT、worse：t≤−T_CRIT、ほかは unclear）"""
    d=[c[(u,a)]-c[(u,b)] for u in range(UNITS)]
    m=statistics.fmean(d);se=statistics.stdev(d)/math.sqrt(UNITS)
    t=(m/se if se>0 else (math.inf if m>0 else -math.inf if m<0 else 0.0))
    return dict(mean=m,se=se,t=t,verdict=('better' if t>=T_CRIT else 'worse' if t<=-T_CRIT else 'unclear'),diffs=d)


def judge(records,mechanism):
    check_records(records)
    n=mechanism['t1_matches'];rows=mechanism['t1_applied_rows']
    assert n==UNITS*len(COLORS) and isinstance(rows,int) and not isinstance(rows,bool) and rows>=0
    s=cell(records,lambda r:r['score']);w=cell(records,lambda r:WIN[r['result']])
    c1=paired(s,'G2H','L2');c2=paired(s,'T1','G2H');c3=paired(s,'T1','L2');c4=paired(s,'L1H','L2')
    per=rows/n;m1=per>=MIN_T1_ROWS_PER_MATCH
    if not m1:t1='mechanism_failed'
    elif c2['verdict']=='better':t1='T1_helps'
    elif c2['verdict']=='worse':t1='T1_hurts'
    else:t1='unclear'
    collapse=c1['verdict']=='worse'
    if collapse and t1=='T1_helps' and c3['verdict']!='worse':route='G2H_collapses_T1_fixes'
    elif collapse:route='G2H_collapses'
    elif t1=='T1_helps':route='G2H_ok_T1_helps'
    else:route='G2H_ok'
    assert route in ROUTES
    levels={a:dict(score=statistics.fmean(s[(u,a)] for u in range(UNITS)),win=statistics.fmean(w[(u,a)] for u in range(UNITS))) for a in ARMS}
    return dict(decision=dict(route=route,C1_G2H_vs_L2=c1['verdict'],T1=t1,C3_T1_vs_L2=c3['verdict'],C4_L1H_vs_L2=c4['verdict'],
                              M1=dict(t1_applied_rows_per_match=per,threshold=MIN_T1_ROWS_PER_MATCH,passed=m1)),
                pairs=dict(C1_G2H_minus_L2=c1,C2_T1_minus_G2H=c2,C3_T1_minus_L2=c3,C4_L1H_minus_L2=c4),levels=levels,
                constants=dict(UNITS=UNITS,T_CRIT=T_CRIT,MIN_T1_ROWS_PER_MATCH=MIN_T1_ROWS_PER_MATCH))
