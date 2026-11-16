"""judge.py の検査（合成データ）。python3 -B test_judge.py"""
import math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import judge as J

def build(n_jobs,arms,g,h):
    """g(arm,job,opp,color)=Gブロックの（腕−S1a）、h(arm,k,color)=Hブロックの（得点−0.5）。kはHのseedの通し番号。"""
    rows=[]
    for j in range(n_jobs):
        s,u=10000+j,20000+j
        for o in J.G_OPPONENTS:
            for c in J.COLORS:
                rows.append(dict(block='G',job=j,seed=s,opponent=o,color=c,variant='S1a',score=.5))
                for a in arms:rows.append(dict(block='G',job=j,seed=s,opponent=o,color=c,variant=a,score=.5+g(a,j,o,c)))
        for k,seed in ((2*j,s),(2*j+1,u)):
            for c in J.COLORS:
                for a in arms:rows.append(dict(block='H',job=j,seed=seed,opponent='S1a',color=c,variant=a,score=.5+h(a,k,c)))
    return rows
sign=lambda i:1 if i%2==0 else -1
def h_with_t(t,n,amp=.1):
    """±ampを交互に足したとき、n個の平均のtがちょうどtになる平均値。"""
    return t*amp*math.sqrt(n/(n-1))/math.sqrt(n)
def raises(fn):
    try:fn()
    except ValueError:return True
    return False

def main():
    E=lambda g,h:J.judge_exploration(build(20,J.ARMS,g,h))
    noise_g=lambda a,j,o,c:.1*sign(j);noise_h=lambda a,k,c:.1*sign(k)
    # 1. 効果なし → 打ち切り
    r=E(noise_g,noise_h);assert r['verdict']=='stop_S2' and abs(r['summary']['S2a']['H']['mean'])<1e-12 and r['summary']['S2a']['H']['n']==40 and r['summary']['S2a']['G']['n']==20
    # 2. S2bだけHが強い → A:S2b
    r=E(noise_g,lambda a,k,c:(.2 if a=='S2b' else 0)+.1*sign(k));assert r['verdict']=='A:S2b' and r['path_A']=={'S2a':False,'S2b':True,'S2c':False}
    # 3. 両方強い → Hの平均が大きい方
    r=E(noise_g,lambda a,k,c:(.25 if a=='S2a' else .2)+.1*sign(k));assert r['verdict']=='A:S2a' and all(r['path_A'].values())
    # 4. Holm（3腕）：1番目が2.502未満なら、以降が閾値以上でも通さない。途中で落ちたら後ろも通さない
    m=lambda t:h_with_t(t,40);H3=lambda ta,tb,tc:(lambda a,k,c:m(dict(S2a=ta,S2b=tb,S2c=tc)[a])+.1*sign(k))
    r=E(noise_g,H3(2.45,2.40,2.10));assert r['verdict']=='stop_S2' and abs(r['summary']['S2a']['H']['t']-2.45)<1e-9 and r['holm_order']==['S2a','S2b','S2c']
    r=E(noise_g,H3(2.55,2.40,2.10));assert r['path_A']=={'S2a':True,'S2b':True,'S2c':True} and r['verdict']=='A:S2a'
    r=E(noise_g,H3(2.55,2.40,2.00));assert r['path_A']=={'S2a':True,'S2b':True,'S2c':False}
    r=E(noise_g,H3(2.55,2.20,2.10));assert r['path_A']=={'S2a':True,'S2b':False,'S2c':False}
    r=E(noise_g,H3(2.10,2.40,2.60));assert r['holm_order']==['S2c','S2b','S2a'] and r['path_A']=={'S2a':True,'S2b':True,'S2c':True} and r['verdict']=='A:S2c'
    # 5. Hは強いがGが悪い → 歯止めで不通過
    r=E(lambda a,j,o,c:(-.2 if a=='S2b' else 0)+.1*sign(j),lambda a,k,c:(.2 if a=='S2b' else 0)+.1*sign(k))
    assert r['verdict']=='stop_S2' and r['H_significant']['S2b'] and not r['guards']['S2b']['G_ge_minus_1SE']
    # 5b. 片方の相手だけ大きく悪い（合算は−1SE以上でもB26が−2SE以下）
    r=E(lambda a,j,o,c:((-.12 if o=='B26' else .12) if a=='S2b' else 0)+.02*sign(j),lambda a,k,c:(.2 if a=='S2b' else 0)+.1*sign(k))
    assert r['guards']['S2b']['G_ge_minus_1SE'] and not r['guards']['S2b']['B26_gt_minus_2SE'] and r['verdict']=='stop_S2'
    # 6. 経路B：Gが強くHは0
    r=E(lambda a,j,o,c:(.2 if a=='S2a' else 0)+.1*sign(j),noise_h);assert r['verdict']=='B:S2a' and r['path_B']=={'S2a':True,'S2b':False,'S2c':False}
    # 6b. Gが強くてもHが負なら経路Bも不通過
    r=E(lambda a,j,o,c:(.2 if a=='S2a' else 0)+.1*sign(j),lambda a,k,c:-.05+.1*sign(k));assert r['verdict']=='stop_S2'
    # 7. AとBが両方いる → Aを優先
    r=E(lambda a,j,o,c:(.2 if a=='S2a' else 0)+.1*sign(j),lambda a,k,c:(.2 if a=='S2b' else 0)+.1*sign(k));assert r['verdict']=='A:S2b' and r['path_B']['S2a']
    # 8. 欠損・重複・非有限・相手違いは判定しない
    rows=build(20,J.ARMS,noise_g,noise_h)
    assert raises(lambda:J.judge_exploration(rows[:-1])) and raises(lambda:J.judge_exploration(rows+[rows[0]]))
    assert raises(lambda:J.judge_exploration([dict(r,score=math.nan) if i==5 else r for i,r in enumerate(rows)]))
    assert raises(lambda:J.judge_exploration(build(19,J.ARMS,noise_g,noise_h)))
    assert raises(lambda:J.judge_exploration([dict(r,opponent='B26') if r['block']=='H' and i%28==20 else r for i,r in enumerate(rows)]))
    # 9. 追試
    C=lambda arm,path,g,h:J.judge_confirmation(build(45,(arm,),g,h),arm,path)
    r=C('S2b','A',noise_g,lambda a,k,c:.1+.1*sign(k));assert r['passed'] and r['verdict']=='to_actual_ZIP7:S2b' and r['summary']['H']['n']==90 and r['summary']['G']['n']==45
    r=C('S2b','A',noise_g,lambda a,k,c:h_with_t(1.9,90)+.1*sign(k));assert not r['passed'] and not r['checks']['H_t']
    r=C('S2b','A',lambda a,j,o,c:-.1+.1*sign(j),lambda a,k,c:.1+.1*sign(k));assert not r['passed'] and not r['checks']['G_ge_minus_1SE']
    r=C('S2a','B',lambda a,j,o,c:.1+.1*sign(j),noise_h);assert r['passed']
    r=C('S2a','B',lambda a,j,o,c:.1+.1*sign(j),lambda a,k,c:-.1+.1*sign(k));assert not r['passed'] and not r['checks']['H_ge_minus_1SE']
    assert raises(lambda:J.judge_confirmation(build(45,J.ARMS,noise_g,noise_h),'S2a','A')) and raises(lambda:J.judge_confirmation(build(44,('S2a',),noise_g,noise_h),'S2a','A'))
    print('judge tests passed')
if __name__=='__main__':main()
