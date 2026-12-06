"""PD2 adapter の手元検査（PD の検査 experiments/2026-12-06_pd-source/test_agent.py を写し、飛び終わった弾の形と変異を直したもの）。native互換性は別途Kaggle。
PD2：PD の adapter の _own_missiles だけを直した（先に isAlive を読み、生きていない弾は発射済みに数えて飛ばす）。PD探索の先頭job（defence-ai-pdx1）で、
飛び終わった弾の observables に hasLaunched が無く（Asset::kill が fullName・isAlive=false だけに置き換え、Missile::kill が spec を戻す）、PDL の行の36.8%が invalid になったため。
この検査では stub の飛び終わった弾を native と同じ形（fullName・isAlive=false・spec だけ）にし、(5) PD の元の adapter がこの形で invalid になることも確かめる。
以下は PD の検査の説明（そのまま）：PD adapter の手元検査。native互換性は別途Kaggle。stubの世界（配置・航跡・自機MWS）は EV1 の検査（experiments/2026-12-05_ev1-source/test_agent.py）のものを使い、
自機・味方の /weapon/missiles（launchedT・target の Track3D〈位置・速度・時刻〉）と、ASRCAISim1.core の Time・Track3D の stub を足す。
自チーム座標は 0・π・0.7 回す（stub の世界を自チーム座標で組み、親座標の量をすべて回してから teamOrigin を回す）。
(1) deploy（apply_turn）：PD の旗 on なら、EVF adapter（EVFの候補ZIPと同一bytes、PD の段が無い）の返す行動・判断に、この検査の中で独立に書いた PD
    （親座標で、自機から推定目標〈現在時刻へ外挿〉の逆向き → stub の機体の水平座標 → turn 表の最も近い値。突破役・ほかの規則の介入・自機MWSでは変えない）を
    重ねたものと一致する（L2・EVL・E2L・EVF の旗の組）。旗 off なら EVF adapter と完全一致（pd の記録も付かない）。
(2) 実R0の Agent の deploy（R0の bytes から ast で取り出し、L2と同じ2つの hook）を stub の上で動かし、PD の turn が出力まで届くこと。
(3) 変異（窓の秒数・目標の方へ向ける・いちばん古い弾・ほかの規則の後でも当てる・自機MWSでも当てる・突破役にも当てる・落ちた弾も数える・
    外挿しない・自チーム座標へ移さない・ほかの機体の弾も使う・y の符号）を必ず検出する。
(4) 失敗の切り分け：例外・不正な値で、直前の行動のまま invalid を記録する。
出力 local_checks.json。"""
import ast,copy,difflib,itertools,math,sys,types,zipfile
from pathlib import Path
EV1_SOURCE=Path(__file__).resolve().parents[1]/'2026-12-05_ev1-source'
EVF_SOURCE=Path(__file__).resolve().parents[1]/'2026-12-05_evf-source'
sys.path.insert(0,str(EV1_SOURCE))
import test_agent as T          # EV1の検査の stub（ev1_test＝EV1 adapter、t1_orig＝T1 adapter を読み込む）
sys.path.remove(str(EV1_SOURCE));del sys.modules['common'];del sys.modules['test_agent']
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE,ROOT,save,sha
PD_SOURCE=Path(__file__).resolve().parents[1]/'2026-12-06_pd-source'
for _name,_path in (('pd_test',HERE/'helpers'),('evf_orig',EVF_SOURCE/'helpers'),('pd_orig',PD_SOURCE/'helpers')):
    _pkg=types.ModuleType(_name);_pkg.__path__=[str(_path)];sys.modules[_name]=_pkg
import pd_test.s1_adapter as adapter
import pd_test.pd_reference as pd
import evf_orig.s1_adapter as base_adapter
import pd_orig.s1_adapter as pd_adapter   # PD探索で凍結した adapter（欠陥のある版）。(5) の回帰の確かめと変異にだけ使う
assert Path(adapter.__file__).parent==HERE/'helpers' and Path(base_adapter.__file__).parent==EVF_SOURCE/'helpers' and Path(pd_adapter.__file__).parent==PD_SOURCE/'helpers'

# ASRCAISim1.core の stub（PD の段だけが読み込む）。Time(json)→秒、Track3D(json)→位置・速度・時刻、transformTo は local CRS の印を確かめる
FAIL=dict(time=False,track=False)
def fake_time(o):
    if FAIL['time']:raise RuntimeError('native Time failed')
    v=o();assert isinstance(v,float) and not isinstance(v,bool);return v
class FakeTrack3D:
    def __init__(self,o=None,p=None,v=None,t=None,crs=None):
        if o is not None:
            if FAIL['track']:raise RuntimeError('native Track3D failed')
            d=o();p,v,t=tuple(d['p']),tuple(d['v']),d['t']
        self.p,self.v,self.t,self.crs=p,v,t,crs
    def transformTo(self,crs):
        assert crs=='local-crs';return FakeTrack3D(p=self.p,v=self.v,t=self.t,crs=crs)
    def extrapolateTo(self,now):
        assert self.crs=='local-crs';dt=float(now)-self.t
        return FakeTrack3D(p=tuple(a+b*dt for a,b in zip(self.p,self.v)),v=self.v,t=float(now),crs=self.crs)
    def pos(self):return T.Vec(self.p)
_core=types.ModuleType('ASRCAISim1.core');_core.Time=fake_time;_core.Track3D=FakeTrack3D
_pkg=types.ModuleType('ASRCAISim1');_pkg.__path__=[];_pkg.core=_core
sys.modules['ASRCAISim1']=_pkg;sys.modules['ASRCAISim1.core']=_core

L2_FLAGS=dict(STRIKERS=1,INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,
  SUPPORT_CLOSING_DISCIPLINE=True,GUARD_STATION=True,GUARD_AFTER_S=630.0,ESCORT_RANGE_HOLD=False,STRIKER_CLOSING_DISCIPLINE=False,ESCORT_RANGE_BY_ALTITUDE=False,
  STRIKER_HOLD_ALTITUDE_M=None,GUARD_HOLD_ALTITUDE_M=None,STRIKER_THREAT_DESCENT=False,EVASION_TOWARD_NOSE=False,ESCORT_RANGE_M=None,EVASION_FAST=False)
BASE_SETS=dict(L2=dict(L2_FLAGS),EVL=dict(L2_FLAGS,EVASION_TOWARD_NOSE=True),E2L=dict(L2_FLAGS,ESCORT_RANGE_HOLD=True,ESCORT_RANGE_M=30000.0),
  EVF=dict(L2_FLAGS,EVASION_TOWARD_NOSE=True,EVASION_FAST=True))
TURN_TABLE=[math.radians(x) for x in T.TURN_DEG]
NOW0=100.   # stub の manager.getTime()＝100＋CLOCK

# 推定目標（自チーム座標、現在時刻の位置・速度）。ABOVE は自機の真上（水平距離0）
TGT=dict(A=((90000.,15000.,-9000.),(-250.,50.,0.)),B=((70000.,-30000.,-8000.),(0.,-200.,0.)),C=((120000.,5000.,-10000.),(0.,250.,0.)),
         D=((-15000.,20000.,-3000.),(150.,-300.,0.)))
# 弾：(持ち主〈'OWN' か味方の名前〉, 生きているか, 発射済みか, 飛翔時間〈現在〉, 推定目標, 航跡の古さ〈秒〉)
MSETS={'none':(),
  'unlaunched':(('OWN',True,False,None,'A',0.),),
  'recent':(('OWN',True,True,5.,'A',2.),),
  'edge15':(('OWN',True,True,15.,'B',0.),),
  'old':(('OWN',True,True,15.05,'A',1.),),
  'dead_recent':(('OWN',False,True,3.,'A',0.),),
  'two_recent':(('OWN',True,True,12.,'A',0.),('OWN',True,True,4.,'B',3.)),
  'recent_and_old':(('OWN',True,True,40.,'C',5.),('OWN',True,True,6.,'D',1.),('OWN',True,False,None,'A',0.)),
  'tie':(('OWN',True,True,5.,'B',0.),('OWN',True,True,5.,'A',0.)),
  'above':(('OWN',True,True,7.,'ABOVE',0.),),
  'others_only':(('F2',True,True,3.,'A',0.),('F3',True,True,2.,'B',0.)),
  'mixed':(('F1',True,True,1.,'C',0.),('OWN',True,True,9.,'A',4.),('F4',True,True,.5,'D',0.))}
GEOMS=((.7,0.),(-2.5,math.pi),(3.1,.7))   # (機首の方位〈自チーム座標〉, 自チーム座標の回転)


def rot(v,a):return [math.cos(a)*v[0]-math.sin(a)*v[1],math.sin(a)*v[0]+math.cos(a)*v[1],v[2]]
def ang(x):return math.atan2(math.sin(x),math.cos(x))
def nearest(table,relative,original):
    errors=[abs(v-relative) for v in table];low=min(errors);tie=[i for i,d in enumerate(errors) if abs(d-low)<=1e-12]
    return original if original in tie else min(tie)


def set_flags(flags,pd_on):
    for mod in (adapter,base_adapter):
        for k,v in flags.items():setattr(mod,k,v)
    adapter.POST_LAUNCH_DRAG=pd_on


def world(own,scene,mws,yaw,angle,layout):
    """stub の世界を自チーム座標で組み（T.agent は自チーム座標＝親座標）、親座標の量をすべて angle だけ回して teamOrigin を回す。"""
    T.LAYOUT['name']=layout;T.ALT['v']=None;T.AMMO['v']=4;T.AMMO['zero']=None;T.YAWS['v']=yaw
    a,name,raw=T.agent(own,'none',scene)
    for m in a.ourMotion:m.p=rot(m.p,angle);m.v=rot(m.v,angle);m.yaw=m.yaw+angle
    for tr in a.lastTrackInfo:tr.p=tuple(rot(tr.p,angle));tr.v=tuple(rot(tr.v,angle))
    a.teamOrigin=T.Origin(angle);a.getLocalCRS=lambda:'local-crs'
    a.mws[0]=T.mws_tracks(mws,yaw+angle)
    return a,name,raw


def own_team_position(own,layout):return tuple(float(x) for x in T.LAYOUTS[layout][own])


def attach(raw,own,mset,layout,angle,now):
    """弾を observables へ付ける。戻り値は独立の期待値に使う (持ち主, 生きているか, 発射済みか, 飛翔時間, 推定目標〈自チーム座標〉) の並び。"""
    for n in raw:
        if 'weapon' in raw[n]:raw[n]['weapon']['missiles']=[]
    out=[]
    for owner,alive,launched,ft,key,age in MSETS[mset]:
        who=own if owner=='OWN' else owner
        if key=='ABOVE':
            q=own_team_position(own,layout);p,v=(q[0],q[1],-12000.),(0.,0.,0.)
        else:p,v=TGT[key]
        stored=[x-u*age for x,u in zip(p,v)]
        if not alive:
            # PD2：kill された弾の native の形（Asset::kill が fullName・isAlive=false だけに置き換え、Missile::kill が spec を戻す）。hasLaunched・launchedT・target は無い
            assert launched,'a killed missile was launched (only flights end in a kill while the own fighter is alive)'
            raw[who]['weapon']['missiles'].append(dict(fullName=who+':Missile'+str(len(raw[who]['weapon']['missiles'])),isAlive=False,spec=dict(weapon='missile')))
        else:
            raw[who]['weapon']['missiles'].append(dict(isAlive=alive,hasLaunched=launched,launchedT=(now-ft) if launched else None,
                target=dict(p=rot(stored,angle),v=rot(v,angle),t=now-age,id=key),mode='GUIDED'))
        out.append((who,alive,launched,ft,tuple(p)))
    return out


def run(mod,own,scene,mset,mws,t,action,yaw,angle,layout):
    a,name,raw=world(own,scene,mws,yaw,angle,layout)
    T.CLOCK['t']=0.;mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
    T.CLOCK['t']=t;missiles=attach(raw,own,mset,layout,angle,NOW0+t)
    result=mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
    return dict(result),copy.deepcopy(a._s1_last_decision),a,missiles


def indep_changed(d):
    if d.get('intervenes'):return True
    unknown=False
    for k in ('p1','l1'):
        r=d.get(k)
        if r is None:continue
        if str(r['reason']).startswith('invalid'):unknown=True
        elif r['applied']:return True
    return None if unknown else False


def indep_pd(own,base_d,missiles,own_mws,yaw,angle,layout,original):
    """独立の期待値：(turnの番号 or None, reason, 選んだ弾)。方位は親座標で計算し、stub の dirPtoH（機首の方位で回す）で機体の水平座標へ移す。"""
    strikers=base_d.get('strikers')
    if strikers is None:return None,'no S1 roles',None
    if own in strikers:return None,'striker',None
    recent=[(ft,p) for who,alive,launched,ft,p in missiles if who==own and alive and launched and ft<=15.]
    if not recent:return None,'no recent own launch',None
    pick=min(recent)
    changed=indep_changed(base_d)
    if changed is None:return None,'unknown other rules',pick
    if changed:return None,'turn set by another rule',pick
    if own_mws is None:return None,'unknown own MWS',pick
    if own_mws:return None,'own MWS',pick
    me=rot(own_team_position(own,layout),angle);tgt=rot(pick[1],angle)
    ax,ay=me[0]-tgt[0],me[1]-tgt[1]
    if math.hypot(ax,ay)<=1e-6:return None,'target above own position',pick
    psi=yaw+angle;bx=math.cos(psi)*ax+math.sin(psi)*ay;by=-math.sin(psi)*ax+math.cos(psi)*ay
    return nearest(TURN_TABLE,math.atan2(by,bx),original),'drag after own launch',pick


def sweep(mutate=False,bases=tuple(BASE_SETS),geoms=GEOMS):
    c=dict(cases=0,applied=0,changed=0,by_reason={},by_base={})
    for base in bases:
        set_flags(BASE_SETS[base],True)
        for layout,own,mset,scene,mws,t,(yaw,angle) in itertools.product(('A','B','D'),('F1','F2','F3','F4'),MSETS,(0,2,3,17),('none','ahead_left10'),(0.,630.),geoms):
            for turn in (0,5,10):
                action=dict(turn=turn,pitch=4,target=min(1,len(T.SCENES[scene])),shotInterval=3,shotThreshold=2)
                base_r,base_d,base_a,missiles=run(base_adapter,own,scene,mset,mws,t,action,yaw,angle,layout)
                got_r,got_d,got_a,_=run(adapter,own,scene,mset,mws,t,action,yaw,angle,layout)
                idx,reason,pick=indep_pd(own,base_d,missiles,mws!='none',yaw,angle,layout,base_r['turn'])
                want_r=dict(base_r)
                if idx is not None:want_r['turn']=idx
                r=got_d.get('pd')
                if mutate:
                    if got_r!=want_r or r is None or bool(r['applied'])!=(idx is not None) or r['reason']!=reason:return 'detected'
                    # PD2：記録した発射済みの数・搭載の数（Host検査器は「発射済み＝搭載−残弾」で照合する）
                    if r['launched']!=sum(1 for who,alive,launched,_,_ in missiles if who==own and launched) or r['total']!=sum(1 for m in missiles if m[0]==own):return 'detected'
                    if pick is not None and (r['flight_time'] is None or abs(r['flight_time']-pick[0])>1e-9 or any(abs(x-y)>1e-6 for x,y in zip(r['target_p'],pick[1]))):return 'detected'
                    continue
                key=(base,layout,own,mset,scene,mws,t,yaw,angle,turn)
                assert got_r==want_r,(key,got_r,want_r,r)
                # PD の前の turn：EV1（最後の段、自機MWSの行だけ）の前の turn
                before_pd=base_d['ev1']['nn_turn'] if 'ev1' in base_d else base_r['turn']
                assert r['reason']==reason and r['nn_turn']==before_pd,(key,r,reason)
                assert {k:v for k,v in got_d.items() if k not in ('pd','applied_turn','ev1')}=={k:v for k,v in base_d.items() if k not in ('applied_turn','ev1')},key
                if 'ev1' in base_d:
                    # PD の後の EV1 の記録は、PD が当たった行（自機MWSなし）では PD の turn から始まる（EV1 は自機MWSの行だけを変える）
                    assert got_d['ev1']==(dict(base_d['ev1'],nn_turn=idx,applied_turn=idx) if idx is not None else base_d['ev1']),(key,got_d['ev1'],base_d['ev1'])
                else:assert 'ev1' not in got_d
                assert got_d['applied_turn']==(idx if idx is not None else base_d['applied_turn']),(key,got_d['applied_turn'])
                assert getattr(got_a,'_evf_memory',None)==getattr(base_a,'_evf_memory',None),key   # EVF の記録（回避していない行は NN の値だけ）は変わらない
                # 記録した自機の弾：生きている発射済みの自機の弾の (飛翔時間, 推定目標〈自チーム座標〉)、発射済みの数・搭載の数
                own_m=[(ft,p) for who,alive,launched,ft,p in missiles if who==own and alive and launched]
                assert r['launched']==sum(1 for who,alive,launched,_,_ in missiles if who==own and launched) and r['total']==sum(1 for m in missiles if m[0]==own),(key,r)
                assert len(r['missiles'])==len(own_m) and all(abs(a[0]-b[0])<=1e-12 and all(abs(x-y)<=1e-6 for x,y in zip(a[1],b[1])) for a,b in zip(r['missiles'],own_m)),(key,r['missiles'],own_m)
                if pick is not None:
                    assert abs(r['flight_time']-pick[0])<=1e-12 and all(abs(x-y)<=1e-6 for x,y in zip(r['target_p'],pick[1])),(key,r,pick)
                else:assert r['flight_time'] is None and r['target_p'] is None,(key,r)
                if idx is None:
                    assert not r['applied'] and r['applied_turn']==before_pd and r['bearing'] is None,(key,r)
                else:
                    assert r['applied'] and r['applied_turn']==idx and math.isfinite(r['bearing']) and 'body_relative_bearing' in r,(key,r)
                    me=own_team_position(own,layout);away=math.atan2(me[1]-pick[1][1],me[0]-pick[1][0])
                    assert abs(ang(r['bearing']-away))<1e-9,(key,r['bearing'],away)
                    c['applied']+=1;c['changed']+=idx!=base_r['turn']
                c['by_reason'][reason]=c['by_reason'].get(reason,0)+1;c['by_base'][base]=c['by_base'].get(base,0)+1;c['cases']+=1
    return c


def flag_off_equal():
    """旗 POST_LAUNCH_DRAG=False なら EVF adapter と、返す行動・判断・EVF の記録が完全一致（pd の記録も付かない）。"""
    n=0
    for base in BASE_SETS:
        set_flags(BASE_SETS[base],False)
        for layout,own,mset,scene,mws,t,(yaw,angle) in itertools.product(('A','D'),('F1','F2','F3','F4'),('none','recent','two_recent','mixed'),(0,2,3),('none','ahead_left10'),(0.,630.),GEOMS):
            action=dict(turn=(0,5,10)[n%3],pitch=4,target=min(1,len(T.SCENES[scene])),shotInterval=1,shotThreshold=2)
            a=run(adapter,own,scene,mset,mws,t,action,yaw,angle,layout);b=run(base_adapter,own,scene,mset,mws,t,action,yaw,angle,layout)
            assert a[0]==b[0] and a[1]==b[1] and 'pd' not in a[1] and getattr(a[2],'_evf_memory',None)==getattr(b[2],'_evf_memory',None);n+=1
    return n


def deploy_check(functions):
    """実R0の deploy（hook なし：期待する行動を渡す／hook あり：PD adapter が turn を差し替える）の出力が一致し、PD の差し替えが出力まで届く。"""
    set_flags(BASE_SETS['L2'],True);n=dict(cases=0,changed=0,changed_reaches_output=0,applied_unchanged=0)
    for layout,own,mset,scene,(yaw,angle) in itertools.product(('A','D'),('F1','F2','F3'),('recent','two_recent','mixed','old'),(0,3),GEOMS):
        for turn in (0,5,10):
            incoming=dict(turn=turn,pitch=4,target=0,shotInterval=3,shotThreshold=2)
            base_r,base_d,_,missiles=run(base_adapter,own,scene,mset,'none',0.,incoming,yaw,angle,layout)
            idx,_,_=indep_pd(own,base_d,missiles,False,yaw,angle,layout,base_r['turn'])
            want_r=dict(base_r)
            if idx is not None:want_r['turn']=idx
            outs=[]
            for k,fn in enumerate(functions):
                a,name,raw=world(own,scene,'none',yaw,angle,layout);T.CLOCK['t']=0.;attach(raw,own,mset,layout,angle,NOW0)
                fn(a,[dict(want_r)] if k==0 else [dict(incoming)]);outs.append(T.output(a,name))
            assert outs[0]==outs[1],(layout,own,mset,scene,yaw,angle,turn)
            if want_r!=base_r:
                n['changed']+=1
                a,name,raw=world(own,scene,'none',yaw,angle,layout);T.CLOCK['t']=0.;attach(raw,own,mset,layout,angle,NOW0);functions[0](a,[dict(base_r)])
                n['changed_reaches_output']+=T.output(a,name)!=outs[0]
            elif idx is not None:n['applied_unchanged']+=1
            n['cases']+=1
    assert n['changed']>0 and n['changed_reaches_output']==n['changed'],n
    return n


def reference_units():
    n=0
    assert pd.WINDOW_S==15.;n+=1
    assert pd.latest([]) is None and pd.latest([(15.0001,(0.,0.,0.))]) is None;n+=2
    assert pd.latest([(15.,(1.,2.,3.))])==(15.,(1.,2.,3.)) and pd.latest([(3.,(5.,0.,0.)),(3.,(4.,9.,0.)),(1.,(9.,9.,9.)),(20.,(0.,0.,0.))])==(1.,(9.,9.,9.));n+=2
    assert pd.latest([(3.,(5.,0.,0.)),(3.,(4.,9.,0.))])==(3.,(4.,9.,0.));n+=1   # 同じ飛翔時間は位置の辞書順
    for bad in ([(math.nan,(0.,0.,0.))],[(-1.,(0.,0.,0.))],[(1.,(0.,math.inf,0.))],[(1.,(0.,0.))],[(True,(0.,0.,0.))],[(1.,(0.,0.,0.),0)],[(1.,(None,0.,0.))]):
        try:pd.latest(bad);raise AssertionError(bad)
        except (ValueError,TypeError):n+=1
    keep=lambda r,reason:not r['applied'] and r['reason']==reason and r['bearing'] is None
    M=[(4.,(10000.,0.,-5000.))]
    assert keep(pd.decide('F1',(0.,0.,0.),M,None,False,False),'no S1 roles');n+=1
    assert keep(pd.decide('F1',(0.,0.,0.),M,['F1'],False,False),'striker');n+=1
    assert keep(pd.decide('F1',(0.,0.,0.),[(16.,(1.,0.,0.))],['F4'],False,False),'no recent own launch');n+=1
    assert keep(pd.decide('F1',(0.,0.,0.),M,['F4'],None,False),'unknown other rules') and keep(pd.decide('F1',(0.,0.,0.),M,['F4'],True,False),'turn set by another rule');n+=2
    assert keep(pd.decide('F1',(0.,0.,0.),M,['F4'],False,None),'unknown own MWS') and keep(pd.decide('F1',(0.,0.,0.),M,['F4'],False,True),'own MWS');n+=2
    assert keep(pd.decide('F1',(10000.,0.,0.),M,['F4'],False,False),'target above own position');n+=1
    r=pd.decide('F1',(0.,0.,0.),M,['F4'],False,False);assert r['applied'] and abs(abs(r['bearing'])-math.pi)<1e-12 and r['flight_time']==4. and r['target_p']==[10000.,0.,-5000.];n+=1
    r=pd.decide('F1',(0.,0.,0.),[(4.,(0.,10000.,0.))],['F4'],False,False);assert abs(r['bearing']+math.pi/2)<1e-12;n+=1   # 目標が +y なら −y へ
    r=pd.decide('F1',(5000.,5000.,0.),[(4.,(0.,0.,0.))],['F4'],False,False);assert abs(r['bearing']-math.pi/4)<1e-12;n+=1
    try:pd.decide('F1',(0.,math.nan,0.),M,['F4'],False,False);raise AssertionError
    except ValueError:n+=1
    return n


def main():
    l2zip=ROOT/'submissions/learnerr0_l2_v120_20261128_experimental.zip'
    patched=zipfile.ZipFile(l2zip).read('R8ContestPyAgentSample01.py').decode();source=T.restore(patched)
    assert T.transform(source)==patched==zipfile.ZipFile(EVF_SOURCE/'LF_candidate.zip').read('R8ContestPyAgentSample01.py').decode().replace('\t\t_s1_control_evasion(self)\n','').replace(
        'from .s1_adapter import apply_turn as _s1_apply_turn, reset_agent as _s1_reset_agent, control_evasion as _s1_control_evasion\n','from .s1_adapter import apply_turn as _s1_apply_turn, reset_agent as _s1_reset_agent\n',1)
    def deploy(tree):return next(n for c in tree.body if isinstance(c,ast.ClassDef) for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='deploy')
    ns=dict(np=types.SimpleNamespace(zeros=lambda shape,**kw:T.Vec([0]*shape[0]),array=lambda a:T.Vec(a),float32=float,inf=float('inf'),linalg=types.SimpleNamespace(norm=lambda v:math.sqrt(sum(x*x for x in v)))),
      atan2=math.atan2,cos=math.cos,sin=math.sin,Track3D=lambda:T.Track((0.,0.,0.),(0.,0.,0.)),calcRNorm=T.fake_rnorm,_s1_apply_turn=adapter.apply_turn)
    functions=[]
    for tree in (ast.parse(source),ast.parse(patched)):
        local=dict(ns);exec(compile(ast.Module(body=[deploy(tree)],type_ignores=[]),'<actual-R0-PD-deploy>','exec'),local);functions.append(local['deploy'])
    res=sweep()
    br=res['by_reason']
    for reason in ('no recent own launch','turn set by another rule','own MWS','striker','target above own position','drag after own launch'):assert br.get(reason,0)>0,(reason,br)
    assert res['applied']>0 and res['changed']>0,res
    deploy_res=deploy_check(functions)
    equal=flag_off_equal()
    # 変異：実装側を変えると、独立の期待値（本来の規則）との食い違いで必ず検出される
    mutants={}
    small=dict(bases=('L2',),geoms=GEOMS)
    def trial(label,**kw):
        try:mutants[label]=sweep(mutate=True,**dict(small,**kw))
        except AssertionError:mutants[label]='detected'
    for label,w in (('window 14.9 s',14.9),('window 15.1 s',15.1)):
        pd.WINDOW_S=w;trial(label);pd.WINDOW_S=15.
    orig_decide=pd.decide;orig_latest=pd.latest;orig_changed=adapter._turn_changed;orig_missiles=adapter._own_missiles
    def toward(*args):
        r=orig_decide(*args)
        if r['applied']:r=dict(r,bearing=ang(r['bearing']+math.pi))
        return r
    def flip_y(*args):
        r=orig_decide(*args)
        if r['applied']:r=dict(r,bearing=-r['bearing'])
        return r
    for label,fn in (('toward the target',toward),('y sign flipped',flip_y)):
        pd.decide=fn;trial(label);pd.decide=orig_decide
    def oldest(missiles):
        rec=[(float(ft),tuple(float(x) for x in tp)) for ft,tp in missiles if ft<=pd.WINDOW_S]
        return max(rec) if rec else None
    pd.latest=oldest;trial('oldest recent missile');pd.latest=orig_latest
    adapter._turn_changed=lambda d:False;trial('ignore other rules');adapter._turn_changed=orig_changed
    pd.decide=lambda own,p,m,s,c,mws:orig_decide(own,p,m,s,c,False if mws is not None else None);trial('apply under own MWS');pd.decide=orig_decide
    pd.decide=lambda own,p,m,s,c,mws:orig_decide(own,p,m,[] if s is not None else None,c,mws);trial('apply to strikers');pd.decide=orig_decide
    # PD2：PD探索で凍結した版（どの弾でも先に hasLaunched を読む）と、生きていない弾を発射済みに数えない版を検出する
    adapter._own_missiles=pd_adapter._own_missiles;trial('hasLaunched read before isAlive (the PD exploration adapter)');adapter._own_missiles=orig_missiles
    def dead_not_launched(agent,my_obs):
        out,launched,total=orig_missiles(agent,my_obs)
        return out,launched-sum(1 for m in my_obs.at_p('/weapon/missiles') if not m.at('isAlive')()),total
    adapter._own_missiles=dead_not_launched;trial('killed missiles not counted as launched');adapter._own_missiles=orig_missiles
    def no_extrapolation(agent,my_obs):
        out=[];launched=0;total=0
        for m in my_obs.at_p('/weapon/missiles'):
            total+=1
            if not m.at('hasLaunched')():continue
            launched+=1
            if not m.at('isAlive')():continue
            tr=FakeTrack3D(m.at('target'))
            out.append((float(agent.manager.getTime()-m.at('launchedT')()),tuple(float(x) for x in agent.teamOrigin.relPtoB(tr.pos()))))
        return out,launched,total
    adapter._own_missiles=no_extrapolation;trial('no extrapolation');adapter._own_missiles=orig_missiles
    def parent_frame(agent,my_obs):
        out,launched,total=orig_missiles(agent,my_obs)
        return [(ft,tuple(agent.teamOrigin.relBtoP(list(p)))) for ft,p in out],launched,total
    adapter._own_missiles=parent_frame;trial('parent frame target');adapter._own_missiles=orig_missiles
    def all_friends(agent,my_obs):
        out=[];launched=0;total=0
        for o in agent.ourObservables:
            got,l,tt=orig_missiles(agent,o);out+=got;launched+=l;total+=tt
        return out,launched,total
    adapter._own_missiles=all_friends;trial('all friendly missiles');adapter._own_missiles=orig_missiles
    assert all(v=='detected' for v in mutants.values()),mutants
    # (5) PD探索の先頭jobの再現（PD2で足した確かめ）：kill された弾の native の形で、PD探索の adapter（pd_adapter）は invalid: 'hasLaunched' を記録して
    # 土台の turn のまま返し、PD2 の adapter は生きていない弾を発射済みに数えて正しく評価する（ほかの弾・ほかの段は変わらない）
    regress={}
    for layout,own,mset,(yaw,angle) in itertools.product(('A','D'),('F1','F2','F3','F4'),('dead_recent','two_recent','mixed'),GEOMS):
        for mod in (pd_adapter,base_adapter):
            for k,v in L2_FLAGS.items():setattr(mod,k,v)
        pd_adapter.POST_LAUNCH_DRAG=True;set_flags(BASE_SETS['L2'],True)
        action=dict(turn=5,pitch=4,target=0,shotInterval=3,shotThreshold=2);out=[]
        for mod in (pd_adapter,adapter):
            a,name,raw=world(own,0,'none',yaw,angle,layout);T.CLOCK['t']=0.;missiles=attach(raw,own,mset,layout,angle,NOW0)
            # どの組にも、kill された自機の弾を1つ足す
            raw[own]['weapon']['missiles'].append(dict(fullName=own+':MissileK',isAlive=False,spec=dict(weapon='missile')))
            r=mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action));out.append((r,copy.deepcopy(a._s1_last_decision)))
        (old_r,old_d),(new_r,new_d)=out;key=(layout,own,mset,yaw,angle)
        assert old_d['pd']['reason']=="invalid: 'hasLaunched'" and not old_d['pd']['applied'] and old_r['turn']==old_d['pd']['nn_turn'],(key,old_d['pd'])
        mine=[x for x in missiles if x[0]==own]
        assert new_d['pd']['launched']==sum(1 for x in mine if x[2])+1 and new_d['pd']['total']==len(mine)+1,(key,new_d['pd'])
        assert not new_d['pd']['reason'].startswith('invalid'),(key,new_d['pd'])
        assert len(new_d['pd']['missiles'])==sum(1 for x in mine if x[1] and x[2]),(key,new_d['pd'])
        assert {k:v for k,v in new_d.items() if k not in ('pd','applied_turn')}=={k:v for k,v in old_d.items() if k not in ('pd','applied_turn')},key
        regress[new_d['pd']['reason']]=regress.get(new_d['pd']['reason'],0)+1
    assert regress.get('drag after own launch',0)>0,regress
    # 失敗の切り分け：直前の行動のまま返し reason='invalid: …' を記録（ほかの段の記録・行動は変えない）
    set_flags(BASE_SETS['L2'],True);inc=dict(turn=5,pitch=4,target=0,shotInterval=3,shotThreshold=2);fails={}
    want=run(base_adapter,'F1',0,'recent','none',0.,inc,.7,0.,'A')
    ok=run(adapter,'F1',0,'recent','none',0.,inc,.7,0.,'A');assert ok[1]['pd']['applied'],ok[1]['pd']
    for label,setup,undo in (('Time',lambda:FAIL.__setitem__('time',True),lambda:FAIL.__setitem__('time',False)),
                             ('Track3D',lambda:FAIL.__setitem__('track',True),lambda:FAIL.__setitem__('track',False))):
        setup();r=run(adapter,'F1',0,'recent','none',0.,inc,.7,0.,'A');undo()
        assert r[0]==want[0] and r[1]['pd']['reason'].startswith('invalid: native') and not r[1]['pd']['applied'] and r[1]['applied_turn']==want[1]['applied_turn'],(label,r[1]['pd'])
        assert {k:v for k,v in r[1].items() if k!='pd'}==want[1];fails[label]=r[1]['pd']['reason']
    a,name,raw=world('F1',0,'none',.7,0.,'A');T.CLOCK['t']=0.;del raw['F1']['weapon']['missiles']
    r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(inc))
    assert r==inc and a._s1_last_decision['pd']['reason']=='invalid: own missiles missing';fails['missing']=a._s1_last_decision['pd']['reason']
    a,name,raw=world('F1',0,'none',.7,0.,'A');T.CLOCK['t']=0.;attach(raw,'F1','recent','A',0.,NOW0);raw['F1']['weapon']['missiles'][0]['target']['p'][1]=math.nan
    r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(inc))
    assert r==inc and a._s1_last_decision['pd']['reason']=='invalid: non-finite own missile';fails['nan']=a._s1_last_decision['pd']['reason']
    a,name,raw=world('F1',0,'none',.7,0.,'A');T.CLOCK['t']=0.;attach(raw,'F1','recent','A',0.,NOW0);a.dstAz_relative=False
    r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(inc))
    assert r==inc and 'requires the frozen R0 body-relative' in a._s1_last_decision['pd']['reason'];fails['absolute']=a._s1_last_decision['pd']['reason']
    units=reference_units()
    # 静的な確かめ：判断モジュールの import は math と相対 import だけ（PD の段の中の ASRCAISim1.core の遅延 import 1つを除く）
    helpers=sorted(p.name for p in (HERE/'helpers').glob('*.py'))
    imports=set();lazy=[]
    for f in helpers:
        if f in ('s1_reference.py','s1_arm.py'):continue
        tree=ast.parse((HERE/'helpers'/f).read_text())
        inside={}
        for fn in ast.walk(tree):
            if isinstance(fn,ast.FunctionDef):
                for n in ast.walk(fn):inside.setdefault(id(n),fn.name)
        for n in ast.walk(tree):
            if isinstance(n,ast.Import):
                assert id(n) not in inside,(f,'import inside a function');imports|={a.name.split('.')[0] for a in n.names}
            elif isinstance(n,ast.ImportFrom) and n.level==0:
                if id(n) in inside:lazy.append((f,inside[id(n)],n.module,[a.name for a in n.names]))
                else:imports.add(n.module)
    assert imports<={'math'},imports
    assert lazy==[('s1_adapter.py','_own_missiles','ASRCAISim1.core',['Time','Track3D'])],lazy
    same=[f for f in helpers if f not in ('pd_reference.py','s1_adapter.py','s1_arm.py')]
    for f in same:assert sha(HERE/'helpers'/f)==sha(EVF_SOURCE/'helpers'/f),f
    for f in ('s1_adapter.py','pd_reference.py'):
        text=(HERE/'helpers'/f).read_text();assert '.truth' not in text and 'isSame' not in text and 'UUID' not in text.replace('No UUID or IRST order is consulted',''),f
    old=(EVF_SOURCE/'helpers'/'s1_adapter.py').read_text().splitlines();new=(HERE/'helpers'/'s1_adapter.py').read_text().splitlines()
    removed=[l for l in difflib.ndiff(old,new) if l.startswith('- ')]
    assert removed==['- false（またはs1_armに定数が無い）なら control_evasion は何もせず、apply_turn は E2 の adapter（旗の値ごと）と同じ行動・判断を返す。"""'],removed
    # PD2 の adapter と PD探索の adapter の違いは _own_missiles の読み順（2行を消し、注記2行を含む5行を足した）だけ
    old_pd=(PD_SOURCE/'helpers'/'s1_adapter.py').read_text().splitlines();new_pd=(HERE/'helpers'/'s1_adapter.py').read_text().splitlines()
    ops=[(op,old_pd[i1:i2],new_pd[j1:j2]) for op,i1,i2,j1,j2 in difflib.SequenceMatcher(a=old_pd,b=new_pd,autojunk=False).get_opcodes() if op!='equal']
    fix=[l for op,a,b in ops for l in b];gone=[l for op,a,b in ops for l in a]
    assert gone==["        if not bool(m.at('isAlive')()):",'            continue'],gone
    assert [l.strip() for l in fix if not l.strip().startswith('#')]==["if not bool(m.at('isAlive')()):",'launched += 1','continue'],fix
    for f in ('pd_reference.py','s1_arm.py'):assert sha(HERE/'helpers'/f)==sha(PD_SOURCE/'helpers'/f),f
    checks=dict(status='passed',sweep=res,deploy=deploy_res,mutants=mutants,flag_off_equalities=equal,reference_unit_checks=units,failure_isolation=fails,
      killed_missile_regression=regress,adapter_diff_from_PD=dict(removed=gone,added=fix),
      stdlib_only_imports=sorted(imports),lazy_native_imports=lazy,reference_bytes_equal_EVF=same,track_truth_not_referenced_in_submission_modules=True,
      adapter_lines_removed_from_EVF=removed,constants=dict(WINDOW_S=pd.WINDOW_S),native_compatibility_claimed=False,performance_claimed=False,
      files_sha256={n:sha(HERE/n) for n in ('package.py','test_agent.py',*('helpers/'+h for h in helpers))})
    save(HERE/'local_checks.json',checks);print({k:v for k,v in checks.items() if k not in ('files_sha256',)})

if __name__=='__main__':main()
