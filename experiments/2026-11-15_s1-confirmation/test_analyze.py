"""判定式の模擬データ検査（対戦結果は使わない）。"""
import random,sys
import analyze
allk=[(o,c) for o in('B26','A25') for c in('Red','Blue')]
def mk(red,blue,sd=.18,seed=1,b26=0,n=45):
    r=random.Random(seed)
    return {f'C{i}':{(o,c):(red if c=='Red' else blue)+(b26 if o=='B26' else -b26)+r.gauss(0,sd) for o,c in allk} for i in range(n)}
rows=[dict(R0=.4,S1a=.6)]
cases=[('both_colors_improve',dict(red=.19,blue=.05),'A_'),('no_effect',dict(red=0,blue=0),'stop'),('blue_negative_red_strong',dict(red=.25,blue=-.06),'B_'),
 ('blue_negative_red_weak',dict(red=.02,blue=-.06),'stop'),('one_opponent_negative',dict(red=.1,blue=.1,b26=-.15),'stop'),('blue_small_positive',dict(red=.2,blue=.08,seed=3),'A_'),('blue_slightly_negative',dict(red=.2,blue=.03,seed=3),'B_')]
for name,args,exp in cases:
    o=analyze.judge(mk(**args),rows);s=o['summary']
    print(name,o['verdict'],'t=%.2f Red t=%.2f Blue=%.3f'%(s['combined']['t'],s['Red']['t'],s['Blue']['mean_diff']))
    assert o['verdict'].startswith(exp),name
    assert not (o['route_A'] and o['route_B'])
assert analyze.judge({f'C{i}':{k:0.0 for k in allk} for i in range(45)},rows)['verdict']=='stop_S1_keep_R0'
# 合算は有意でもBlueが負ならAにならない／Blueが非負でRedだけ強くてもBは評価しない
o=analyze.judge(mk(red=.25,blue=-.06),rows);assert o['primary_t_pass'] and not o['route_A']
for bad in (mk(.1,.1,n=44),{**mk(.1,.1),'C0':{('B26','Red'):.1}}):
    try:analyze.judge(bad,rows)
    except AssertionError:continue
    sys.exit('incomplete data accepted')
print('passed')
