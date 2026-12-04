"""T1 adapterを、G2H adapter（G2H sourceの実bytes＝G2Hの提出ZIPと同一、G2Hの検査 local_checks.json 合格）に対して照合する。native互換性は別途Kaggle。
期待値は「G2H adapterが返す行動・判断」に、この検査内で独立に書いたT1の規則を重ねたもの：
S3(a)の高度保持が当たった行（G2Hの判断の s3 が applied）だけ、相手護衛と識別できない航跡（x 105〜155km・高度10,000±500m・水平速度180〜330m/s を満たさない）で
3次元距離80km以内・高度6,000m以上のものが1本でもあれば、pitch を高度6,000m保持の指令（e＝6,000−高度：＞1,500→+10°、＞250→+5°、|e|≤250→0°、≥−1,500→−5°、それ未満→−30°）の番号にする。
turn・target・射撃設定・ほかの記録は変えない（ただしT1の後に評価するG2Hの記録 g2 の nn_pitch/applied_pitch は、突破役の行ではT1の後の値になる）。判断には t1 の記録が足される。
実R0のdeployを通しても一致し差し替えが出力まで届くこと、変異を必ず検出すること、旗 STRIKER_THREAT_DESCENT=False でG2H adapterと完全一致すること、
失敗しても直前の行動のまま返すことも確かめる。"""
import ast,copy,difflib,itertools,math,random,sys,types,zipfile,zlib
from common import HERE,ROOT,save,sha
G2_HELPERS=ROOT/'experiments/2026-12-03_g2-source/helpers'
BASE=ROOT/'submissions/learnerr0_v120_20261112_ready.zip'
for name,path in (('t1_test',HERE/'helpers'),('g2_orig',G2_HELPERS)):
 pkg=types.ModuleType(name);pkg.__path__=[str(path)];sys.modules[name]=pkg
import t1_test.s1_adapter as adapter
import t1_test.t1_reference as t1
import t1_test.s1_reference as s1ref
import g2_orig.s1_adapter as g2_adapter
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
YAW=.7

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
 names=[own]+[n for n in order if n!=own];motions=[Motion(team.relBtoP(positions[n]),team.relBtoP((300,0,0)),yaw=YAW) for n in names]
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


PITCH_DEG=(-45,-30,-15,-10,-5,0,5,10,15)
# 自機の高度：None は配置どおり（10,000m）。T1の指令の5つ（+10°:2000・4400、+5°:5000・5750、0°:5750〜6250、−5°:6250〜7500、−30°:7600以上）と区切りの近く
ALTITUDES=(None,2000.,4400.,5000.,5750.,6000.,6250.,7500.,7600.,9999.5,12800.,14000.)
G2H_FLAGS=dict(STRIKERS=1,INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,SUPPORT_CLOSING_DISCIPLINE=True,
  GUARD_STATION=True,GUARD_AFTER_S=0.0,ESCORT_RANGE_HOLD=True,STRIKER_CLOSING_DISCIPLINE=True,ESCORT_RANGE_BY_ALTITUDE=True,STRIKER_HOLD_ALTITUDE_M=12000.0,GUARD_HOLD_ALTITUDE_M=12000.0)

def output(a,name):
 info=vars(a.actionInfos[name]).copy();info['target']=info['target'].to_json()
 return dict(info=info,last=a.last_action_obs,observables=a.observables)

def set_flags(t1_on=True):
 for m in (adapter,g2_adapter):
  for k,v in G2H_FLAGS.items():setattr(m,k,v)
 adapter.STRIKER_THREAT_DESCENT=t1_on

def mws_list(on):return [types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))] if on else []

def run(mod,own,scene,mws,t,action):
 a,name,raw=agent(own,'none',scene);a.mws[0]=mws_list(mws)
 CLOCK['t']=0.;mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
 CLOCK['t']=t;result=mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
 return dict(result),copy.deepcopy(a._s1_last_decision),a

def own_position(own):
 pos=LAYOUTS[LAYOUT['name']][own]
 return (pos[0],pos[1],-ALT['v']) if ALT['v'] is not None else pos

def indep_escort(p,v):
 return 105000.<=p[0]<=155000. and abs(-p[2]-10000.)<=500. and 180.<=math.hypot(v[0],v[1])<=330.

def indep_command(alt):
 e=6000.-alt
 return 10. if e>1500. else 5. if e>250. else 0. if e>=-250. else -5. if e>=-1500. else -30.

def indep_threats(own,scene,horizontal=False,exclude_escort=True,max_range=80000.,min_alt=6000.,nearest_only=False):
 pos=own_position(own);out=[]
 tracks=[TRACKS[k] for k in SCENES[scene]]
 if nearest_only:
  tracks=[min(((p,v) for p,v in tracks if not (exclude_escort and indep_escort(p,v))),key=lambda pv:math.dist(pv[0],pos),default=None)]
  tracks=[x for x in tracks if x is not None]
 for p,v in tracks:
  if exclude_escort and indep_escort(p,v):continue
  d=math.hypot(p[0]-pos[0],p[1]-pos[1]) if horizontal else math.dist(p,pos)
  if d<=max_range and -p[2]>=min_alt:out.append((d,p))
 return sorted(out,key=lambda x:x[0])

def indep_t1(own,scene,base_r,base_d):
 out=dict(base_r);rec=dict(applied=False,s3=bool((base_d.get('s3') or {}).get('applied')),n=None,nearest=None,command=None)
 if not rec['s3']:return out,rec
 th=indep_threats(own,scene);rec['n']=len(th)
 if not th:return out,rec
 c=indep_command(-own_position(own)[2]);out['pitch']=PITCH_DEG.index(int(c))
 rec.update(applied=True,nearest=th[0][0],nearest_alt=-th[0][1][2],command=c)
 return out,rec

def sweep(mutate=False,altitudes=ALTITUDES,layouts=None,ammos=(0,4),times=(0.,630.),zeros=(None,'F3')):
 set_flags(True)
 c=dict(cases=0,s3_rows=0,applied=0,changed=0,kept_not_s3=0,kept_no_threat=0,kept_mws_striker=0,by_command={},by_scene={},guard_rows=0)
 for layout,own,mws,scene,ammo,zero in itertools.product(layouts or LAYOUTS,('F1','F2','F3','F4'),(False,True),SCENES,ammos,zeros):
  if zero==own:continue
  alt=altitudes[zlib.crc32(repr((layout,own,mws,scene,ammo,zero)).encode())%len(altitudes)]
  LAYOUT['name']=layout;ALT['v']=alt;AMMO['v']=ammo;AMMO['zero']=zero
  for target,t in itertools.product(sorted({0,min(1,len(SCENES[scene])),len(SCENES[scene])}),times):
   action=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
   base_r,base_d,_=run(g2_adapter,own,scene,mws,t,action)
   want_r,rec=indep_t1(own,scene,base_r,base_d)
   got_r,got_d,_=run(adapter,own,scene,mws,t,action)
   if mutate:
    if got_r!=want_r or bool(got_d.get('t1',{}).get('applied'))!=rec['applied']:return 'detected'
    continue
   key=(layout,own,mws,scene,alt,ammo,zero,target,t)
   assert got_r==want_r,(key,got_r,want_r,rec,got_d.get('t1'))
   r=got_d['t1'];g=dict(got_d['g2']);bg=dict(base_d['g2'])
   if rec['applied'] and want_r['pitch']!=base_r['pitch']:
    # 突破役の行：G2Hの記録の nn_pitch/applied_pitch はT1の後の値。突破役は守り役ではない
    assert not g['applied'] and g['nn_pitch']==g['applied_pitch']==want_r['pitch'] and bg['nn_pitch']==bg['applied_pitch']==base_r['pitch'],(key,g,bg)
    for d in (g,bg):d.pop('nn_pitch');d.pop('applied_pitch')
   assert g==bg,(key,g,bg)
   assert {k:v for k,v in got_d.items() if k not in ('t1','g2')}=={k:v for k,v in base_d.items() if k!='g2'},key
   pre=base_d['s3']['applied_pitch'] if 's3' in base_d else action['pitch']   # T1に入るときの pitch（S3(a)の後、G2Hの前）
   assert r['s3_pitch']==pre and not str(r['reason']).startswith('invalid'),(key,r,pre)
   if not rec['s3']:
    assert not r['applied'] and r['reason']=='S3(a) not applied' and r['applied_pitch']==pre,(key,r);c['kept_not_s3']+=1
    c['kept_mws_striker']+=mws and own in (base_d.get('strikers') or [])
   elif not rec['applied']:
    assert not r['applied'] and r['reason']=='no high threat' and r['threats']==0 and r['altitude']==-own_position(own)[2],(key,r);c['kept_no_threat']+=1
   else:
    assert r['applied'] and r['reason']=='striker descends under a high threat' and r['threats']==rec['n'] and abs(r['nearest_range']-rec['nearest'])<=1e-6,(key,r,rec)
    assert r['nearest_altitude']==rec['nearest_alt'] and r['command_deg']==rec['command'] and r['applied_pitch']==PITCH_DEG.index(int(rec['command'])),(key,r,rec)
    c['applied']+=1;c['changed']+=r['applied_pitch']!=r['s3_pitch']
    c['by_command'][rec['command']]=c['by_command'].get(rec['command'],0)+1;c['by_scene'][scene]=c['by_scene'].get(scene,0)+1
   c['s3_rows']+=rec['s3'];c['guard_rows']+=bool(base_d['g2'].get('applied'));c['cases']+=1
 c['by_command']={str(k):v for k,v in sorted(c['by_command'].items())};c['by_scene']={str(k):v for k,v in sorted(c['by_scene'].items())}
 return c

def deploy_check(functions):
 set_flags(True);n=dict(cases=0,changed=0,changed_reaches_output=0)
 for layout,own,scene,alt in itertools.product(('A','B','D','E'),('F1','F2','F3','F4'),(0,3,17,18,19,22,23,25),(None,2000.,6000.,12800.)):
  LAYOUT['name']=layout;ALT['v']=alt;AMMO['v']=4;AMMO['zero']=None
  for target in range(0,len(SCENES[scene])+1):
   incoming=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
   base_r,base_d,_=run(g2_adapter,own,scene,False,0.,incoming);want_r,rec=indep_t1(own,scene,base_r,base_d)
   outs=[]
   for k,fn in enumerate(functions):
    a,name,raw=agent(own,'none',scene)
    CLOCK['t']=0.;actual=[dict(want_r)] if k==0 else [dict(incoming)]
    fn(a,actual);outs.append(output(a,name))
   assert outs[0]==outs[1],(layout,own,scene,target,alt)
   if want_r!=base_r:
    n['changed']+=1
    a,name,raw=agent(own,'none',scene);CLOCK['t']=0.;functions[0](a,[dict(base_r)]);n['changed_reaches_output']+=output(a,name)!=outs[0]
   n['cases']+=1
 ALT['v']=None
 assert n['changed']>0 and n['changed_reaches_output']==n['changed'],n
 return n

def reference_units():
 n=0;table=[math.radians(x) for x in PITCH_DEG];esc=s1ref.is_escort_track
 P=s1ref.PARAMS
 assert (P['escort_x_min_m'],P['escort_x_max_m'],P['escort_alt_m'],P['escort_alt_tol_m'],P['escort_speed_min_mps'],P['escort_speed_max_mps'])==(105000.,155000.,10000.,500.,180.,330.),P;n+=1
 assert (t1.THREAT_RANGE_M,t1.THREAT_ALTITUDE_M,t1.DESCENT_ALTITUDE_M,t1.BAND_SMALL_M,t1.BAND_LARGE_M,t1.PITCH_SMALL_DEG,t1.PITCH_LARGE_UP_DEG,t1.PITCH_LARGE_DOWN_DEG)==(80000.,6000.,6000.,250.,1500.,5.,10.,30.);n+=1
 # 指令：区切りの両側と乱数の高度で独立の式と一致
 rng=random.Random(5)
 alts=[6000.-d for b in (250.,1500.) for d in (b,-b,b+1e-9,b-1e-9,-b+1e-9,-b-1e-9)]+[rng.uniform(-1e3,2e4) for _ in range(3000)]+[0.,6000.,12000.,15000.]
 for a in alts:
  assert t1.pitch_command_deg(a)==indep_command(a),a
  assert t1.pitch_index(table,a)==PITCH_DEG.index(int(indep_command(a))),a
 n+=1
 for bad in (math.nan,math.inf,-math.inf,None,True,'1e4'):assert t1.pitch_command_deg(bad) is None and t1.pitch_index(table,bad) is None;n+=1
 own=(0.,0.,-12000.);v=(-400.,0.,0.)
 # 距離・高度の境界（3次元距離ちょうど80,000mは数える、高度ちょうど6,000mは数える）
 assert [x[0] for x in t1.threats(own,[((80000.,0.,-12000.),v)],esc)]==[1];n+=1
 assert t1.threats(own,[((80000.0001,0.,-12000.),v)],esc)==[];n+=1
 assert [x[0] for x in t1.threats((0.,0.,-6000.),[((10000.,0.,-6000.),v)],esc)]==[1];n+=1
 assert t1.threats((0.,0.,-6000.),[((10000.,0.,-5999.999),v)],esc)==[];n+=1
 assert t1.threats(own,[((120000.,0.,-10000.),(0.,250.,0.))],esc)==[] and esc((120000.,0.,-10000.),(0.,250.,0.));n+=1   # 相手護衛の特徴を満たす航跡は数えない
 assert t1.threats(own,[((math.nan,0.,-9000.),v),((1000.,0.,-9000.),(math.inf,0.,0.))],esc)==[];n+=1   # 非有限の航跡は数えない
 got=t1.threats(own,[((50000.,0.,-9000.),v),((20000.,0.,-7000.),v),((20000.,0.,-17000.),v)],esc)
 assert [x[0] for x in got]==[2,3,1] and abs(got[0][1]-math.dist(own,(20000.,0.,-7000.)))<1e-9;n+=1   # 距離の昇順（同距離は番号順）
 for bad_own in ((math.nan,0.,0.),(0.,0.),(0.,math.inf,-1.)):
  try:t1.threats(bad_own,[],esc);raise AssertionError(bad_own)
  except ValueError:n+=1
 keep=lambda r,reason:not r['applied'] and r['reason']==reason and r['applied_pitch']==4
 assert keep(t1.decide(False,4,own,[((10000.,0.,-9000.),v)],esc,table),'S3(a) not applied');n+=1
 assert keep(t1.decide(None,4,own,[((10000.,0.,-9000.),v)],esc,table),'S3(a) not applied');n+=1
 r=t1.decide(True,4,own,[((10000.,0.,-5000.),v)],esc,table);assert keep(r,'no high threat') and r['threats']==0 and r['altitude']==12000.;n+=1
 r=t1.decide(True,1,own,[((10000.,0.,-9000.),v)],esc,[0.,0.1]);assert not r['applied'] and r['applied_pitch']==1 and r['reason']=='no unique pitch table entry' and r['command_deg']==-30.;n+=1
 r=t1.decide(True,4,own,[((10000.,0.,-9000.),v)],esc,table+[math.radians(-30.)]);assert not r['applied'] and r['reason']=='no unique pitch table entry';n+=1
 for alt,idx,deg in ((2000.,7,10.),(4499.,7,10.),(4500.,6,5.),(5750.,5,0.),(6000.,5,0.),(6250.,5,0.),(6251.,4,-5.),(7500.,4,-5.),(7501.,1,-30.),(12000.,1,-30.)):
  r=t1.decide(True,5,(0.,0.,-alt),[((10000.,0.,-9000.),v)],esc,table)
  assert r['applied'] and r['applied_pitch']==idx and r['command_deg']==deg and r['reason']=='striker descends under a high threat' and r['threats']==1,(alt,r);n+=1
 for bad in ((True,9,own,[],esc,table),(True,-1,own,[],esc,table),(True,True,own,[],esc,table),(True,1.5,own,[],esc,table)):
  try:t1.decide(*bad);raise AssertionError(bad)
  except ValueError:n+=1
 return n

def main():
 source=zipfile.ZipFile(BASE).read('R8ContestPyAgentSample01.py').decode();patched=transform(source)
 assert restore(patched)==source
 g2h_zip=ROOT/'submissions/learnerr0_g2h_v120_20261204_experimental.zip'
 assert zipfile.ZipFile(g2h_zip).read('R8ContestPyAgentSample01.py').decode()==patched   # G2Hの提出ZIPのagent本体と同じhook
 def deploy(tree):return next(n for c in tree.body if isinstance(c,ast.ClassDef) for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='deploy')
 ns=dict(np=types.SimpleNamespace(zeros=lambda shape,**kw:Vec([0]*shape[0]),array=lambda a:Vec(a),float32=float,inf=float('inf'),linalg=types.SimpleNamespace(norm=lambda v:math.sqrt(sum(x*x for x in v)))),
  atan2=math.atan2,cos=math.cos,sin=math.sin,Track3D=lambda:Track((0.,0.,0.),(0.,0.,0.)),calcRNorm=fake_rnorm,_s1_apply_turn=adapter.apply_turn)
 functions=[]
 for tree in (ast.parse(source),ast.parse(patched)):
  local=dict(ns);exec(compile(ast.Module(body=[deploy(tree)],type_ignores=[]),'<actual-R0-T1-deploy>','exec'),local);functions.append(local['deploy'])
 res=sweep()
 assert res['applied']>0 and res['changed']>0 and res['kept_not_s3']>0 and res['kept_no_threat']>0 and res['kept_mws_striker']>0 and len(res['by_command'])==5,res
 for s in ('17','18','19','22','23','25'):assert res['by_scene'].get(s,0)>0,(s,res['by_scene'])
 assert res['by_scene'].get('20',0)==0,res['by_scene']   # 20：低い航跡（5,999m）と護衛の特徴の航跡だけなので当たらない。24（80.5km）は配置Aの突破役では当たらないことを下で別に確かめる
 deploy_res=deploy_check(functions)
 # 変異：実装側を変えると、独立の期待値（本来の規則）との食い違いで必ず検出される
 mutants={};orig=dict(R=t1.THREAT_RANGE_M,A=t1.THREAT_ALTITUDE_M,D=t1.DESCENT_ALTITUDE_M,L=t1.PITCH_LARGE_DOWN_DEG);orig_threats=t1.threats;orig_decide=t1.decide
 def setc(R=orig['R'],A=orig['A'],D=orig['D'],L=orig['L']):t1.THREAT_RANGE_M=R;t1.THREAT_ALTITUDE_M=A;t1.DESCENT_ALTITUDE_M=D;t1.PITCH_LARGE_DOWN_DEG=L
 for label,kw,alts in (('range 79 km',dict(R=79000.),ALTITUDES),('range 81 km',dict(R=81000.),ALTITUDES),('threat altitude 5,900 m',dict(A=5900.),ALTITUDES),
                       ('threat altitude 6,100 m',dict(A=6100.),ALTITUDES),('descend to 7,000 m',dict(D=7000.),ALTITUDES),('descend to 5,000 m',dict(D=5000.),ALTITUDES),
                       ('large descent -10 deg',dict(L=10.),ALTITUDES)):
  setc(**kw)
  try:mutants[label]=sweep(mutate=True,altitudes=alts)
  except AssertionError:mutants[label]='detected'
  setc()
 def threats_variant(kind):
  def f(own_p,enemies,is_escort_track):
   if kind=='count escort-like tracks':return orig_threats(own_p,enemies,lambda p,v:False)
   if kind=='horizontal range':
    own=tuple(float(x) for x in own_p)
    return sorted([(i,math.hypot(p[0]-own[0],p[1]-own[1]),-p[2]) for i,(p,v) in enumerate(enemies,start=1) if not is_escort_track(p,v)
                   and math.hypot(p[0]-own[0],p[1]-own[1])<=t1.THREAT_RANGE_M and -p[2]>=t1.THREAT_ALTITUDE_M],key=lambda x:(x[1],x[0]))
   if kind=='nearest track only':
    own=tuple(float(x) for x in own_p)
    cand=sorted((math.dist(p,own),i,p,v) for i,(p,v) in enumerate(enemies,start=1) if not is_escort_track(p,v))
    return [(i,d,-p[2]) for d,i,p,v in cand[:1] if d<=t1.THREAT_RANGE_M and -p[2]>=t1.THREAT_ALTITUDE_M]
  return f
 for label,alts in (('count escort-like tracks',ALTITUDES),('horizontal range',(2000.,)),('nearest track only',ALTITUDES)):
  t1.threats=threats_variant(label)
  try:mutants[label]=sweep(mutate=True,altitudes=alts)
  except AssertionError:mutants[label]='detected'
  t1.threats=orig_threats
 def decide_variant(always):
  def f(s3_applied,*args):return orig_decide(True if always else s3_applied,*args)
  return f
 t1.decide=decide_variant(True)
 try:mutants['also where S3(a) did not apply']=sweep(mutate=True)
 except AssertionError:mutants['also where S3(a) did not apply']='detected'
 t1.decide=orig_decide
 assert all(v=='detected' for v in mutants.values()),mutants
 # TH_EDGE_OUT（80.5km）は配置A・自機10,000mの突破役では数えない（上の「range 81 km」で検出されることの裏づけ）
 LAYOUT['name']='A';ALT['v']=None;AMMO['v']=4;AMMO['zero']=None
 assert indep_threats('F4',24)==[] and len(indep_threats('F4',24,max_range=81000.))==1 and len(indep_threats('F4',23))==1 and indep_threats('F4',23,max_range=79000.)==[]
 # 旗：STRIKER_THREAT_DESCENT=False ならG2H adapterと、返す行動・判断が完全一致（t1の記録も付かない）
 equal=0
 for layout,own,mws,scene,t,ammo in itertools.product(('A','B','D','E'),('F1','F2','F3','F4'),(False,True),SCENES,(0.,630.),(0,4)):
  LAYOUT['name']=layout;AMMO['v']=ammo;ALT['v']=(None,2000.,6000.,12800.)[equal%4];AMMO['zero']=None
  for target in sorted({0,len(SCENES[scene])}):
   action=dict(turn=5,pitch=4,target=target,shotInterval=1,shotThreshold=2)
   set_flags(False)
   a=run(adapter,own,scene,mws,t,action);b=run(g2_adapter,own,scene,mws,t,action)
   assert a[0]==b[0] and a[1]==b[1] and 't1' not in a[1];equal+=1
 AMMO['v']=4;ALT['v']=None;AMMO['zero']=None
 # 失敗の切り分け：判定の例外・S3(a)の旗off・合法snapshotなしで、直前の行動のまま返し、reason='invalid: …'／'no legal snapshot' を記録
 set_flags(True);case=None
 for layout,own,scene in itertools.product(LAYOUTS,('F1','F2','F3','F4'),(17,18,22,23)):
  LAYOUT['name']=layout
  incoming=dict(turn=5,pitch=4,target=0,shotInterval=3,shotThreshold=2)
  normal_r,normal_d,_=run(adapter,own,scene,False,0.,incoming)
  if normal_d['t1']['applied'] and normal_r['pitch']!=normal_d['t1']['s3_pitch']:case=(layout,own,scene,incoming);break
 assert case is not None
 layout,own,scene,incoming=case;LAYOUT['name']=layout
 want=run(g2_adapter,own,scene,False,0.,incoming)[0]
 def boom(*args):raise ValueError('t1 failure')
 t1.decide=boom
 r,d,_=run(adapter,own,scene,False,0.,incoming)
 t1.decide=orig_decide
 assert r==want and d['t1']['reason']=='invalid: t1 failure' and not d['t1']['applied']
 adapter.STRIKER_HOLD_ALTITUDE_M=None;g2_adapter.STRIKER_HOLD_ALTITUDE_M=None
 r,d,_=run(adapter,own,scene,False,0.,incoming);b=run(g2_adapter,own,scene,False,0.,incoming)
 assert r==b[0] and d['t1']['reason']=='invalid: T1 requires the S3(a) striker altitude hold' and 's3' not in d
 set_flags(True)
 a,name,raw=agent(own,'none',scene);del raw[own]['spec']['weapon']['numMsls']
 CLOCK['t']=0.;r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(incoming))
 assert r==incoming and a._s1_last_decision['mode']=='R0_INVALID' and a._s1_last_decision['t1']['reason']=='no legal snapshot'
 LAYOUT['name']='A'
 units=reference_units()
 helpers=sorted(p.name for p in (HERE/'helpers').glob('*.py'))
 imports=set()
 for f in helpers:
  if f in ('s1_reference.py','s1_arm.py'):continue
  tree=ast.parse((HERE/'helpers'/f).read_text())
  imports|={n.names[0].name.split('.')[0] for n in ast.walk(tree) if isinstance(n,ast.Import)}|{n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) and n.level==0}
 assert imports<={'math'},imports
 same=[f for f in helpers if f not in ('t1_reference.py','s1_adapter.py')]
 for f in same:assert sha(HERE/'helpers'/f)==sha(G2_HELPERS/f),f
 for f in ('s1_adapter.py','t1_reference.py'):
  text=(HERE/'helpers'/f).read_text();assert '.truth' not in text and 'isSame' not in text and 'UUID' not in text.replace('No UUID or IRST order is consulted',''),f
 old=(G2_HELPERS/'s1_adapter.py').read_text().splitlines();new=(HERE/'helpers'/'s1_adapter.py').read_text().splitlines()
 removed=[l for l in difflib.ndiff(old,new) if l.startswith('- ')]
 assert removed==['- None（またはs1_armに定数が無い）ならS3のadapterと同じ行動・判断を返す。"""'],removed
 checks=dict(status='passed',sweep=res,deploy=deploy_res,mutants=mutants,flag_equalities=equal,reference_unit_checks=units,failure_isolation_checked=True,stdlib_only_imports=sorted(imports),
   reference_bytes_equal_G2H=same,track_truth_not_referenced_in_submission_modules=True,adapter_lines_removed_from_G2H=removed,
   constants=dict(THREAT_RANGE_M=t1.THREAT_RANGE_M,THREAT_ALTITUDE_M=t1.THREAT_ALTITUDE_M,DESCENT_ALTITUDE_M=t1.DESCENT_ALTITUDE_M,PITCH_LARGE_DOWN_DEG=t1.PITCH_LARGE_DOWN_DEG),
   native_compatibility_claimed=False,performance_claimed=False,
   files_sha256={n:sha(HERE/n) for n in ('package.py','test_agent.py','T1_candidate.zip',*('helpers/'+h for h in helpers))})
 save(HERE/'local_checks.json',checks);print({k:v for k,v in checks.items() if k not in ('files_sha256',)})

if __name__=='__main__':main()
