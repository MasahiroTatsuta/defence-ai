"""SPR adapter の手元検査。新しい対戦0、POST0。native互換性は Kaggle の先頭jobの記録で確かめる。
stub の世界は LCD の検査（experiments/2026-12-13_lcd-source/test_agent.py、その中の LCR・HG・PD の stub）をそのまま読み込み、1つの Agent に行を時間順に流す。
(1) 旗 SPRINT=False：LCD の adapter（LCD の候補ZIPと同一bytes、LCD の旗）と行動・判断が完全一致（'spr' の記録も無い）。
(2) 旗 SPR（LCD の旗＋SPRINT=True）：各行の行動・判断が、LCD の adapter の同じ行の行動・判断に、この検査の中で独立に書いた SPR を当てたものと一致する。
    独立に書いたもの：働く行（HR の gate なら race、gate でなく200秒未満なら early）、役（1つ目の S1 の突破役なら primary）、2機目を除く行（守り役・P1/L1/PD）、
    避ける航跡（相手護衛でない・高度10,500m以上・速さ400m/s以上・100km以内。航跡の値は stub の表から直接）、避ける角度（最接近の距離を複素数で計算）、
    機体基準の turn の番号（stub の機首の方位から）、pitch の番号（高度の誤差の段、上昇の遅れの間で10,000m未満なら変えない）。
    2つ目の S1（突破役2機）は参照の StrikerSwitch(2) を adapter の合法の入力の写しで進める（S1 の参照は既存の検査で確かめた同一bytes）。
避ける角度の同点（差1m以内）は＋側（左右対称の場面で計算の丸めに依らない）。
(3) 変異（決める時刻190秒・突破役1機・避けない・避ける向きの逆・遅れを無視・守り役を除かない・高い機体の境10,000→9,000m・押し込む距離70→60km）を必ず検出する。
出力 local_checks.json。"""
import contextlib,copy,importlib.util,itertools,math,sys,types,zipfile
from collections import Counter
from pathlib import Path
HERE0=Path(__file__).resolve().parent
LCD_SOURCE=HERE0.parent/'2026-12-13_lcd-source'
sys.modules.pop('common',None)
sys.path.insert(0,str(LCD_SOURCE))
_spec=importlib.util.spec_from_file_location('lcd_test_agent',LCD_SOURCE/'test_agent.py');L=importlib.util.module_from_spec(_spec);sys.modules['lcd_test_agent']=L;_spec.loader.exec_module(L)
sys.path.remove(str(LCD_SOURCE));sys.modules.pop('common',None)
sys.path.insert(0,str(HERE0))
from common import HERE,ROOT,save,sha
assert HERE==HERE0
R=L.R;H=L.H;E=R.E;T=H.T;TR=H.TR;F=float
_pkg=types.ModuleType('spr_test');_pkg.__path__=[str(HERE/'helpers')];sys.modules['spr_test']=_pkg
import spr_test.s1_adapter as adapter
import spr_test.spr_reference as spr
from lcd_test.s1_reference import StrikerSwitch
lcd=L.adapter
assert Path(adapter.__file__).parent==HERE/'helpers' and Path(lcd.__file__).parent==LCD_SOURCE/'helpers'
assert zipfile.ZipFile(LCD_SOURCE/'LCD_candidate.zip').read('s1_adapter.py')==(LCD_SOURCE/'helpers/s1_adapter.py').read_bytes()
LCD_FLAGS=dict(L.LCD_FLAGS)
SPR_FLAGS=dict(LCD_FLAGS,SPRINT=True)
TURN_DEG=(-45,-30,-15,-10,-5,0,5,10,15,30,45)
# SPR の時間の並び：200秒の境（199・200・201）、引き金＋59・60・61秒、避ける航跡の組（境の高度・3次元の速さ・護衛らしい高い航跡）
SPR_TIMELINES={
  'spr_edge':[(F(0),()),(F(100),('HF',)),(F(199),('HF_EDGE','E_A')),(F(200),('HF',)),(F(201),()),(F(400),('HF_3D',))],
  'spr_race':[(F(0),('HF_MID',)),(F(150),('HF','L_A','L_B')),(F(180),('HF','HF_3D')),(F(209),('HF',)),(F(210),('HF_MID','E_B')),(F(211),('HF',)),
              (F(300),('HF','HF_EDGE','HF_LOWALT')),(F(640),('HF',))],
  'spr_threats':[(F(0),('HF','HF_MID','HF_EDGE')),(F(50),('HF','HF_3D','ESC_HF')),(F(120),('HF_SLOW','HF_380','HF_LOWALT')),(F(190),('HF','E_C'))]}
TL=dict(L.TL,**SPR_TIMELINES)
SET_A=set(L.SET_A)|set(SPR_TIMELINES)
CAP=[]


def set_flags(mod,flags):
    for k,v in flags.items():setattr(mod,k,v)


@contextlib.contextmanager
def capture():
    """adapter の SPR の段の入力（合法の入力の写し・その行の判断・行動）を記録する（行動・判断は変えない）。"""
    orig=adapter._sprint
    def f(agent,snapshot,decision,action,my_motion):
        CAP.append((snapshot,copy.deepcopy(decision),dict(action)))
        return orig(agent,snapshot,decision,action,my_motion)
    adapter._sprint=f
    try:yield
    finally:adapter._sprint=orig


def indep_threats(own_p,keys):
    out=[]
    for k in keys:
        p,v=TR[k]
        if not all(math.isfinite(x) for x in (*p,*v)) or H.indep_escort(p,v):continue
        if -p[2]>=10500. and math.sqrt(v[0]**2+v[1]**2+v[2]**2)>=400. and math.dist(own_p,p)<=100000.:out.append((p,v))
    return out


def indep_min_cpa(own_p,speed,b,threats):
    u=complex(speed*math.cos(b),speed*math.sin(b));best=math.inf
    for p,v in threats:
        r=complex(p[0]-own_p[0],p[1]-own_p[1]);w=complex(v[0],v[1])-u;ww=abs(w)**2
        tau=0. if ww<=1e-9 else min(90.,max(0.,-(r.real*w.real+r.imag*w.imag)/ww))
        best=min(best,abs(r+w*tau))
    return best


def indep_cand(own_p,own_v,bearing,threats):
    sp=max(math.hypot(own_v[0],own_v[1]),300.)
    return {o:indep_min_cpa(own_p,sp,bearing+math.radians(o),threats) for o in (0.,15.,-15.,30.,-30.,45.,-45.)}


def rule_offset(dist,threats,cand):
    """避ける角度の規則（この検査の中で独立に書いたもの）を、与えた距離・最接近の距離の表に当てる。"""
    if dist<=70000.:return 0.,'press'
    if not threats:return 0.,'no threat'
    for m in (0.,15.,30.,45.):
        side=[o for o in cand if abs(o)==m];top=max(cand[o] for o in side)
        pick=max(o for o in side if cand[o]>=top-1.)      # 1m 以内は同点で＋
        if cand[pick]>=30000.:return pick,('clear' if m==0. else 'avoid')
    top=max(cand.values())
    return sorted((o for o in cand if cand[o]>=top-1.),key=lambda o:(abs(o),-o))[0],'best effort'


def indep_turn(b,yaw,original):
    rel=math.remainder(b-yaw,2*math.pi)
    errs=[abs(math.radians(d)-rel) for d in TURN_DEG];m=min(errs)
    ties=[i for i,e in enumerate(errs) if e-m<=1e-12]
    return (original if original in ties else ties[0]),rel


def expect_row(sw,snap,d_in,a_in,case,keys,rec):
    """独立の期待値：(SPR の turn, pitch, 記録の要点) か、変えない理由。"""
    own,layout,alt,yaw=case
    if snap is None:return None,'no legal snapshot'
    t,own_name,friends,escort,enemies,own_mws=snap
    assert own_name==own
    second=sw.step(*snap)
    gated=(d_in.get('hr') or {}).get('gated') is True
    phase='race' if gated else ('early' if t<200. else None)
    if phase is None:return None,'inactive'
    if second['strikers'] is None or own not in second['strikers']:return None,'not a sprint striker'
    role='primary' if d_in.get('strikers') and own in d_in['strikers'] else 'second'
    if second['intervenes'] is not True or second['mode'] not in ('STRIKE','SEARCH'):return None,'S1 not intervening'
    if role=='second':
        if (d_in.get('l1') or {}).get('guard')==own:return None,'guard'
        for k in ('p1','l1','pd'):
            if (d_in.get(k) or {}).get('applied'):return None,'another turn rule: '+k
    x,y,_=T.LAYOUTS[layout][own];altitude=10000. if alt is None else alt;own_p=(float(x),float(y),-altitude)
    target=second['target'];dist=math.hypot(target[0]-own_p[0],target[1]-own_p[1])
    threats=indep_threats(own_p,keys)
    cand=indep_cand(own_p,(300.,0.,0.),second['bearing'],threats) if threats else None
    # 境（目標点まで70km・最接近30km・同点1m）の丸めに依らないように：adapter の記録の値が独立の計算と 1e-6 以内で一致することを確かめ、
    # 規則（独立に書いたもの）は記録の値に当てる。記録が無い・形が違うときは独立の値に当てる（記録の値の不一致として検出される）。
    rd=rec.get('target_distance') if isinstance(rec,dict) else None
    rc=rec.get('cpa_by_offset') if isinstance(rec,dict) else None
    use_d=rd if isinstance(rd,float) and abs(rd-dist)<=1e-6 else dist
    use_c=cand
    if cand is not None and isinstance(rc,list) and len(rc)==7 and all(abs(a-cand[o])<=1e-6 for o,a in rc):use_c={o:a for o,a in rc}
    if cand is None:use_c=None
    off,why=rule_offset(use_d,threats,use_c if use_d>70000. and threats else None)
    turn,rel=indep_turn(second['bearing']+math.radians(off),yaw,int(a_in['turn']))
    delay=gated and t<d_in['hr']['trigger_time']+60.
    pitch=int(a_in['pitch']) if (delay and altitude<10000.) else R.PITCH_DEG.index(int(R.indep_command(altitude)))
    return dict(turn=turn,pitch=pitch,offset=off,why=why,cand=cand,phase=phase,role=role,delay=delay,rel=rel,threats=len(threats),dist=dist,altitude=altitude),'sprint'


def cases():
    for name in TL:
        for alt,layout,own,mws,(yaw,angle),action in itertools.product(R.ALTS if name in SET_A else (None,),H.LAYOUTS,('F1','F2','F3','F4'),
                                                                      ('none','ahead_left10'),R.E.GEOMS,H.ACTIONS):
            yield name,alt,layout,own,mws,yaw,angle,action


def sweep(mutation=None):
    c=Counter()
    for name,alt,layout,own,mws,yaw,angle,action in cases():
        tl=TL[name]
        set_flags(lcd,LCD_FLAGS);want=R.run(lcd,own,tl,mws,yaw,angle,layout,action,alt)
        set_flags(adapter,SPR_FLAGS);CAP.clear()
        # 変異を先に当て、capture をその外側に置く（capture が apply_turn から渡された本当の入力を記録し、期待値はそこから独立に計算する。
        # 逆の順では guard_too のように入力を書き換える変異が、書き換えた入力のまま記録されて検出できない）
        with (mutation() if mutation else contextlib.nullcontext()),capture():
            got=R.run(adapter,own,tl,mws,yaw,angle,layout,action,alt)
        assert len(CAP)==len(tl),(name,len(CAP))
        sw=StrikerSwitch(2)
        for i,((gr,gd),(wr,wd),(t,keys),(snap,d_in,a_in)) in enumerate(zip(got,want,tl,CAP)):
            exp,why=expect_row(sw,snap,d_in,a_in,(own,layout,alt,yaw),keys,gd.get('spr'))
            er=dict(wr);ed=copy.deepcopy(wd)
            rec=gd.get('spr');key=(name,alt,layout,own,mws,yaw,angle,action['turn'],i)
            ok=rec is not None and not str(rec.get('reason')).startswith('invalid')
            if exp is not None:
                if exp['turn']!=int(wr['turn']) or exp['pitch']!=int(wr['pitch']):
                    er['turn']=exp['turn'];er['pitch']=exp['pitch'];ed['applied_turn']=exp['turn']
                ok=ok and rec['reason']=='sprint' and rec['phase']==exp['phase'] and rec['role']==exp['role'] and rec['delay']==exp['delay'] \
                   and rec['applied_turn']==exp['turn'] and rec['applied_pitch']==exp['pitch'] and rec['threats']==exp['threats'] \
                   and rec['avoid_reason']==exp['why'] and abs(rec['body_relative_bearing']-exp['rel'])<=1e-9 and abs(rec['target_distance']-exp['dist'])<=1e-6 \
                   and rec['applied']==(exp['turn']!=int(a_in['turn']) or exp['pitch']!=int(a_in['pitch']))
                ok=ok and rec['offset_deg']==exp['offset']
                if ok and exp['why'] in ('press','no threat'):ok=rec['cpa_by_offset'] is None and rec['min_cpa'] is None
                elif ok:
                    ok=isinstance(rec['cpa_by_offset'],list) and len(rec['cpa_by_offset'])==7 and \
                       all(abs(a-exp['cand'][o])<=1e-6 for o,a in rec['cpa_by_offset']) and rec['min_cpa']==dict(map(tuple,rec['cpa_by_offset']))[rec['offset_deg']]
            else:
                ok=ok and rec['reason']==why and rec['applied'] is False
            gd2={k:v for k,v in gd.items() if k!='spr'}
            ok=ok and gr==er and gd2==ed
            if mutation:
                if not ok:return 'detected'
                continue
            assert ok,(key,why,exp and {k:exp[k] for k in ('turn','pitch','offset','why','phase','role','delay')},rec,
                       {k:(gr.get(k),er.get(k)) for k in set(gr)|set(er) if gr.get(k)!=er.get(k)},[k for k in set(gd2)|set(ed) if gd2.get(k)!=ed.get(k)])
            c['rows']+=1
            if exp is None:c['kept: '+why]+=1;continue
            c['sprint_rows']+=1;c['phase_'+exp['phase']]+=1;c['role_'+exp['role']]+=1;c['avoid_'+exp['why']]+=1
            c['turn_changed']+=exp['turn']!=int(a_in['turn']);c['pitch_changed']+=exp['pitch']!=int(a_in['pitch'])
            c['offset_nonzero']+=exp['offset']!=0.;c['delay_low_kept']+=bool(exp['delay'] and exp['altitude']<10000.)
            c['delay_high_held']+=bool(exp['delay'] and exp['altitude']>=10000.);c['boundary_199']+=t==199.;c['second_applied']+=exp['role']=='second' and rec['applied']
        c['sequences']+=1
    return 'not detected' if mutation else dict(c)


def flag_off_equal():
    n=0
    for name,layout,own,mws in itertools.product(TL,('A','D','E','F'),('F1','F2','F3','F4'),('none','ahead_left10')):
        yaw,angle=R.E.GEOMS[n%3];action=H.ACTIONS[n%2];alt=R.ALTS[n%4]
        set_flags(lcd,LCD_FLAGS);set_flags(adapter,dict(LCD_FLAGS,SPRINT=False))
        a=R.run(adapter,own,TL[name],mws,yaw,angle,layout,action,alt);b=R.run(lcd,own,TL[name],mws,yaw,angle,layout,action,alt)
        assert a==b and all('spr' not in d for _,d in a),(name,layout,own,mws);n+=1
    return n


patched=R.patched


def _no_avoid():
    return patched(spr,choose_offset=lambda own_p,own_v,b,d,threats:dict(offset_deg=0.,min_cpa=None,cpa_by_offset=None,reason='no threat'))


def _flip_avoid():
    orig=spr.choose_offset
    def f(*a):
        r=orig(*a);return dict(r,offset_deg=-r['offset_deg'])
    return patched(spr,choose_offset=f)


def _ignore_delay():
    return patched(adapter,RAID_STRIKER_CLIMB_DELAY_S=None)


def _guard_too():
    orig=adapter._sprint
    def f(agent,snapshot,decision,action,my_motion):
        d=dict(decision)
        if d.get('l1'):d['l1']=dict(d['l1'],guard=None)
        out,rec=orig(agent,snapshot,d,action,my_motion)
        return out,rec
    return patched(adapter,_sprint=f)


MUTATIONS={'decide_190':lambda:patched(spr,DECIDE_S=190.),'one_striker':lambda:patched(spr,STRIKERS=1),'no_avoid':_no_avoid,'flip_avoid':_flip_avoid,
           'ignore_delay':_ignore_delay,'guard_too':_guard_too,'high_9000':lambda:patched(spr,HIGH_M=9000.),'press_60km':lambda:patched(spr,PRESS_M=60000.)}


def main():
    got=sweep()
    for k in ('phase_early','phase_race','role_primary','role_second','avoid_avoid','avoid_best effort','avoid_press','avoid_no threat','avoid_clear',
              'turn_changed','pitch_changed','offset_nonzero','delay_low_kept','delay_high_held','boundary_199','second_applied','kept: inactive','kept: guard'):
        assert got.get(k,0)>0,(k,got)
    off=flag_off_equal()
    mut={}
    for k,m in MUTATIONS.items():
        mut[k]=sweep(m);assert mut[k]=='detected',(k,mut[k])
    ref=zipfile.ZipFile(LCD_SOURCE/'LCD_candidate.zip')
    other=all(p.read_bytes()==ref.read(p.name) for p in (HERE/'helpers').glob('*.py') if p.name not in ('s1_adapter.py','s1_arm.py','spr_reference.py'))
    assert other
    save(HERE/'local_checks.json',dict(status='passed',sweep=got,flag_off_sequences=off,mutations=mut,other_helpers_equal_LCD=other,
         adapter_sha256=sha(HERE/'helpers/s1_adapter.py'),spr_reference_sha256=sha(HERE/'helpers/spr_reference.py'),test_sha256=sha(Path(__file__)),
         lcd_adapter_sha256=sha(LCD_SOURCE/'helpers/s1_adapter.py'),
         not_checked='native behaviour on Kaggle; checked by the first job of the screen (record consistency and the undo to LCD)',posts=0))
    print('passed',got,'off',off,mut)


if __name__=='__main__':main()
