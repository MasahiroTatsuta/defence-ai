"""原票監査後の正規化行だけを扱う統計ゲート。native監査/起動許可の代替ではない。"""
import math
import statistics
from src.terminal_teacher_raw import SCORE_CONTRACT_ID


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


def estimate(values):
    if len(values)<2 or any(not math.isfinite(v) for v in values):raise ValueError('at least two finite seed differences required')
    mean=statistics.mean(values);se=statistics.stdev(values)/math.sqrt(len(values))
    return dict(n=len(values),mean=mean,se=se,p_one_sided_student=None if se==0 else student_upper(mean/se,len(values)-1))


def positive(x):
    return x['se']>0 and x['mean']>0 and x['mean']>=2*x['se'] and x['p_one_sided_student']<=.025


def negative(x):
    return x['mean']<0 and x['mean']<=-2*x['se']


def validate_design(expected,phase,stage):
    opponents=('B26',) if stage=='main' else ('H4','C0','A25','BenchMark')
    n=(20 if phase=='exploration' else 50) if stage=='main' else (5 if phase=='exploration' else 10)
    physical=[(c['seed'],c['opponent'],c['color'],c['variant']) for c in expected.values()]
    seeds={c['seed'] for c in expected.values()}
    required={(s,o,color,a) for s in seeds for o in opponents for color in ('Red','Blue') for a in ('R0','Ctrain','O1_raw')}
    if len(seeds)!=n or len(physical)!=len(set(physical)) or set(physical)!=required:raise ValueError('fixed seed/color/opponent/three-arm design differs')
    blocks={}
    for c in expected.values():blocks.setdefault(c['pair_id'],[]).append(c)
    for block in blocks.values():
        if len(block)!=3 or {c['position'] for c in block}!={1,2,3} or len({(c['seed'],c['opponent'],c['color']) for c in block})!=1:raise ValueError('incomplete fixed three-arm block')


def evaluate(rows,cards,route,phase,stage):
    if route!='O1_raw' or phase not in ('exploration','confirmation') or stage not in ('main','guard'):raise ValueError('explicit route/phase/stage required')
    expected={c['card_id']:c for c in cards if (c['route'],c['phase'],c['stage'])==(route,phase,stage)}
    if not expected:raise ValueError('empty plan')
    if len(expected)!=len([c for c in cards if (c['route'],c['phase'],c['stage'])==(route,phase,stage)]):raise ValueError('duplicate planned card')
    validate_design(expected,phase,stage)
    selected={}
    for row in rows:
        identity=row.get('card_id')
        if identity not in expected or identity in selected:raise ValueError('unexpected/duplicate card')
        for key in ('route','phase','stage','seed','opponent','color','variant','pair_id','position'):
            if row.get(key)!=expected[identity][key]:raise ValueError('card identity differs: '+key)
        if row.get('score_contract')!=SCORE_CONTRACT_ID:raise ValueError('raw得点契約が未照合')
        pin=row.get('raw_result_sha256','')
        if not isinstance(pin,str) or len(pin)!=64 or any(c not in '0123456789abcdef' for c in pin):raise ValueError('原票SHAが必要')
        score=row.get('score')
        if isinstance(score,bool) or not isinstance(score,(float,int)) or not math.isfinite(score) :raise ValueError('invalid score')
        if row.get('verified') is not True or row.get('error') is not None:raise ValueError('unverified/error row')
        selected[identity]=row
    if set(selected)!=set(expected):raise ValueError('missing fixed cards')
    scores={(r['seed'],r['opponent'],r['color'],r['variant']):r['score'] for r in selected.values()}
    opponents=('B26',) if stage=='main' else ('H4','C0','A25','BenchMark')
    contrasts=[('O1_raw','Ctrain'),('O1_raw','R0')]
    estimates={};checks={}
    def diff(candidate,control,ops,colors=('Red','Blue')):
        seeds=sorted({s for s,o,c,v in scores if o in ops})
        return estimate([statistics.mean(scores[s,o,c,candidate]-scores[s,o,c,control] for o in ops for c in colors) for s in seeds])
    for candidate,control in contrasts:
        name=candidate+'-'+control;mix=diff(candidate,control,opponents);estimates[name+'/mixture']=mix
        checks[name+'/primary_2SE_and_one_sided_p025' if stage=='main' else name+'/guard_mixture_nonnegative']=positive(mix) if stage=='main' else mix['mean']>=0
        for opponent in opponents:
            value=diff(candidate,control,(opponent,));estimates[name+'/'+opponent]=value
            checks[name+'/'+opponent+'/nonnegative']=value['mean']>=0
            for color in ('Red','Blue'):
                value=diff(candidate,control,(opponent,),(color,));estimates[name+'/'+opponent+'/'+color]=value
                checks[name+'/'+opponent+'/'+color+'/no_negative_2SE']=not negative(value)
    return dict(status='passed' if all(checks.values()) else 'not_passed',route=route,phase=phase,stage=stage,
        rows=len(selected),estimates=estimates,checks=checks,failed_checks=[k for k,v in checks.items() if not v],
        statistic_only_not_native_audit=True,student_t_assumptions_required=True)


def final_decision(reports,route):
    if len(reports)!=4 or {(r['phase'],r['stage']) for r in reports}!={('exploration','main'),('exploration','guard'),('confirmation','main'),('confirmation','guard')} or any(r['route']!=route for r in reports):raise ValueError('all four fixed gates required')
    return 'statistical_candidate_only_native_audit_and_final_zip_pending' if all(r['status']=='passed' for r in reports) else 'not_passed_no_adoption'
