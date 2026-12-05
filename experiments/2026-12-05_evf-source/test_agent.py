"""EVF adapter の手元検査。native互換性は別途Kaggle。stubの世界（配置・航跡・自機MWS）は EV1 の検査（experiments/2026-12-05_ev1-source/test_agent.py）のものを使う。
(1) deploy（apply_turn）：EVFの旗 on／off とも、E2 adapter（E2Lの候補ZIPと同一bytes）と返す行動・判断が完全一致する（L2・EVL・E2L・G2Hの旗の組）。
    旗 on なら agent._evf_memory に、deploy の時刻・自機MWSの有無・NN の turn・pitch・回避した行の turn・pitch が残る（独立の期待値と照合）。
(2) control（control_evasion）：deploy の後、同じ時刻・1秒後・2秒後の control で、自機MWSの組・機首の方位・NN の turn・pitch を総当たりにし、
    この検査の中で独立に書いた式（方向の和の逆向き＋evasion_turnTable[turn]、pitchTable[pitch]）と turn の決め方
    （deploy が回避していればその turn、していなければ最初の control の行で NN の turn に独立の EV1、次の deploy まで保つ）に一致する。
    deploy と同じ時刻・自機MWSが無い行・方向の和が退化した行では dstDir を変えない。
(3) 実R0の Agent の deploy と control（R0の bytes から ast で取り出し、EVF の変換と EVL の変換の両方）を stub の上で動かし、
    EVF の dstDir が戦域逸脱の補正（stub：+5°回す）と高度の補正を通って出力（commands）まで届くこと、旗 off の EVF の Agent は EVL の Agent と出力が全時刻で一致すること。
(4) 変異（deploy の時刻にも当てる・回避した行の turn を NN の turn にする・最初の行の turn を保たない・最初の行で EV1 を当てない・
    規則の後の turn を使う・ずらしの符号・pitch を0・誘導弾の方へ向ける・最初の航跡だけ・自機MWSが無い行にも当てる・機首の方位を0・
    hook を戦域逸脱の補正の後に置く）を必ず検出する。
(5) 失敗の切り分け：例外・不正な値で、その機体の dstDir を変えず invalid を記録し、ほかの機体は続ける。旗 off なら何もしない。
出力 local_checks.json。"""
import ast,copy,difflib,itertools,math,sys,types,zipfile
from pathlib import Path
EV1_SOURCE=Path(__file__).resolve().parents[1]/'2026-12-05_ev1-source'
E2_SOURCE=Path(__file__).resolve().parents[1]/'2026-12-05_e2-source'
sys.path.insert(0,str(EV1_SOURCE))
import test_agent as T          # EV1の検査の stub（ev1_test＝EV1 adapter、t1_orig＝T1 adapter を読み込む）
sys.path.remove(str(EV1_SOURCE));del sys.modules['common']
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE,ROOT,save,sha
import package as P
for _name,_path in (('evf_test',HERE/'helpers'),('e2_orig',E2_SOURCE/'helpers')):
    _pkg=types.ModuleType(_name);_pkg.__path__=[str(_path)];sys.modules[_name]=_pkg
import evf_test.s1_adapter as adapter
import evf_test.evf_reference as evf
import e2_orig.s1_adapter as e2_adapter
assert Path(adapter.__file__).parent==HERE/'helpers' and Path(e2_adapter.__file__).parent==E2_SOURCE/'helpers'

L2_FLAGS=dict(STRIKERS=1,INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,
  SUPPORT_CLOSING_DISCIPLINE=True,GUARD_STATION=True,GUARD_AFTER_S=630.0,ESCORT_RANGE_HOLD=False,STRIKER_CLOSING_DISCIPLINE=False,ESCORT_RANGE_BY_ALTITUDE=False,
  STRIKER_HOLD_ALTITUDE_M=None,GUARD_HOLD_ALTITUDE_M=None,STRIKER_THREAT_DESCENT=False,EVASION_TOWARD_NOSE=False,ESCORT_RANGE_M=None)
BASE_SETS=dict(L2=dict(L2_FLAGS),EVL=dict(L2_FLAGS,EVASION_TOWARD_NOSE=True),E2L=dict(L2_FLAGS,ESCORT_RANGE_HOLD=True,ESCORT_RANGE_M=30000.0),
  G2H=dict(T.G2H_FLAGS,STRIKER_THREAT_DESCENT=False,EVASION_TOWARD_NOSE=False,ESCORT_RANGE_M=None))
ARMS=dict(LF='L2',EVF='EVL')   # 候補 → 土台の旗の組
PITCH_DEG=(-45,-30,-15,-10,-5,0,5,10,15)
DEPLOY_MWS=tuple(T.MWS_SETS)                                                              # 15組（'none' を含む）
CONTROL1=('none','ahead_left10','right90','two_front','symmetric_side','astern')
CONTROL2=('none','ahead_right30','left135','two_rear','left44')
YAW_PATHS=((.7,.7,.7),(.7,-2.5,3.1),(-2.5,3.1,.7))                                        # deploy・1秒後・2秒後の機首の方位
T0=30.


def set_flags(mod,flags,fast):
    for k,v in flags.items():setattr(mod,k,v)
    mod.EVASION_FAST=fast


def set_base_flags(flags):
    for k,v in flags.items():setattr(e2_adapter,k,v)


def indep_dir(dirs,turn,pitch):
    """独立の期待値：方向の和の逆向き（正規化しない atan2）＋ずらし、ピッチ。和の水平成分が0に近ければ None。"""
    sx=sum(d[0] for d in dirs);sy=sum(d[1] for d in dirs)
    if math.hypot(sx,sy)<=1e-12:return None
    az=math.atan2(-sy,-sx)+math.radians(T.TURN_DEG[turn]);p=math.radians(PITCH_DEG[pitch])
    return [math.cos(az)*math.cos(p),math.sin(az)*math.cos(p),-math.sin(p)]


def close(a,b,tol=1e-12):
    return a is not None and b is not None and len(a)==len(b)==3 and all(abs(x-y)<=tol for x,y in zip(a,b))


def deploy_pair(mod,arm,dm,yd,turn,pitch,own,scene):
    """deploy（apply_turn）を t=0（S1の状態を温める）と T0 に呼ぶ。E2 adapter（土台の旗）と行動・判断が一致することを確かめる。"""
    action=dict(turn=turn,pitch=pitch,target=min(1,len(T.SCENES[scene])),shotInterval=3,shotThreshold=2)
    out=[]
    for m in (mod,e2_adapter):
        T.YAWS['v']=yd;a,name,raw=T.agent(own,'none',scene);a.mws[0]=T.mws_tracks(dm,yd)
        T.CLOCK['t']=0.;m.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
        T.CLOCK['t']=T0;r=m.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
        out.append((dict(r),copy.deepcopy(a._s1_last_decision),a,name))
    (r,d,a,name),(br,bd,_,_)=out
    assert r==br and d==bd,(arm,dm,yd,turn,pitch,own,scene)
    return r,d,a,name


def deploy_once(mod,arm,dm,yd,turn,pitch,own,scene):
    """deploy を1回（E2 adapter と行動・判断が一致し、値が独立の期待値どおりに残る）。戻り値 (agent, name, memory の写し, deploy の turn) か 'detected'。"""
    flags=BASE_SETS[ARMS[arm]];set_flags(mod,flags,True);set_base_flags(flags)
    r,d,a,name=deploy_pair(mod,arm,dm,yd,turn,pitch,own,scene)
    had=bool(T.MWS_SETS[dm])
    want_deploy_turn=None
    if had:
        want_deploy_turn=turn
        if arm=='EVF':
            idx,_,_=T.indep_ev1(dm,yd)
            if idx is not None:want_deploy_turn=idx
        if r['turn']!=want_deploy_turn:return 'detected'
    if r['pitch']!=pitch:raise AssertionError(('pitch changed by a rule',arm,dm,own,scene))
    want_memory=dict(t=T0,mws=had,nn_turn=turn,nn_pitch=pitch,turn=r['turn'] if had else None,pitch=r['pitch'] if had else pitch,early_t=None)
    if a._evf_memory.get(name)!=want_memory:return 'detected'
    return a,name,dict(want_memory),want_deploy_turn


def controls_once(mod,arm,a,name,memory,want_deploy_turn,dm,c1,c2,yaws,turn,pitch,counts):
    """同じ deploy の後の control（T0, T0+1, T0+2）。memory と dstDir は毎回 deploy 直後の値に戻す。食い違えば 'detected'。"""
    a._evf_memory={name:dict(memory)}
    info=a.actionInfos[name];info.dstDir=T.Vec([.31,.42,-.5])   # deploy・直前の control が残した値の代わり
    had=bool(T.MWS_SETS[dm]);held=None
    for k,(dt,cm) in enumerate(((0.,dm),(1.,c1),(2.,c2))):
        yaw=yaws[k];a.ourMotion[0].yaw=yaw;a.mws[0]=T.mws_tracks(cm,yaw);T.CLOCK['t']=T0+dt
        before=list(info.dstDir);mem_before=dict(a._evf_memory[name])
        mod.control_evasion(a)
        recs=a._evf_records
        if not T.MWS_SETS[cm]:
            ok=recs==[] and list(info.dstDir)==before
            if ok:counts['no_mws']+=1
        else:
            dirs=[list(t.dir()) for t in a.mws[0]]
            ok=len(recs)==1 and recs[0]['parent']==name and recs[0]['t']==T0+dt and recs[0]['memory']==mem_before and recs[0]['tracks']==len(dirs)
            rec=recs[0] if recs else {}
            if ok and dt==0.:
                want=indep_dir(dirs,want_deploy_turn,pitch)
                ok=rec['kind']=='deploy_tick' and not rec['applied'] and list(info.dstDir)==before and (close(rec['dst_dir'],want) if want is not None else rec['dst_dir'] is None)
                counts['deploy_tick']+=ok
            elif ok:
                if had:kind,want_turn='update',want_deploy_turn
                elif held is None:
                    kind,want_turn='early_first',turn
                    if arm=='EVF':
                        idx,_,_=T.indep_ev1(cm,yaw)
                        if idx is not None:want_turn=idx
                else:kind,want_turn='early_cont',held
                want=indep_dir(dirs,want_turn,pitch)
                if want is None:
                    ok=rec['kind']==kind and not rec['applied'] and rec['reason']=='degenerate MWS direction' and list(info.dstDir)==before
                    counts['degenerate']+=ok
                else:
                    ok=(rec['kind']==kind and rec['applied'] and rec['turn']==want_turn and rec['pitch']==pitch and close(list(info.dstDir),want)
                        and close(rec['dst_dir'],want) and rec['before_dir']==before)
                    if ok:
                        counts[kind]+=1;counts['ev1_changed_early']+=kind=='early_first' and want_turn!=turn
                        if kind=='early_first':held=want_turn
        if not ok:return 'detected',(arm,dm,c1,c2,yaws,turn,pitch,dt,cm,recs,list(info.dstDir))
    counts['scenarios']+=1
    return None,None


def sweep(mod=None,mutate=False,arms=('EVF','LF')):
    """deploy の条件（腕・deploy の自機MWS・deploy の機首の方位・NN の turn・pitch・機体と場面）ごとに deploy を1回、
    その後の control の条件（1秒後・2秒後の自機MWS・機首の方位）を総当たり。変異なら最初の食い違いで 'detected'。"""
    mod=mod or adapter
    counts=dict(scenarios=0,deploy_tick=0,update=0,early_first=0,early_cont=0,degenerate=0,no_mws=0,ev1_changed_early=0,deploys=0)
    T.LAYOUT['name']='A';T.ALT['v']=None;T.AMMO['v']=4;T.AMMO['zero']=None
    for arm,dm,yd,turn,pitch,(own,scene) in itertools.product(arms,DEPLOY_MWS,sorted({y[0] for y in YAW_PATHS}),(0,3,5,10),(0,8),(('F4',3),('F1',22))):
        got=deploy_once(mod,arm,dm,yd,turn,pitch,own,scene)
        if got=='detected':
            if mutate:return 'detected'
            raise AssertionError(('deploy',arm,dm,yd,turn,pitch,own,scene))
        a,name,memory,want_deploy_turn=got;counts['deploys']+=1
        for c1,c2,yaws in itertools.product(CONTROL1,CONTROL2,[y for y in YAW_PATHS if y[0]==yd]):
            bad,where=controls_once(mod,arm,a,name,memory,want_deploy_turn,dm,c1,c2,yaws,turn,pitch,counts)
            if bad:
                if mutate:return 'detected'
                raise AssertionError(where)
    return counts


# ---- 実R0の Agent の deploy と control（ast で取り出す） ----
ROT=math.radians(5.)
class Avoider:
    """戦域逸脱の補正の stub：常に +5° 回す（hook の位置が補正の前であることを出力で見分けるため）。"""
    def __init__(self):self.borders=[]
    def __call__(self,motion,d):
        c,s=math.cos(ROT),math.sin(ROT);return T.Vec([c*d[0]-s*d[1],s*d[0]+c*d[1],d[2]])
class OriginalMotion:
    def __init__(self,obs):pass
    def dirAtoP(self,d,pos,crs):return [float(x) for x in d]


def r0_function(tree,name):
    return next(n for c in tree.body if isinstance(c,ast.ClassDef) for n in c.body if isinstance(n,ast.FunctionDef) and n.name==name)


def compile_agent(source,mod):
    tree=ast.parse(source);out={}
    for fname in ('deploy','control'):
        ns=dict(np=types.SimpleNamespace(zeros=lambda shape,**kw:T.Vec([0]*shape[0]),array=lambda v:T.Vec(v),float32=float,inf=float('inf'),
                linalg=types.SimpleNamespace(norm=lambda v:math.sqrt(sum(x*x for x in v)))),atan2=math.atan2,cos=math.cos,sin=math.sin,sqrt=math.sqrt,
                Track3D=lambda:T.Track((0.,0.,0.),(0.,0.,0.)),calcRNorm=T.fake_rnorm,StaticCollisionAvoider2D=Avoider,LinearSegment=lambda c:c,MotionState=OriginalMotion,
                _s1_apply_turn=mod.apply_turn,_s1_control_evasion=getattr(mod,'control_evasion',None))
        exec(compile(ast.Module(body=[r0_function(tree,fname)],type_ignores=[]),'<actual-R0-%s>'%fname,'exec'),ns);out[fname]=ns[fname]
    return out


def agent_for_control(own,scene,dm,yaw):
    T.YAWS['v']=yaw;a,name,raw=T.agent(own,'none',scene);a.mws[0]=T.mws_tracks(dm,yaw)
    a.dOut=1e5;a.dLine=1e5;a.dOutLimit=5e3;a.dOutLimitThreshold=1e4;a.dOutLimitStrength=2e-3;a.regardDefenseLineAsPenaltyLine=False
    a.altitudeKeeper=lambda m,d,alt:d;a.altMin=2000.;a.altMax=15000.;a.getLocalCRS=lambda:None;a.commands={}
    a.ourObservables[0].value['motion']={}
    return a,name


def run_agent(fns,mod,arm,fast,dm,c1,c2,yaws,turn,pitch,own,scene):
    """deploy（t=0, T0）→ control（T0, T0+1, T0+2）。各 control の後の commands の dstDir と、EVF の記録を返す。"""
    flags=BASE_SETS[ARMS[arm]];set_flags(mod,flags,fast)
    a,name=agent_for_control(own,scene,dm,yaws[0])
    if fast:mod.reset_agent(a)
    action=dict(turn=turn,pitch=pitch,target=min(1,len(T.SCENES[scene])),shotInterval=3,shotThreshold=2)
    T.CLOCK['t']=0.;fns['deploy'](a,[dict(action)])
    T.CLOCK['t']=T0;fns['deploy'](a,[dict(action)])
    cmds=[];recs=[]
    for k,(dt,cm) in enumerate(((0.,dm),(1.,c1),(2.,c2))):
        a.ourMotion[0].yaw=yaws[k];a.mws[0]=T.mws_tracks(cm,yaws[k]);T.CLOCK['t']=T0+dt
        a._evf_records=[]
        fns['control'](a)
        cmds.append(list(a.commands[name]['motion']['dstDir']));recs.append([dict(r) for r in a._evf_records])
    return cmds,recs


def control_check(evf_fns,evl_fns,mutant_fns=None):
    n=dict(cases=0,applied_rows=0,reach_output=0,flag_off_equal=0,deploy_tick_equal=0)
    T.LAYOUT['name']='A';T.ALT['v']=None;T.AMMO['v']=4;T.AMMO['zero']=None
    for arm,dm,c1,c2,yaws,turn,(own,scene) in itertools.product(('EVF','LF'),('none','ahead_left10','right90','two_rear'),('none','ahead_left10','right90','two_front'),
                                                                 ('none','left135','ahead_right30'),YAW_PATHS[:2],(0,5,10),(('F4',3),('F1',22))):
        pitch=4
        base,_=run_agent(evl_fns,adapter,arm,False,dm,c1,c2,yaws,turn,pitch,own,scene)
        off,off_recs=run_agent(evf_fns,adapter,arm,False,dm,c1,c2,yaws,turn,pitch,own,scene)
        assert off==base and all(r==[] for r in off_recs),(arm,dm,c1,c2)   # 旗 off の EVF の Agent ＝ EVL の Agent（全時刻）
        n['flag_off_equal']+=1
        on,on_recs=run_agent(mutant_fns or evf_fns,adapter,arm,True,dm,c1,c2,yaws,turn,pitch,own,scene)
        if on[0]!=base[0]:return 'detected' if mutant_fns else (_ for _ in ()).throw(AssertionError(('deploy tick',arm,dm)))
        n['deploy_tick_equal']+=1
        changed=False
        for k in (1,2):
            rec=[r for r in on_recs[k] if r.get('applied')]
            if rec:
                want=Avoider()(None,rec[0]['dst_dir'])   # EVF の dstDir → 戦域逸脱の補正（+5°）→ 高度の補正（stubでは変わらない）
                ok=close(on[k],want,1e-12)
                if not ok:
                    if mutant_fns:return 'detected'
                    raise AssertionError(('EVF direction did not reach the command',arm,dm,c1,c2,k,on[k],want))
                n['applied_rows']+=1;n['reach_output']+=on[k]!=base[k];changed=True
            elif not changed and on[k]!=base[k]:
                if mutant_fns:return 'detected'
                raise AssertionError(('changed without an EVF row',arm,dm,c1,c2,k))
        n['cases']+=1
    if mutant_fns:return n
    assert n['applied_rows']>0 and n['reach_output']==n['applied_rows'],n
    return n


# ---- 変異 ----
ADAPTER_MUTANTS={
 'also at the deploy tick':[("    if now == memory['t']:\n","    if False:\n")],
 'update rows use the NN turn':[("kind, turn = 'update', memory['turn']","kind, turn = 'update', memory['nn_turn']")],
 'early turn decided every row':[("    elif memory['turn'] is None:\n","    elif True:\n")],
 'no EV1 on the first early row':[("        if EVASION_TOWARD_NOSE:\n            got = ev1.decide(directions, yaw, turn, table)","        if False:\n            got = ev1.decide(directions, yaw, turn, table)")],
 'early turn not held':[("        memory['turn'] = turn\n        memory['early_t'] = now\n","        memory['early_t'] = now\n")],
 'early rows use the rule turn':[("mws=had, nn_turn=int(action['turn']),","mws=had, nn_turn=int(result['turn']),")],
 'also rows without own MWS':[("            if not mws:\n                continue\n","")],
 'body yaw 0':[("    yaw = float(agent.ourMotion[p_idx].getAZ())\n","    yaw = 0.0\n")],
}
REFERENCE_MUTANTS={
 'offset sign flipped':[("    dst = az + offset\n","    dst = az - offset\n")],
 'pitch 0':[("    p = _index(pitch, pitch_table_rad, 'pitch') if vertical else 0.0\n","    p = 0.0\n")],
 'toward the missile':[("    return math.atan2(-(s[1] / n), -(s[0] / n))\n","    return math.atan2(s[1] / n, s[0] / n)\n")],
 'first track only':[("    for d in directions:\n        if len(d) != 3","    for d in directions[:1]:\n        if len(d) != 3")],
}


def load_mutant(label,adapter_edits=(),reference_edits=()):
    asrc=(HERE/'helpers'/'s1_adapter.py').read_text();esrc=(HERE/'helpers'/'evf_reference.py').read_text()
    for a,b in adapter_edits:assert asrc.count(a)==1,(label,a);asrc=asrc.replace(a,b)
    for a,b in reference_edits:assert esrc.count(a)==1,(label,a);esrc=esrc.replace(a,b)
    emod=types.ModuleType('evf_test.evf_reference_mutant');emod.__package__='evf_test';exec(compile(esrc,'<mutant-evf-reference>','exec'),emod.__dict__)
    amod=types.ModuleType('evf_test.s1_adapter_mutant');amod.__package__='evf_test';exec(compile(asrc,'<mutant-s1-adapter>','exec'),amod.__dict__)
    amod.evf=emod
    return amod


def failure_checks():
    n=0;flags=BASE_SETS['EVL'];set_flags(adapter,flags,True)
    T.LAYOUT['name']='A';T.ALT['v']=None;T.AMMO['v']=4;T.AMMO['zero']=None
    def prepared(dm='ahead_left10',yaw=.7):
        T.YAWS['v']=yaw;a,name,raw=T.agent('F4','none',3);a.mws[0]=T.mws_tracks(dm,yaw);adapter.reset_agent(a)
        action=dict(turn=5,pitch=4,target=1,shotInterval=3,shotThreshold=2)
        T.CLOCK['t']=T0;adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
        a.actionInfos[name].dstDir=T.Vec([.31,.42,-.5]);T.CLOCK['t']=T0+1.
        return a,name
    def invalid(a,name,start):
        adapter.control_evasion(a);r=a._evf_records
        return len(r)==1 and r[0]['kind']=='invalid' and not r[0]['applied'] and r[0]['reason'].startswith(start) and list(a.actionInfos[name].dstDir)==[.31,.42,-.5]
    a,name=prepared();a.mws[0]=[types.SimpleNamespace(dir=lambda:(_ for _ in ()).throw(RuntimeError('native Track2D dir failed')))]
    assert invalid(a,name,'invalid: native Track2D dir failed');n+=1
    a,name=prepared();a.mws[0]=[types.SimpleNamespace(dir=lambda:T.Vec([math.nan,0.,0.]))]
    assert invalid(a,name,'invalid: MWS direction must be a finite 3-vector');n+=1
    a,name=prepared();a.use_override_evasion=False
    assert invalid(a,name,'invalid: EVF requires the frozen R0 evasion override');n+=1
    a,name=prepared();a.use_altitude_command=True
    assert invalid(a,name,'invalid: EVF requires the frozen R0 evasion override');n+=1
    a,name=prepared();a._evf_memory[name]['turn']=99
    assert invalid(a,name,'invalid: turn index outside the table');n+=1
    a,name=prepared();a._evf_memory[name]['pitch']=-1
    assert invalid(a,name,'invalid: pitch index outside the table');n+=1
    a,name=prepared();a.evasion_turnTable=T.RuntimeTable([math.nan]*11)
    assert invalid(a,name,'invalid: non-finite turn table entry');n+=1
    a,name=prepared();a.manager=None
    assert invalid(a,name,'invalid: ');n+=1
    # deploy の値が無い（deploy より前の control）：変えない
    a,name=prepared();a._evf_memory={}
    adapter.control_evasion(a);r=a._evf_records
    assert len(r)==1 and r[0]['kind']=='no_deploy' and not r[0]['applied'] and list(a.actionInfos[name].dstDir)==[.31,.42,-.5];n+=1
    # deploy の時刻なのに deploy は自機MWSを見ていない（食い違い）：変えない
    a,name=prepared(dm='none');a.mws[0]=T.mws_tracks('ahead_left10',.7);T.CLOCK['t']=T0
    adapter.control_evasion(a);r=a._evf_records
    assert len(r)==1 and r[0]['kind']=='deploy_tick_mismatch' and not r[0]['applied'] and list(a.actionInfos[name].dstDir)==[.31,.42,-.5];n+=1
    # parents の取得の失敗：何も変えず invalid を1件
    a,name=prepared();a.parents=None
    adapter.control_evasion(a);r=a._evf_records
    assert len(r)==1 and r[0]['kind']=='invalid' and r[0]['parent'] is None and list(a.actionInfos[name].dstDir)==[.31,.42,-.5];n+=1
    # 2機：1機目の失敗は2機目に影響しない。死んだ機体・自機MWSの無い機体は記録しない
    a,name=prepared();a2,name2=prepared(dm='right90')
    p_bad=types.SimpleNamespace(isAlive=lambda:True,getFullName=lambda:'BAD');p_dead=types.SimpleNamespace(isAlive=lambda:False,getFullName=lambda:'DEAD')
    p_quiet=types.SimpleNamespace(isAlive=lambda:True,getFullName=lambda:'QUIET')
    a.parents={'0':p_bad,'1':p_dead,'2':p_quiet,'3':a.parents['0']};a.ourMotion=[a.ourMotion[0]]*4
    a.mws=[[types.SimpleNamespace(dir=lambda:(_ for _ in ()).throw(RuntimeError('boom')))],T.mws_tracks('ahead_left10',.7),[],a.mws[0]]
    a._evf_memory['BAD']=dict(a._evf_memory[name]);a.actionInfos['BAD']=types.SimpleNamespace(dstDir=T.Vec([1.,0.,0.]))
    adapter.control_evasion(a);r=a._evf_records
    assert [x['parent'] for x in r]==['BAD',name] and r[0]['kind']=='invalid' and r[1]['applied'] and list(a.actionInfos['BAD'].dstDir)==[1.,0.,0.];n+=1
    # 旗 off：control_evasion は何もしない（記録の属性も作らない）、apply_turn は値を残さない
    set_flags(adapter,flags,False)
    T.YAWS['v']=.7;a,name,raw=T.agent('F4','none',3);a.mws[0]=T.mws_tracks('ahead_left10',.7)
    T.CLOCK['t']=T0;adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(turn=5,pitch=4,target=1,shotInterval=3,shotThreshold=2))
    a.actionInfos[name].dstDir=T.Vec([.31,.42,-.5]);T.CLOCK['t']=T0+1.
    assert adapter.control_evasion(a) is None and not hasattr(a,'_evf_records') and not hasattr(a,'_evf_memory') and list(a.actionInfos[name].dstDir)==[.31,.42,-.5];n+=1
    return n


def reference_units():
    n=0;table=[math.radians(x) for x in T.TURN_DEG];pt=[math.radians(x) for x in PITCH_DEG]
    assert evf.DEGENERATE==1e-12;n+=1
    for bad in ([],):
        try:evf.away_azimuth(bad);raise AssertionError('empty accepted')
        except ValueError:n+=1
    for bad in ([[math.nan,0.,0.]],[[0.,math.inf,0.]],[[1.,0.]],[[True,0.,0.]],[['1',0.,0.]]):
        try:evf.away_azimuth(bad);raise AssertionError(bad)
        except ValueError:n+=1
    assert evf.away_azimuth([[1.,0.,0.],[-1.,0.,0.]]) is None and evf.away_azimuth([[0.,0.,1.]]) is None;n+=1   # 水平成分0
    assert abs(abs(evf.away_azimuth([[1.,0.,0.]]))-math.pi)<1e-12;n+=1       # 前から来た → 背にする方位は後ろ（±180°）
    assert abs(evf.away_azimuth([[0.,1.,0.]])+math.pi/2)<1e-12;n+=1          # 右（+y）から来た → −90°
    assert abs(evf.away_azimuth([[0.,1.,5.]])+math.pi/2)<1e-12;n+=1          # 縦の成分は向きを変えない
    g=evf.evasion_direction([[0.,1.,0.]],10,8,table,pt)
    assert abs(g['azimuth']-(-math.pi/2+math.radians(45.)))<1e-12 and abs(g['pitch_rad']-math.radians(15.))<1e-12;n+=1
    assert close(g['dst_dir'],[math.cos(g['azimuth'])*math.cos(g['pitch_rad']),math.sin(g['azimuth'])*math.cos(g['pitch_rad']),-math.sin(g['pitch_rad'])]);n+=1
    g=evf.evasion_direction([[0.,1.,0.]],5,8,table,pt,vertical=False);assert g['pitch_rad']==0. and g['dst_dir'][2]==0.;n+=1
    assert evf.evasion_direction([[1.,0.,0.],[-1.,0.,0.]],5,4,table,pt) is None;n+=1
    for bad in ((11,4),(-1,4),(True,4),(1.0,4),(5,9),(5,-1),(5,None)):
        try:evf.evasion_direction([[1.,0.,0.]],bad[0],bad[1],table,pt);raise AssertionError(bad)
        except ValueError:n+=1
    return n


def main():
    source=zipfile.ZipFile(T.BASE).read('R8ContestPyAgentSample01.py').decode()
    patched=P.transform(source);assert P.restore(patched)==source
    evl_source=T.transform(source)   # EVL・L2・E2L の Agent（2つの hook）
    assert patched.replace(P.CONTROL_HOOK,'').replace(P.IMPORT_EVF,P.IMPORT,1)==evl_source
    for cand in ('EVF_candidate.zip','LF_candidate.zip'):
        z=zipfile.ZipFile(HERE/cand)
        assert z.read('R8ContestPyAgentSample01.py').decode()==patched and z.read('s1_adapter.py')==(HERE/'helpers'/'s1_adapter.py').read_bytes()
        assert z.read('evf_reference.py')==(HERE/'helpers'/'evf_reference.py').read_bytes()
    assert zipfile.ZipFile(E2_SOURCE/'E2L_candidate.zip').read('R8ContestPyAgentSample01.py').decode()==evl_source
    # (1) deploy の旗の組ごとの一致（EVF の旗 off：記録も無い）
    equal=0
    for base,layout,own,mws,scene,t in itertools.product(BASE_SETS,('A','B','D','E'),('F1','F2','F3','F4'),T.MWS_SETS,(0,3,17,22),(0.,630.)):
        T.LAYOUT['name']=layout;T.AMMO['v']=4;T.ALT['v']=(None,2000.,6000.,12800.)[equal%4];T.AMMO['zero']=None
        action=dict(turn=(0,3,5,10)[equal%4],pitch=(0,4,8)[equal%3],target=min(1,len(T.SCENES[scene])),shotInterval=1,shotThreshold=2)
        for fast in (False,True):
            set_flags(adapter,BASE_SETS[base],fast);set_base_flags(BASE_SETS[base])
            out=[]
            for m in (adapter,e2_adapter):
                yaw=T.YAW_VALUES[equal%3];T.YAWS['v']=yaw;a,name,raw=T.agent(own,'none',scene);a.mws[0]=T.mws_tracks(mws,yaw)
                T.CLOCK['t']=0.;m.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
                T.CLOCK['t']=t;r=m.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
                out.append((r,copy.deepcopy(a._s1_last_decision),a))
            assert out[0][0]==out[1][0] and out[0][1]==out[1][1],(base,layout,own,mws,scene,t,fast)
            assert hasattr(out[0][2],'_evf_memory')==fast
            if fast:
                mem=out[0][2]._evf_memory[own];had=bool(T.MWS_SETS[mws])
                assert mem==dict(t=t,mws=had,nn_turn=action['turn'],nn_pitch=action['pitch'],turn=out[0][0]['turn'] if had else None,
                                 pitch=out[0][0]['pitch'] if had else action['pitch'],early_t=None),(mem,base,mws)
        equal+=1
    T.ALT['v']=None
    # (2) control の総当たり
    res=sweep()
    assert all(res[k]>0 for k in ('deploy_tick','update','early_first','early_cont','degenerate','no_mws','ev1_changed_early')),res
    # (3) 実R0の deploy と control
    evf_fns=compile_agent(patched,adapter);evl_fns=compile_agent(evl_source,adapter)
    ctl=control_check(evf_fns,evl_fns)
    # (4) 変異
    mutants={}
    for label,edits in ADAPTER_MUTANTS.items():
        mod=load_mutant(label,adapter_edits=edits);got=sweep(mod,mutate=True)
        mutants[label]=got if got=='detected' else 'NOT detected'
    for label,edits in REFERENCE_MUTANTS.items():
        mod=load_mutant(label,reference_edits=edits);got=sweep(mod,mutate=True)
        mutants[label]=got if got=='detected' else 'NOT detected'
    # hook を戦域逸脱の補正の後に置いた Agent：EVF の向きが補正を通らない
    late=patched.replace(P.CONTROL_HOOK,'',1).replace('\t\t\tactionInfo.dstDir=avoider(myMotion,actionInfo.dstDir)\n',
                                                       '\t\t\tactionInfo.dstDir=avoider(myMotion,actionInfo.dstDir)\n\t\t\t_s1_control_evasion(self)\n',1)
    assert late!=patched and late.count('_s1_control_evasion(self)')==1
    got=control_check(evf_fns,evl_fns,mutant_fns=compile_agent(late,adapter))
    mutants['hook after the theater-boundary correction']=got if got=='detected' else 'NOT detected'
    assert all(v=='detected' for v in mutants.values()),mutants
    fails=failure_checks();units=reference_units()
    # 静的な確認：判断モジュールの import は stdlib の math だけ、IRSTの元の順序・真値を使わない、ほかの helpers は E2 と同一bytes
    helpers=sorted(p.name for p in (HERE/'helpers').glob('*.py'))
    imports=set()
    for f in helpers:
        if f in ('s1_reference.py','s1_arm.py'):continue
        tree=ast.parse((HERE/'helpers'/f).read_text())
        imports|={x.names[0].name.split('.')[0] for x in ast.walk(tree) if isinstance(x,ast.Import)}|{x.module for x in ast.walk(tree) if isinstance(x,ast.ImportFrom) and x.level==0}
    assert imports<={'math'},imports
    same=[f for f in helpers if f not in ('s1_adapter.py','s1_arm.py','evf_reference.py')]
    for f in same:assert sha(HERE/'helpers'/f)==sha(E2_SOURCE/'helpers'/f),f
    for f in ('s1_adapter.py','evf_reference.py'):
        text=(HERE/'helpers'/f).read_text();assert '.truth' not in text and 'isSame' not in text and 'UUID' not in text.replace('No UUID or IRST order is consulted',''),f
    old=(E2_SOURCE/'helpers'/'s1_adapter.py').read_text().splitlines();new=(HERE/'helpers'/'s1_adapter.py').read_text().splitlines()
    removed=[l for l in difflib.ndiff(old,new) if l.startswith('- ')]
    assert removed==['- None（またはs1_armに定数が無い）ならEV1のadapter（旗の値ごと）と同じ行動・判断を返す。"""'],removed
    checks=dict(status='passed',deploy_flag_equalities=equal,control_sweep=res,actual_R0_control=ctl,mutants=mutants,failure_checks=fails,reference_unit_checks=units,
      stdlib_only_imports=sorted(imports),helpers_bytes_equal_E2=same,adapter_lines_removed_from_E2=removed,track_truth_not_referenced_in_submission_modules=True,
      native_compatibility_claimed=False,performance_claimed=False,
      files_sha256={n:sha(HERE/n) for n in ('package.py','test_agent.py','EVF_candidate.zip','LF_candidate.zip',*('helpers/'+h for h in helpers))})
    save(HERE/'local_checks.json',checks);print({k:v for k,v in checks.items() if k!='files_sha256'})


if __name__=='__main__':main()
