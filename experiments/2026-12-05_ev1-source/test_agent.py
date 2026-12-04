"""EV1 adapterを、T1 adapter（T1 sourceの実bytes＝T1の候補ZIPと同一、T1の検査 local_checks.json 合格）に対して照合する。native互換性は別途Kaggle。
期待値は「T1 adapter（T1の旗 on／off）が返す行動・判断」に、この検査内で独立に書いたEV1の規則を重ねたもの：
自機MWSが作動している行だけ、MWSの航跡の方向の和を機体の水平座標へ移し（stubの dirPtoH）、その方位 β（右が正）の大きさが45°以下
（誘導弾が機首の±45°以内から来た）なら、turn を β＞0 で +45°（evasion_turnTable の最後）、β≤0 で −45°（最初）の番号にする（背にする方位から機首側へ45°）。
pitch・target・射撃設定・ほかの記録は変えない。判断には ev1 の記録が足され、当てた行は decision['applied_turn'] も変わる。
実R0のdeployを通しても一致し差し替えが出力まで届くこと、変異を必ず検出すること、旗 EVASION_TOWARD_NOSE=False でT1 adapterと完全一致すること、
失敗しても直前の行動のまま返すことも確かめる。"""
import ast,copy,difflib,itertools,math,random,sys,types,zipfile,zlib
from common import HERE,ROOT,save,sha
T1_HELPERS=ROOT/'experiments/2026-12-05_t1-source/helpers'
BASE=ROOT/'submissions/learnerr0_v120_20261112_ready.zip'
for name,path in (('ev1_test',HERE/'helpers'),('t1_orig',T1_HELPERS)):
 pkg=types.ModuleType(name);pkg.__path__=[str(path)];sys.modules[name]=pkg
import ev1_test.s1_adapter as adapter
import ev1_test.ev1_reference as ev1
import t1_orig.s1_adapter as t1_adapter
IMPORT='from .s1_adapter import apply_turn as _s1_apply_turn, reset_agent as _s1_reset_agent\n'
HOOK='\t\t\tmyAction=_s1_apply_turn(self,pIdx,parentFullName,myMotion,myObs,myMWS,myAction)\n'
RESET='\t\t_s1_reset_agent(self)\n'
def transform(source):
 assert source.count('myAction=action[pIdx]\n')==1 and source.count('def validate(self):\n')==1
 return IMPORT+source.replace('myAction=action[pIdx]\n','myAction=action[pIdx]\n'+HOOK).replace('def validate(self):\n','def validate(self):\n'+RESET)
def restore(source):
 assert source.startswith(IMPORT) and source.count(HOOK)==1 and source.count(RESET)==1
 return source.removeprefix(IMPORT).replace(HOOK,'').replace(RESET,'')

RANGE=dict(value=.1);CLOCK=dict(t=0.);BREAK=dict(ident=None)
def fake_rnorm(*args):return RANGE['value']
fake=types.ModuleType('t1_fake_agent_module');fake.calcRNorm=fake_rnorm;sys.modules['t1_fake_agent_module']=fake
class AgentStub(types.SimpleNamespace):pass
AgentStub.__module__='t1_fake_agent_module'

class RuntimeTable(list):
 def __bool__(self):raise ValueError("numpy table has no scalar truth value")

class Vec(list):
 def __iadd__(self,v):self[:]=[a+b for a,b in zip(self,v)];return self
 def __itruediv__(self,v):self[:]=[a/v for a in self];return self

class Obs:
 def __init__(self,value):self.value=value
 def __call__(self):return self.value
 def at(self,key):return Obs(self.value[key])
 def __getitem__(self,key):return Obs(self.value[key])
 def at_p(self,path):
  v=self.value
  for k in path.strip('/').split('/'):v=v[k]
  return Obs(v)
 def contains_p(self,path):
  try:self.at_p(path);return True
  except KeyError:return False
 def items(self):return [(k,Obs(v)) for k,v in self.value.items()]
 def __iter__(self):return iter([Obs(v) for v in self.value])

class Motion:
 def __init__(self,p,v=(300,0,0),yaw=0):self.p=p;self.v=v;self.yaw=yaw
 def pos(self):return self.p
 def vel(self):return self.v
 def getHeight(self):return -self.p[2]
 def getAZ(self):return self.yaw
 def dirHtoP(self,v,*args):return Vec([math.cos(self.yaw)*v[0]-math.sin(self.yaw)*v[1],math.sin(self.yaw)*v[0]+math.cos(self.yaw)*v[1],v[2]])
 def dirPtoH(self,v,*args):return Vec([math.cos(self.yaw)*v[0]+math.sin(self.yaw)*v[1],-math.sin(self.yaw)*v[0]+math.cos(self.yaw)*v[1],v[2]])

class Origin:
 def __init__(self,angle=0):self.motion=Motion((0,0,0),yaw=angle)
 def relPtoB(self,v):return self.motion.dirPtoH(v)
 def relBtoP(self,v):return self.motion.dirHtoP(v)

class Track:
 """観測航跡の境界stub。isSameは対象の同一性（配布の truth 比較に相当）。truth属性は既存deployの射撃間隔が使う。"""
 def __init__(self,p=None,v=None,ident=None):
  if isinstance(p,Obs):
   d=p.value
   if BREAK['ident'] is not None and d['id']==BREAK['ident']:raise RuntimeError('native Track3D construction failed')
   p,v,ident=tuple(d['p']),tuple(d['v']),d['id']
  self.p=p;self.v=v;self.ident=ident;self.truth=ident if ident is not None else 'no-target'
 def isSame(self,other):return self.ident is not None and other.ident is not None and self.ident==other.ident
 def to_json(self):return {'p':list(self.p),'id':self.ident}
 def pos(self):return self.p
 def vel(self):return self.v

def launchable(track):return True

# 自チーム座標。自軍護衛対象機は原点、味方はx=10〜40km（F4が最前＝突破役）。
TRACKS=dict(FA=((60000.,20000.,-3000.),(-400.,0.,0.)),ESC=((125000.,0.,-10000.),(0.,250.,0.)),
            IN_NEAR=((-10000.,20000.,-3000.),(200.,-400.,0.)),IN_NEAR2=((-2000.,-15000.,-3000.),(100.,450.,0.)),
            IN_FAR=((-30000.,-60000.,-3000.),(100.,400.,0.)),OUT_HALF=((5000.,10000.,-3000.),(-300.,-300.,0.)),
            RECEDE=((-5000.,5000.,-3000.),(-300.,300.,0.)),SLOW=((-5000.,0.,-3000.),(100.,0.,0.)),EDGE_X=((0.,8000.,-3000.),(0.,-400.,0.)),
            ESC_LOW=((125000.,30000.,-9000.),(0.,250.,0.)),ESC_FAST=((125000.,-30000.,-10000.),(0.,400.,0.)),
            CLIMB=((45000.,3000.,-1000.),(-20.,0.,-250.)),HEAD_SLOW=((70000.,1000.,-10000.),(-80.,0.,0.)),HEAD_MID=((80000.,5000.,-10000.),(-200.,0.,0.)),
            ESC_40=((130000.,0.,-10000.),(0.,250.,0.)),ESC_NEAR=((110000.,8000.,-10200.),(0.,-250.,0.)),ESC_FAR=((150000.,40000.,-9800.),(200.,0.,0.)),
            PERP300=((75000.,0.,-10000.),(0.,500.,0.)),CHASE=((62000.,1000.,-10000.),(250.,0.,0.)),CHASE_UP=((55000.,0.,-14000.),(0.,0.,-400.)),
            NEAR_SLOW=((45000.,3000.,-10000.),(150.,0.,0.)),FAST_HEAD=((90000.,-10000.,-9000.),(-450.,30.,0.)))
SCENES={0:(),1:('FA',),2:('IN_NEAR',),3:('FA','IN_NEAR','ESC'),4:('IN_FAR','OUT_HALF','RECEDE','SLOW','EDGE_X'),
        5:('FA','IN_NEAR2','IN_NEAR','IN_FAR'),6:('FA','ESC','OUT_HALF','RECEDE','SLOW','IN_NEAR'),7:('IN_NEAR2','FA'),
        8:('ESC','ESC_LOW','ESC_FAST','FA'),9:('ESC_LOW','ESC'),10:('CLIMB','HEAD_SLOW','HEAD_MID','IN_NEAR'),11:('ESC_40','FA','ESC_NEAR'),12:('ESC_FAR','ESC_NEAR','IN_NEAR','ESC'),13:('FA','ESC_40'),
        14:('PERP300','CHASE','HEAD_SLOW','ESC'),15:('RECEDE','FA','PERP300','NEAR_SLOW'),16:('CHASE_UP','FAST_HEAD','ESC_NEAR','CHASE','SLOW')}
ESCORT_TRACKS={'ESC','ESC_40','ESC_NEAR','ESC_FAR'}   # 独立の期待値：x 105〜155km・高度10000±500m・水平速度180〜330m/s を満たすのは ESC だけ（ESC_LOWは高度、ESC_FASTは速度で外れる）
# T1用の航跡（自チーム座標）。TH_NEAR/TH_FAR/TH_ALT6/TH_EDGE_IN：条件を満たし得る。TH_LOW：高度5,999m（満たさない）。TH_ESCLIKE：相手護衛の特徴を満たす（除く）。
# TH_EDGE_IN：配置Aの突破役F4（40km,0,高度10km）から79.2km、TH_EDGE_OUT：80.5km（速さ400m/sで護衛でない）。TH_ABOVE：高度14km、自機2,000mなら3次元80.4km・水平79.5km。
T1_TRACKS=dict(TH_NEAR=((100000.,10000.,-9000.),(-300.,0.,0.)),TH_FAR=((150000.,-40000.,-11000.),(-250.,100.,0.)),
  TH_LOW=((90000.,5000.,-5999.),(-300.,0.,0.)),TH_ALT6=((95000.,-5000.,-6000.),(-300.,0.,0.)),
  TH_ESCLIKE=((120000.,20000.,-10100.),(0.,250.,0.)),TH_EDGE_IN=((119000.,5000.,-10000.),(-400.,0.,0.)),
  TH_EDGE_OUT=((120000.,9000.,-10000.),(-400.,0.,0.)),TH_ABOVE=((119500.,0.,-14000.),(-400.,0.,0.)))
TRACKS.update(T1_TRACKS)
SCENES.update({17:('ESC','TH_NEAR'),18:('ESC','TH_FAR','TH_LOW'),19:('TH_ALT6','ESC','TH_ESCLIKE'),20:('TH_LOW','TH_ESCLIKE','ESC'),
  21:('TH_FAR',),22:('FA','TH_NEAR','ESC','IN_NEAR'),23:('ESC','TH_EDGE_IN'),24:('ESC','TH_EDGE_OUT'),25:('ESC','TH_ABOVE')})
AMMO=dict(v=4,zero=None)   # zero：自機以外で弾0にする味方（守り役の入れ替わりの検査）
MISSILES={'none':()}
# 守りの位置 S＝護衛＋(40km,0)。A・B：守り役F3は10km（ひもの内側）。C：護衛が(0,5km)、守り役F1は30km（F1の弾0ならF2の36km）。
# D：F1・F2がSから同じ20km（名前の順でF1）。E：F1がSからちょうど15km（戻さない）、F1の弾0ならF2の30km。F：守り役F2がSから60km（後方）。
LAYOUTS={'A':dict(F1=(10000,0,-10000),F2=(20000,0,-10000),F3=(30000,0,-10000),F4=(40000,0,-10000),Escort=(0,0,-10000)),
         'B':dict(F1=(40000,30000,-10000),F2=(5000,-20000,-10000),F3=(30000,0,-10000),F4=(60000,0,-10000),Escort=(0,0,-10000)),
         'C':dict(F1=(10000,5000,-10000),F2=(20000,-25000,-10000),F3=(-20000,15000,-10000),F4=(60000,0,-10000),Escort=(0,5000,-10000)),
         'D':dict(F1=(40000,20000,-10000),F2=(40000,-20000,-10000),F3=(80000,30000,-10000),F4=(90000,0,-10000),Escort=(0,0,-10000)),
         'E':dict(F1=(25000,0,-10000),F2=(10000,0,-10000),F3=(0,50000,-10000),F4=(70000,0,-10000),Escort=(0,0,-10000)),
         'F':dict(F1=(-30000,-40000,-10000),F2=(-20000,0,-10000),F3=(-10000,60000,-10000),F4=(50000,0,-10000),Escort=(0,0,-10000))}
LAYOUT=dict(name='A');ALT=dict(v=None)
# 航跡が自機と同じ位置だと距離0（接近速度が定義できない）。配置と航跡が重ならないことを先に確かめる
assert all(TRACKS[k][0]!=pos and TRACKS[k][0]!=(pos[0],pos[1],-2000.) for L in LAYOUTS.values() for pos in L.values() for k in TRACKS)
YAWS=dict(v=.7)

def obs(ammo=4,initial=4,rcs=1,radar=True):
 o=dict(isAlive=True,weapon=dict(remMsls=ammo,missiles=[]),spec=dict(weapon=dict(numMsls=initial),stealth=dict(rcsScale=rcs),sensor={}),sensor=dict(mws=dict(track=[])))
 if radar:o['spec']['sensor']['radar']={}
 return o

def agent(own='F4',missiles='none',scene=0):
 order=('F1','F2','F3','F4','Escort')
 positions=dict(LAYOUTS[LAYOUT['name']])
 if ALT['v'] is not None:positions[own]=(positions[own][0],positions[own][1],-ALT['v'])
 team=Origin(0);raw={n:(obs(0) if n==AMMO['zero'] else obs()) if n!='Escort' else obs(0,0,16,False) for n in positions};raw[own]=obs(AMMO['v'])
 for owner,alive,launched,target in MISSILES[missiles]:
  p,v=TRACKS[target];raw[own if owner=='OWN' else owner]['weapon']['missiles'].append(dict(isAlive=alive,hasLaunched=launched,target=dict(p=list(p),v=list(v),id=target),mode='GUIDED'))
 raw[own]['shared']=dict(fighter={n:raw[n] for n in order if n!=own})
 names=[own]+[n for n in order if n!=own];motions=[Motion(team.relBtoP(positions[n]),team.relBtoP((300,0,0)),yaw=YAWS['v']) for n in names]
 parent=types.SimpleNamespace(isAlive=lambda:True,getFullName=lambda:own,observables=Obs(raw[own]),isLaunchableAt=launchable)
 a=AgentStub(parents={'0':parent},ourMotion=motions,ourObservables=[Obs(raw[n]) for n in names],teamOrigin=team,
  manager=types.SimpleNamespace(getElapsedTime=lambda:CLOCK['t'],getTime=lambda:100.+CLOCK['t'],getEpoch=lambda:0.),lastTrackInfo=[Track(*TRACKS[k],ident=k) for k in SCENES[scene]],
  dstAz_relative=True,turnTable=RuntimeTable(math.radians(x) for x in (-45,-30,-15,-10,-5,0,5,10,15,30,45)),
  actionInfos={own:types.SimpleNamespace(velRecovery=False,lastShotTimes={})},mws=[[] for n in names],use_action_mask=False,
  use_override_evasion=True,last_action_dim=10,no_vertical_maneuver=False,use_altitude_command=False,pitchTable=RuntimeTable(math.radians(x) for x in (-45,-30,-15,-10,-5,0,5,10,15)),
  always_maxAB=True,minimumV=150,minimumRecoveryV=180,minimumRecoveryDstV=200,use_Rmax_fire=True,shotIntervalTable=RuntimeTable([5,10,20,40,80]),shotThresholdTable=RuntimeTable([0,.1,.2,.3,.4,.5]),maxSimulShot=4,observables={own:{}},
  evasion_turnTable=RuntimeTable(math.radians(x) for x in (-45,-30,-15,-10,-5,0,5,10,15,30,45)),maxEnemyNum=5)
 for f in ('extractFriendObservables','extractFriendMissileObservables','extractEnemyMissileObservables'):setattr(a,f,lambda:None)
 return a,own,raw


G2H_FLAGS=dict(STRIKERS=1,INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,SUPPORT_CLOSING_DISCIPLINE=True,
  GUARD_STATION=True,GUARD_AFTER_S=0.0,ESCORT_RANGE_HOLD=True,STRIKER_CLOSING_DISCIPLINE=True,ESCORT_RANGE_BY_ALTITUDE=True,STRIKER_HOLD_ALTITUDE_M=12000.0,GUARD_HOLD_ALTITUDE_M=12000.0)
TURN_DEG=(-45,-30,-15,-10,-5,0,5,10,15,30,45)
# 自機MWSの航跡：機首からの方位（度、右が正）と俯仰（度）の組。ローカル座標の方向へは自機の yaw で回す。
# 境界の近く（44°・47°）、2本の和（前方どうし・前と後ろ・左右対称で水平成分0・後方どうし）、急な俯仰を含む。
MWS_SETS={'none':(),'ahead_left10':((-10.,0.),),'ahead_right30':((30.,5.),),'right44':((44.,0.),),'left44':((-44.,-10.),),'right47':((47.,0.),),
  'left60':((-60.,0.),),'right90':((90.,0.),),'left135':((-135.,0.),),'astern':((180.,0.),),'two_front':((-20.,0.),(35.,0.)),
  'front_and_rear':((10.,0.),(170.,0.)),'symmetric_side':((-90.,0.),(90.,0.)),'steep_front':((20.,70.),),'two_rear':((150.,0.),(-160.,0.))}
YAW_VALUES=(.7,-2.5,3.1)
TURNS=(0,3,5,10)

def output(a,name):
 info=vars(a.actionInfos[name]).copy();info['target']=info['target'].to_json()
 return dict(info=info,last=a.last_action_obs,observables=a.observables)

def set_flags(ev1_on=True,t1_on=True):
 for m in (adapter,t1_adapter):
  for k,v in G2H_FLAGS.items():setattr(m,k,v)
  m.STRIKER_THREAT_DESCENT=t1_on
 adapter.EVASION_TOWARD_NOSE=ev1_on

def mws_tracks(name,yaw):
 out=[]
 for bearing,elev in MWS_SETS[name]:
  b=yaw+math.radians(bearing);e=math.radians(elev)
  d=[math.cos(e)*math.cos(b),math.cos(e)*math.sin(b),math.sin(e)]
  out.append(types.SimpleNamespace(dir=lambda d=d:Vec(d)))
 return out

def indep_ev1(name,yaw):
 """独立の期待値：方向の和を機体の水平座標へ（stubの dirPtoH）、その方位 β の大きさ45°以下なら β＞0 で最後（+45°）、それ以外で最初（−45°）の番号。"""
 tracks=mws_tracks(name,yaw)
 if not tracks:return None,'no own MWS',None
 s=Vec([0.,0.,0.])
 for t in tracks:s+=t.dir()
 m=Motion((0,0,0),yaw=yaw).dirPtoH(s)
 if math.hypot(m[0],m[1])<=1e-9:return None,'degenerate MWS direction',None
 beta=math.degrees(math.atan2(m[1],m[0]))
 if abs(beta)>45.:return None,'missile not from the front',beta
 return (len(TURN_DEG)-1 if beta>0 else 0),'front missile: evade toward the nose',beta

def run(mod,own,scene,mws,t,action,yaw):
 YAWS['v']=yaw
 a,name,raw=agent(own,'none',scene);a.mws[0]=mws_tracks(mws,yaw)
 CLOCK['t']=0.;mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
 CLOCK['t']=t;result=mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
 return dict(result),copy.deepcopy(a._s1_last_decision),a

def ang(x):return math.atan2(math.sin(x),math.cos(x))

def sweep(mutate=False,yaws=YAW_VALUES,t1_values=(True,False)):
 c=dict(cases=0,mws_rows=0,applied=0,changed=0,kept_not_front=0,kept_degenerate=0,kept_no_mws=0,by_index={},s1_modes={})
 for t1_on in t1_values:
  set_flags(True,t1_on)
  for layout,own,mws,scene,yaw in itertools.product(('A','B','D'),('F1','F2','F3','F4'),MWS_SETS,(0,3,17,22),yaws):
   LAYOUT['name']=layout;ALT['v']=None;AMMO['v']=4;AMMO['zero']=None
   for turn,t in itertools.product(TURNS,(0.,630.)):
    action=dict(turn=turn,pitch=4,target=min(1,len(SCENES[scene])),shotInterval=3,shotThreshold=2)
    base_r,base_d,_=run(t1_adapter,own,scene,mws,t,action,yaw)
    idx,reason,beta=indep_ev1(mws,yaw)
    want_r=dict(base_r)
    if idx is not None:want_r['turn']=idx
    got_r,got_d,_=run(adapter,own,scene,mws,t,action,yaw)
    if mutate:
     if got_r!=want_r or bool(got_d.get('ev1',{}).get('applied'))!=(idx is not None):return 'detected'
     continue
    key=(t1_on,layout,own,mws,scene,yaw,turn,t)
    assert got_r==want_r,(key,got_r,want_r,got_d.get('ev1'))
    r=got_d['ev1']
    assert r['nn_turn']==base_r['turn'] and r['reason']==reason,(key,r,reason)
    assert {k:v for k,v in got_d.items() if k not in ('ev1','applied_turn')}=={k:v for k,v in base_d.items() if k!='applied_turn'},key
    assert got_d['applied_turn']==(idx if idx is not None else base_d['applied_turn']),(key,got_d['applied_turn'])
    if MWS_SETS[mws]:
     # 自機MWSの行ではほかの規則は turn を変えない（T1 adapterの turn＝NNの turn）
     assert base_r['turn']==turn and base_d['applied_turn']==turn,(key,base_r,base_d.get('mode'))
     c['s1_modes'][base_d['mode']]=c['s1_modes'].get(base_d['mode'],0)+1
    if idx is None:
     assert not r['applied'] and r['applied_turn']==base_r['turn'],(key,r)
     c[{'no own MWS':'kept_no_mws','missile not from the front':'kept_not_front','degenerate MWS direction':'kept_degenerate'}[reason]]+=1
     if reason=='missile not from the front':assert abs(ang(r['away']-math.radians(beta+180.)))<1e-9,(key,r,beta)
    else:
     assert r['applied'] and r['applied_turn']==idx and r['tracks']==len(MWS_SETS[mws]),(key,r)
     assert abs(ang(r['away']-math.radians(beta+180.)))<1e-9 and abs(math.degrees(abs(r['away'])))>=135.,(key,r,beta)
     c['applied']+=1;c['changed']+=idx!=base_r['turn'];c['by_index'][idx]=c['by_index'].get(idx,0)+1
    c['mws_rows']+=bool(MWS_SETS[mws]);c['cases']+=1
 c['by_index']={str(k):v for k,v in sorted(c['by_index'].items())}
 return c

def deploy_check(functions):
 set_flags(True,True);n=dict(cases=0,changed=0,changed_reaches_output=0,applied_unchanged=0)
 # 方向の和が0の組（symmetric_side）は R0 の deploy 自体が正規化で0除算になる（numpy なら NaN）。EV1は当てないので deploy の照合から外す
 for layout,own,mws,scene,yaw in itertools.product(('A','D'),('F1','F4'),[m for m in MWS_SETS if m!='symmetric_side'],(0,3,17),(.7,-2.5)):
  LAYOUT['name']=layout;ALT['v']=None;AMMO['v']=4;AMMO['zero']=None
  for turn in TURNS:
   incoming=dict(turn=turn,pitch=4,target=0,shotInterval=3,shotThreshold=2)
   base_r,base_d,_=run(t1_adapter,own,scene,mws,0.,incoming,yaw);idx,_,_=indep_ev1(mws,yaw)
   want_r=dict(base_r)
   if idx is not None:want_r['turn']=idx
   outs=[]
   for k,fn in enumerate(functions):
    YAWS['v']=yaw;a,name,raw=agent(own,'none',scene);a.mws[0]=mws_tracks(mws,yaw)
    CLOCK['t']=0.;fn(a,[dict(want_r)] if k==0 else [dict(incoming)]);outs.append(output(a,name))
   assert outs[0]==outs[1],(layout,own,mws,scene,yaw,turn)
   if want_r!=base_r:
    n['changed']+=1
    YAWS['v']=yaw;a,name,raw=agent(own,'none',scene);a.mws[0]=mws_tracks(mws,yaw);CLOCK['t']=0.;functions[0](a,[dict(base_r)])
    n['changed_reaches_output']+=output(a,name)!=outs[0]
    # deployが向けた方位：背にする方位から機首側へ45°（機首から測った大きさ＝|背にする方位|−45°）
    az=outs[1]['observables'][name]['decision']['Horizontal'];assert az[0]=='Az_NED'
    # β は独立の期待値（indep_ev1）が方向の和を機体の水平座標へ移した方位（Vec は += だけがベクトルの和）
    rel=math.degrees(ang(az[1]-yaw));beta=indep_ev1(mws,yaw)[2]
    assert abs(abs(rel)-(180.-abs(beta)-45.))<1e-6,(rel,beta)
   elif idx is not None:n['applied_unchanged']+=1
   n['cases']+=1
 assert n['changed']>0 and n['changed_reaches_output']==n['changed'],n
 return n

def reference_units():
 n=0;table=[math.radians(x) for x in TURN_DEG]
 assert (ev1.FRONT_DEG,ev1.OFFSET_DEG)==(135.,45.);n+=1
 for x,want in ((math.pi,-math.pi),(-math.pi,-math.pi),(.5,.5),(-.5,-.5),(2*math.pi+.25,.25)):
  assert abs(ev1.wrap(x)-want)<1e-12,(x,ev1.wrap(x));n+=1
 assert ev1.away_bearing([],0.) is None;n+=1   # 方向が無ければ退化
 for bad in ([[math.nan,0.,0.]],[[0.,math.inf,0.]],[[1.]],[[True,0.,0.]]):assert ev1.away_bearing(bad,0.) is None,bad;n+=1
 for bad_yaw in (math.nan,math.inf,None,True,'0'):assert ev1.away_bearing([[1.,0.,0.]],bad_yaw) is None;n+=1
 assert ev1.away_bearing([[1.,0.,0.],[-1.,0.,0.]],0.) is None;n+=1   # 水平成分0
 assert abs(ev1.away_bearing([[0.,1.,0.]],0.)-math.radians(-90.))<1e-12;n+=1   # 右から来た→背にする方位は左（−90°）
 assert abs(ev1.away_bearing([[1.,0.,0.]],.3)-ev1.wrap(math.pi-.3))<1e-12;n+=1
 assert ev1.offset_index(table,.1)==0 and ev1.offset_index(table,-.1)==10 and ev1.offset_index(table,0.)==0;n+=1
 assert ev1.offset_index(table[1:-1],.1) is None and ev1.offset_index(table+[math.radians(-45.)],.1) is None;n+=1
 keep=lambda r,reason:not r['applied'] and r['reason']==reason and r['applied_turn']==5
 r=ev1.decide([],0.,5,table);assert keep(r,'no own MWS') and r['tracks']==0 and r['away'] is None;n+=1
 r=ev1.decide([[1.,0.,0.],[-1.,0.,0.]],0.,5,table);assert keep(r,'degenerate MWS direction') and r['tracks']==2;n+=1
 r=ev1.decide([[0.,1.,0.]],0.,5,table);assert keep(r,'missile not from the front') and abs(r['away']+math.pi/2)<1e-12;n+=1
 r=ev1.decide([[1.,.01,0.]],0.,5,table[1:-1]);assert keep(r,'no unique evasion table entry');n+=1
 # 境界：|背にする方位| ちょうど135°（誘導弾が機首から45°）は当てる、135°未満は当てない
 r=ev1.decide([[math.cos(math.radians(45.)),math.sin(math.radians(45.)),0.]],0.,5,table);assert r['applied'] and r['applied_turn']==10,(r,);n+=1
 r=ev1.decide([[math.cos(math.radians(45.001)),math.sin(math.radians(45.001)),0.]],0.,5,table);assert keep(r,'missile not from the front');n+=1
 # 真正面（β＝0）：背にする方位は −180°（wrap）で、sign は負 → +45°（最後）
 r=ev1.decide([[1.,0.,0.]],0.,5,table);assert r['applied'] and r['applied_turn']==10 and r['away']==-math.pi;n+=1
 for b,want in ((10.,10),(-10.,0),(44.9,10),(-44.9,0)):
  r=ev1.decide([[math.cos(math.radians(b)),math.sin(math.radians(b)),0.]],0.,3,table);assert r['applied'] and r['applied_turn']==want and r['reason']=='front missile: evade toward the nose',(b,r);n+=1
 for bad in ((True,),(-1,),(11,),(1.5,),(None,)):
  try:ev1.decide([[1.,0.,0.]],0.,bad[0],table);raise AssertionError(bad)
  except ValueError:n+=1
 return n

def main():
 source=zipfile.ZipFile(BASE).read('R8ContestPyAgentSample01.py').decode();patched=transform(source)
 assert restore(patched)==source
 for cand in ('EVG_candidate.zip','EVT_candidate.zip','EVL_candidate.zip'):
  assert zipfile.ZipFile(HERE/cand).read('R8ContestPyAgentSample01.py').decode()==patched   # 候補のagent本体は既存（G2H・T1・L2）と同じhook
 def deploy(tree):return next(n for c in tree.body if isinstance(c,ast.ClassDef) for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='deploy')
 ns=dict(np=types.SimpleNamespace(zeros=lambda shape,**kw:Vec([0]*shape[0]),array=lambda a:Vec(a),float32=float,inf=float('inf'),linalg=types.SimpleNamespace(norm=lambda v:math.sqrt(sum(x*x for x in v)))),
  atan2=math.atan2,cos=math.cos,sin=math.sin,Track3D=lambda:Track((0.,0.,0.),(0.,0.,0.)),calcRNorm=fake_rnorm,_s1_apply_turn=adapter.apply_turn)
 functions=[]
 for tree in (ast.parse(source),ast.parse(patched)):
  local=dict(ns);exec(compile(ast.Module(body=[deploy(tree)],type_ignores=[]),'<actual-R0-EV1-deploy>','exec'),local);functions.append(local['deploy'])
 res=sweep()
 assert res['applied']>0 and res['changed']>0 and res['kept_not_front']>0 and res['kept_degenerate']>0 and res['kept_no_mws']>0 and set(res['by_index'])=={'0','10'},res
 assert set(res['s1_modes'])<={'R0_EVADE','R0_SUPPORT','R0_INVALID'} and res['s1_modes'].get('R0_EVADE',0)>0 and res['s1_modes'].get('R0_SUPPORT',0)>0,res['s1_modes']   # 自機MWSの行でS1は介入しない（突破役は R0_EVADE）
 deploy_res=deploy_check(functions)
 # 変異：実装側を変えると、独立の期待値（本来の規則）との食い違いで必ず検出される
 mutants={};orig=dict(F=ev1.FRONT_DEG,O=ev1.OFFSET_DEG);orig_away=ev1.away_bearing;orig_offset=ev1.offset_index
 for label,F,O in (('front 130 deg',130.,45.),('front 137 deg',137.,45.),('all MWS rows (front 0 deg)',0.,45.),('offset 30 deg',135.,30.),('offset 15 deg',135.,15.)):
  ev1.FRONT_DEG=F;ev1.OFFSET_DEG=O
  try:mutants[label]=sweep(mutate=True,t1_values=(True,))
  except AssertionError:mutants[label]='detected'
  ev1.FRONT_DEG=orig['F'];ev1.OFFSET_DEG=orig['O']
 def away_variant(kind):
  def f(dirs,yaw):
   if kind=='first track only':return orig_away(dirs[:1],yaw)
   if kind=='ignore the body yaw':return orig_away(dirs,0.)
   if kind=='toward the missile':
    got=orig_away(dirs,yaw);return None if got is None else ev1.wrap(got+math.pi)
  return f
 for label in ('first track only','ignore the body yaw','toward the missile'):
  ev1.away_bearing=away_variant(label)
  try:mutants[label]=sweep(mutate=True,t1_values=(True,))
  except AssertionError:mutants[label]='detected'
  ev1.away_bearing=orig_away
 ev1.offset_index=lambda table,away:orig_offset(table,-away if away!=0. else -1.)
 try:mutants['away from the nose (sign flipped)']=sweep(mutate=True,t1_values=(True,))
 except AssertionError:mutants['away from the nose (sign flipped)']='detected'
 ev1.offset_index=orig_offset
 assert all(v=='detected' for v in mutants.values()),mutants
 # 旗：EVASION_TOWARD_NOSE=False ならT1 adapter（T1の旗 on／off）と、返す行動・判断が完全一致（ev1の記録も付かない）
 equal=0
 for t1_on,layout,own,mws,scene,t in itertools.product((True,False),('A','B','D','E'),('F1','F2','F3','F4'),MWS_SETS,(0,3,17,22),(0.,630.)):
  LAYOUT['name']=layout;AMMO['v']=4;ALT['v']=(None,2000.,6000.,12800.)[equal%4];AMMO['zero']=None
  action=dict(turn=(0,3,5,10)[equal%4],pitch=4,target=min(1,len(SCENES[scene])),shotInterval=1,shotThreshold=2)
  set_flags(False,t1_on)
  a=run(adapter,own,scene,mws,t,action,YAW_VALUES[equal%3]);b=run(t1_adapter,own,scene,mws,t,action,YAW_VALUES[equal%3])
  assert a[0]==b[0] and a[1]==b[1] and 'ev1' not in a[1];equal+=1
 ALT['v']=None
 # 失敗の切り分け：判定の例外・回避の上書きoff・航跡の方向の取得の失敗で、直前の行動のまま返し reason='invalid: …' を記録。非有限の方向は退化として変えない
 set_flags(True,True);LAYOUT['name']='A';AMMO['v']=4;AMMO['zero']=None
 incoming=dict(turn=5,pitch=4,target=0,shotInterval=3,shotThreshold=2)
 normal_r,normal_d,_=run(adapter,'F4',3,'ahead_left10',0.,incoming,.7);assert normal_d['ev1']['applied'] and normal_r['turn']==0
 want=run(t1_adapter,'F4',3,'ahead_left10',0.,incoming,.7)
 orig_decide=ev1.decide
 def boom(*args):raise ValueError('ev1 failure')
 ev1.decide=boom
 r,d,_=run(adapter,'F4',3,'ahead_left10',0.,incoming,.7)
 ev1.decide=orig_decide
 assert r==want[0] and d['ev1']['reason']=='invalid: ev1 failure' and not d['ev1']['applied'] and d['applied_turn']==want[1]['applied_turn']
 YAWS['v']=.7;a,name,raw=agent('F4','none',3);a.mws[0]=mws_tracks('ahead_left10',.7);a.use_override_evasion=False
 CLOCK['t']=0.;r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(incoming))
 assert r==incoming and a._s1_last_decision['ev1']['reason']=='invalid: EV1 requires the frozen R0 evasion override'
 def broken():raise RuntimeError('native Track2D dir failed')
 a,name,raw=agent('F4','none',3);a.mws[0]=[types.SimpleNamespace(dir=broken)]
 CLOCK['t']=0.;r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(incoming))
 assert r==incoming and a._s1_last_decision['ev1']['reason']=='invalid: native Track2D dir failed'
 a,name,raw=agent('F4','none',3);a.mws[0]=[types.SimpleNamespace(dir=lambda:Vec([math.nan,0.,0.]))]
 CLOCK['t']=0.;r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(incoming))
 assert r==incoming and a._s1_last_decision['ev1']['reason']=='degenerate MWS direction' and not a._s1_last_decision['ev1']['applied']
 units=reference_units()
 helpers=sorted(p.name for p in (HERE/'helpers').glob('*.py'))
 imports=set()
 for f in helpers:
  if f in ('s1_reference.py','s1_arm.py'):continue
  tree=ast.parse((HERE/'helpers'/f).read_text())
  imports|={n.names[0].name.split('.')[0] for n in ast.walk(tree) if isinstance(n,ast.Import)}|{n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) and n.level==0}
 assert imports<={'math'},imports
 same=[f for f in helpers if f not in ('ev1_reference.py','s1_adapter.py')]
 for f in same:assert sha(HERE/'helpers'/f)==sha(T1_HELPERS/f),f
 for f in ('s1_adapter.py','ev1_reference.py'):
  text=(HERE/'helpers'/f).read_text();assert '.truth' not in text and 'isSame' not in text and 'UUID' not in text.replace('No UUID or IRST order is consulted',''),f
 old=(T1_HELPERS/'s1_adapter.py').read_text().splitlines();new=(HERE/'helpers'/'s1_adapter.py').read_text().splitlines()
 removed=[l for l in difflib.ndiff(old,new) if l.startswith('- ')]
 assert removed==['- false（またはs1_armに定数が無い）ならG2Hのadapterと同じ行動・判断を返す。"""'],removed
 checks=dict(status='passed',sweep=res,deploy=deploy_res,mutants=mutants,flag_equalities=equal,reference_unit_checks=units,failure_isolation_checked=True,stdlib_only_imports=sorted(imports),
   reference_bytes_equal_T1=same,track_truth_not_referenced_in_submission_modules=True,adapter_lines_removed_from_T1=removed,
   constants=dict(FRONT_DEG=ev1.FRONT_DEG,OFFSET_DEG=ev1.OFFSET_DEG),native_compatibility_claimed=False,performance_claimed=False,
   files_sha256={n:sha(HERE/n) for n in ('package.py','test_agent.py','EVG_candidate.zip','EVT_candidate.zip','EVL_candidate.zip',*('helpers/'+h for h in helpers))})
 save(HERE/'local_checks.json',checks);print({k:v for k,v in checks.items() if k not in ('files_sha256',)})

if __name__=='__main__':main()
