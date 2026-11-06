"""既存stdlib Student上側確率。新規分布依存なし。"""
import math

def _fraction(a,b,x):
    tiny=1e-300;eps=3e-14;qab=a+b;qap=a+1;qam=a-1
    c=1.;d=1.-qab*x/qap
    if abs(d)<tiny:d=tiny
    d=1/d;h=d
    for m in range(1,401):
        m2=2*m;aa=m*(b-m)*x/((qam+m2)*(a+m2))
        d=1+aa*d;c=1+aa/c
        if abs(d)<tiny:d=tiny
        if abs(c)<tiny:c=tiny
        d=1/d;h*=d*c
        aa=-(a+m)*(qab+m)*x/((a+m2)*(qap+m2))
        d=1+aa*d;c=1+aa/c
        if abs(d)<tiny:d=tiny
        if abs(c)<tiny:c=tiny
        d=1/d;delta=d*c;h*=delta
        if abs(delta-1)<eps:return h
    raise ArithmeticError('incomplete beta did not converge')

def _ibeta(a,b,x):
    if x<=0:return 0.
    if x>=1:return 1.
    factor=math.exp(math.lgamma(a+b)-math.lgamma(a)-math.lgamma(b)+a*math.log(x)+b*math.log1p(-x))
    if x<(a+1)/(a+b+2):return factor*_fraction(a,b,x)/a
    return 1-factor*_fraction(b,a,1-x)/b

def student_upper(t,df):
    if df<=0 or not math.isfinite(t):raise ValueError('finite t and positive degrees of freedom required')
    if t<0:return 1-student_upper(-t,df)
    return min(1.,max(0.,.5*_ibeta(df/2,.5,df/(df+t*t))))
