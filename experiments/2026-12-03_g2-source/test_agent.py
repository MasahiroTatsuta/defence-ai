"""G2H adapterを、S3 adapter（S3 sourceの実bytes＝S3の提出ZIPと同一、S3の検査 local_checks.json 合格）に対して照合する。native互換性は別途Kaggle。
期待値は「S3 adapterが返す行動・判断」に、この検査内で独立に書いたG2Hの規則を重ねたもの：
L1の守り役（S1の突破役でなく残弾1以上の支援機のうち、自軍護衛＋(40km,0)に水平距離で最も近い1機、同じ距離なら名前の順）で、
L2の切り替え時刻（GUARD_AFTER_S、Noneなら常に）以降、自機MWSが無い行だけ、pitch を高度12,000m保持の指令（S3(a)と同じ区切り・角度）の pitchTable の番号にする。
D2の担当中・ひもの内側でも保つ。turn・target・射撃設定・ほかの記録は変えない。判断には g2 の記録が足される。
旗の組は3つ（G2H＝S3の旗で GUARD_AFTER_S 0.0、S3＋保持＝S3の旗のまま 630.0、L1H＝Q1＋L1の旗でE1/Q2/S3はoff）。
実R0のdeployを通しても一致し差し替えが出力まで届くこと、変異を必ず検出すること、旗 GUARD_HOLD_ALTITUDE_M=None でS3 adapterと完全一致すること、
N1の旗をonにしたときはN1が守り役のpitchも上書きすること（G2HはN1の前）、失敗しても直前の行動のまま返すことも確かめる。"""
import ast,copy,itertools,math,random,sys,types,zipfile,zlib
from common import HERE,ROOT,save,sha
from package import BASE,transform,restore,ARMS,arm_source,HELPERS,HOLD_ALTITUDE_M,S3_FLAGS,L1_FLAGS
S3_HELPERS=ROOT/'experiments/2026-12-01_s3-source/helpers'
for name,path in (('g2_test',HERE/'helpers'),('s3_orig',S3_HELPERS)):
 pkg=types.ModuleType(name);pkg.__path__=[str(path)];sys.modules[name]=pkg
import g2_test.s1_adapter as adapter
import g2_test.g2_reference as g2
import s3_orig.s1_adapter as s3_adapter
import s3_orig.s3_reference as s3ref

RANGE=dict(value=.1);CLOCK=dict(t=0.);BREAK=dict(ident=None)
def fake_rnorm(*args):return RANGE['value']
fake=types.ModuleType('g2_fake_agent_module');fake.calcRNorm=fake_rnorm;sys.modules['g2_fake_agent_module']=fake
class AgentStub(types.SimpleNamespace):pass
AgentStub.__module__='g2_fake_agent_module'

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






# 自機の高度：None は配置どおり（10,000m）。指令の5つ（+10°:2000・9999.5・10000、+5°:10500＝差1500ちょうど、0°:11750＝差250ちょうど、−5°:12800、−10°:14000）
ALTITUDES=(None,2000.,9999.5,10500.,11750.,12800.,14000.)
PITCH_DEG=(-45,-30,-15,-10,-5,0,5,10,15)
CONFIGS={'G2H':dict(S3_FLAGS,GUARD_AFTER_S=0.0),'S3_plus_hold':dict(S3_FLAGS),'L1H':dict(L1_FLAGS)}
CUR=dict(config='G2H',own=None)

def output(a,name):
 info=vars(a.actionInfos[name]).copy();info['target']=info['target'].to_json()
 return dict(info=info,last=a.last_action_obs,observables=a.observables)

def set_flags(config,hold=True,n1=False,station=True):
 for m in (adapter,s3_adapter):
  m.STRIKERS=1
  for k,v in CONFIGS[config].items():setattr(m,k,v)
  m.SUPPORT_ALTITUDE_HOLD=n1;m.GUARD_STATION=station
 adapter.GUARD_HOLD_ALTITUDE_M=12000.0 if hold else None
 CUR['config']=config

def mws_list(on):return [types.SimpleNamespace(dir=lambda:Vec([1.,0.,0.]))] if on else []

def run(mod,own,scene,mws,t,action):
 a,name,raw=agent(own,'none',scene);a.mws[0]=mws_list(mws)
 CLOCK['t']=0.;mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
 CLOCK['t']=t;result=mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
 return dict(result),copy.deepcopy(a._s1_last_decision),a

def own_position(own):
 pos=LAYOUTS[LAYOUT['name']][own]
 return (pos[0],pos[1],-ALT['v']) if ALT['v'] is not None else pos

def independent_command(alt):
 e=12000.-alt
 return 10. if e>1500. else 5. if e>250. else 0. if e>=-250. else -5. if e>=-1500. else -10.

def ammo_of(n,own):
 return AMMO['v'] if n==own else (0 if n==AMMO['zero'] else 4)

def independent_guard(strikers,own,t):
 """独立の守り役：S1の突破役でなく残弾1以上の支援機のうち、自軍護衛＋(40km,0)に水平距離で最も近い1機（同じ距離なら名前の順）。切り替え前は無し。"""
 if strikers is None:return None
 switch=CONFIGS[CUR['config']]['GUARD_AFTER_S']
 if switch is not None and t<switch:return None
 L=LAYOUTS[LAYOUT['name']];esc=L['Escort'];s=(esc[0]+40000.,esc[1])
 armed=sorted((math.hypot(L[n][0]-s[0],L[n][1]-s[1]),n) for n in ('F1','F2','F3','F4') if n not in strikers and ammo_of(n,own)>=1)
 return armed[0][1] if armed else None

def independent(own,mws,t,result,decision):
 out=dict(result);strikers=decision.get('strikers')
 g=independent_guard(strikers,own,t);rec=dict(guard=g,applied=False,command=None)
 if g is not None and g==own and not mws:
  c=independent_command(-own_position(own)[2]);out['pitch']=PITCH_DEG.index(int(c));rec.update(applied=True,command=c)
 return out,rec

def sweep(config,n1=False,mutate=False,altitudes=ALTITUDES,layouts=None,ammos=(0,4),times=(0.,630.),zeros=(None,'F3')):
 """高度は組ごとの固定ハッシュ（crc32）で選ぶ（守り役の選び方は高度によらない。指令の5つが出ることを下で確かめる）。target は 0・1・最後。"""
 set_flags(config,True,n1)
 c=dict(cases=0,applied=0,changed=0,kept_not_guard=0,kept_no_guard=0,kept_mws=0,kept_striker_rows=0,applied_D2_assigned=0,applied_within_leash=0,applied_returning=0,
        applied_before_switch=0,guard_rows_before_switch=0,by_command={},guards=set())
 k=0
 for layout,own,mws,scene,ammo,zero in itertools.product(layouts or LAYOUTS,('F1','F2','F3','F4'),(False,True),SCENES,ammos,zeros):
  if zero==own:continue
  alt=altitudes[zlib.crc32(repr((layout,own,mws,scene,ammo,zero)).encode())%len(altitudes)];k+=1   # 組の並びと周期がそろわないよう、組ごとの固定ハッシュで選ぶ
  LAYOUT['name']=layout;ALT['v']=alt;AMMO['v']=ammo;AMMO['zero']=zero;CUR['own']=own
  for target,t in itertools.product(sorted({0,min(1,len(SCENES[scene])),len(SCENES[scene])}),times):
   action=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
   base_r,base_d,_=run(s3_adapter,own,scene,mws,t,action)
   want_r,rec=independent(own,mws,t,base_r,base_d)
   if n1:want_r=dict(base_r)   # N1はG2Hの後に支援機のpitchを上書きする（守り役は支援機）。出力はS3 adapter（N1あり）と同じ
   got_r,got_d,_=run(adapter,own,scene,mws,t,action)
   if mutate:
    if got_r!=want_r or bool(got_d.get('g2',{}).get('applied'))!=rec['applied']:return 'detected'
    continue
   g=got_d['g2'];strikers=base_d.get('strikers')
   assert got_r==want_r,(config,layout,own,mws,scene,alt,ammo,zero,target,t,got_r,want_r,rec,g,got_d.get('l1'))
   if n1 and rec['applied']:
    assert got_d['n1']['nn_pitch']==PITCH_DEG.index(int(rec['command'])) and {k:v for k,v in got_d['n1'].items() if k!='nn_pitch'}=={k:v for k,v in base_d['n1'].items() if k!='nn_pitch'},(got_d['n1'],base_d['n1'])
    assert {k:v for k,v in got_d.items() if k not in ('g2','n1')}=={k:v for k,v in base_d.items() if k!='n1'}
   else:
    assert {k:v for k,v in got_d.items() if k!='g2'}==base_d,(config,layout,own,scene,target,t)
   # g2の記録：守り役は L1 の判定の記録から（突破役の行・役割なし・切り替え前・弾のある支援機なしは None）
   l1rec=base_d.get('l1') or {}
   if strikers is None or own in strikers or rec['guard'] is None:
    assert g['guard'] is None and g['reason']=='no guard' and not g['applied'],(g,rec,l1rec)
    c['kept_no_guard']+=1;c['kept_striker_rows']+=strikers is not None and own in strikers
    if strikers is not None and own not in strikers and CONFIGS[config]['GUARD_AFTER_S'] is not None and t<CONFIGS[config]['GUARD_AFTER_S']:
     c['guard_rows_before_switch']+=independent_guard(strikers,own,1e9)==own
   else:
    assert g['guard']==rec['guard']==l1rec.get('guard'),(g,rec,l1rec)
    if rec['guard']!=own:assert g['reason']=='not the guard' and not g['applied'];c['kept_not_guard']+=1
    elif mws:assert g['reason']=='own MWS' and not g['applied'];c['kept_mws']+=1
   pre=base_d['s3']['applied_pitch'] if 's3' in base_d else action['pitch']
   assert g['nn_pitch']==pre,(g,pre)
   assert g['altitude']==-own_position(own)[2] and not str(g['reason']).startswith('invalid'),g
   assert g['applied']==rec['applied'],(g,rec)
   if rec['applied']:
    assert g['command_deg']==rec['command'] and g['applied_pitch']==PITCH_DEG.index(int(rec['command'])) and g['reason']=='guard altitude hold',g
    c['by_command'][rec['command']]=c['by_command'].get(rec['command'],0)+1;c['guards'].add(own)
    r=l1rec.get('reason');c['applied_D2_assigned']+=r=='D2 assigned';c['applied_within_leash']+=r=='within the leash';c['applied_returning']+=r=='return to the station'
    sw=CONFIGS[config]['GUARD_AFTER_S'];c['applied_before_switch']+=sw is not None and t<sw
   c['cases']+=1;c['applied']+=g['applied'];c['changed']+=g['applied'] and g['applied_pitch']!=action['pitch']
 c['by_command']={str(k):v for k,v in sorted(c['by_command'].items())};c['guards']=sorted(c['guards'])
 return c

def deploy_check(functions):
 set_flags('G2H');n=dict(cases=0,changed=0,changed_reaches_output=0,pitch_changed=0)
 for layout,own,scene,alt in itertools.product(('A','B','C','E'),('F1','F2','F3','F4'),(0,2,4,6,9,12,14,16),(None,2000.,12800.)):
  LAYOUT['name']=layout;ALT['v']=alt;AMMO['v']=4;AMMO['zero']=None;CUR['own']=own
  for target in range(0,len(SCENES[scene])+1):
   incoming=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
   base_r,base_d,_=run(s3_adapter,own,scene,False,0.,incoming);want_r,rec=independent(own,False,0.,base_r,base_d)
   outs=[]
   for k,fn in enumerate(functions):
    a,name,raw=agent(own,'none',scene)
    CLOCK['t']=0.;actual=[dict(want_r)] if k==0 else [dict(incoming)]
    fn(a,actual);outs.append(output(a,name))
   assert outs[0]==outs[1],(layout,own,scene,target,alt)
   if want_r!=base_r:
    n['changed']+=1;n['pitch_changed']+=want_r['pitch']!=base_r['pitch']
    a,name,raw=agent(own,'none',scene);CLOCK['t']=0.;functions[0](a,[dict(base_r)]);n['changed_reaches_output']+=output(a,name)!=outs[0]
   n['cases']+=1
 ALT['v']=None
 assert n['pitch_changed']>0 and n['changed_reaches_output']==n['changed'],n
 return n

def reference_units():
 n=0;table=[math.radians(x) for x in PITCH_DEG];rng=random.Random(23)
 # 指令と番号：S3(a)（s3_reference）と同じ（区切りの両側と乱数の高度）
 alts=[12000.-d for b in (250.,1500.) for d in (b,-b,b+1e-9,b-1e-9,-b+1e-9,-b-1e-9)]+[rng.uniform(-1e3,2e4) for _ in range(3000)]+[0.,12000.,2000.,15000.,-5.]
 for a in alts:assert g2.pitch_command_deg(a)==s3ref.pitch_command_deg(a) and g2.pitch_index(table,a)==s3ref.pitch_index(table,a),a
 n+=1
 for k in ('HOLD_ALTITUDE_M','BAND_SMALL_M','BAND_LARGE_M','PITCH_SMALL_DEG','PITCH_LARGE_DEG','TABLE_TOLERANCE'):assert getattr(g2,k)==getattr(s3ref,k),k;n+=1
 for bad in (math.nan,math.inf,-math.inf,None,True,'1e4'):assert g2.pitch_command_deg(bad) is None and g2.pitch_index(table,bad) is None;n+=1
 keep=lambda r,reason:not r['applied'] and r['reason']==reason and r['applied_pitch']==4
 assert keep(g2.decide_hold('G',4,None,False,2000.,table),'no guard');n+=1
 assert keep(g2.decide_hold('G',4,'H',False,2000.,table),'not the guard');n+=1
 assert keep(g2.decide_hold('G',4,'G',None,2000.,table),'unknown own MWS');n+=1
 assert keep(g2.decide_hold('G',4,'G',True,2000.,table),'own MWS');n+=1
 assert keep(g2.decide_hold('G',4,'G',False,math.nan,table),'non-finite altitude');n+=1
 r=g2.decide_hold('G',1,'G',False,2000.,[0.,0.1]);assert not r['applied'] and r['applied_pitch']==1 and r['reason']=='no unique pitch table entry' and r['command_deg']==10.;n+=1
 r=g2.decide_hold('G',4,'G',False,2000.,table+[math.radians(10.)]);assert not r['applied'] and r['reason']=='no unique pitch table entry';n+=1
 for alt,idx,deg in ((2000.,7,10.),(10500.,6,5.),(11750.,5,0.),(12000.,5,0.),(12250.,5,0.),(12251.,4,-5.),(13500.,4,-5.),(13501.,3,-10.),(14000.,3,-10.)):
  r=g2.decide_hold('G',4,'G',False,alt,table);assert r['applied'] and r['applied_pitch']==idx and r['command_deg']==deg and r['reason']=='guard altitude hold',(alt,r);n+=1
 for bad in (('G',9,'G',False,2000.,table),('G',-1,'G',False,2000.,table),('G',True,'G',False,2000.,table),('G',1.5,'G',False,2000.,table)):
  try:g2.decide_hold(*bad);raise AssertionError(bad)
  except ValueError:n+=1
 return n

def main():
 source=zipfile.ZipFile(BASE).read('R8ContestPyAgentSample01.py').decode();patched=transform(source)
 assert restore(patched)==source
 def deploy(tree):return next(n for c in tree.body if isinstance(c,ast.ClassDef) for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='deploy')
 ns=dict(np=types.SimpleNamespace(zeros=lambda shape,**kw:Vec([0]*shape[0]),array=lambda a:Vec(a),float32=float,inf=float('inf'),linalg=types.SimpleNamespace(norm=lambda v:math.sqrt(sum(x*x for x in v)))),
  atan2=math.atan2,cos=math.cos,sin=math.sin,Track3D=lambda:Track((0.,0.,0.),(0.,0.,0.)),calcRNorm=fake_rnorm,_s1_apply_turn=adapter.apply_turn)
 functions=[]
 for tree in (ast.parse(source),ast.parse(patched)):
  local=dict(ns);exec(compile(ast.Module(body=[deploy(tree)],type_ignores=[]),'<actual-R0-G2H-deploy>','exec'),local);functions.append(local['deploy'])
 results={}
 for config in CONFIGS:
  c=sweep(config);results[config]=c
  assert c['applied']>0 and c['changed']>0 and c['kept_not_guard']>0 and c['kept_mws']>0 and c['kept_striker_rows']>0 and c['applied_D2_assigned']>0 and c['applied_within_leash']>0 and c['applied_returning']>0,(config,c)
  assert c['applied_before_switch']==0 and len(c['by_command'])==5 and len(c['guards'])>=3,(config,c)
  if config=='S3_plus_hold':assert c['guard_rows_before_switch']>0,c
 results['G2H_with_N1_flag']=sweep('G2H',n1=True,altitudes=(None,2000.,12800.),ammos=(4,))
 deploy_res=deploy_check(functions)
 # 変異：保持高度・区切り・角度・対象・時刻・MWSの扱いを変えると、独立の期待値との食い違いで必ず検出される（期待値は本来の規則のまま、実装側を変える）
 MUTANT=dict(altitudes=ALTITUDES+(11600.,),layouts=('A','E','B','C','D','F'),ammos=(4,0),times=(0.,630.),zeros=(None,'F3'))
 mutants={};import g2_test.s1_adapter as ad
 orig_decide=ad.g2.decide_hold;orig_hold=ad._guard_hold
 def decide_variant(target=12000.,small=250.,large=1500.,sdeg=5.,ldeg=10.,mws_too=False):
  def decide(own_name,nn_pitch,guard,own_mws,altitude_m,table):
   r=orig_decide(own_name,nn_pitch,guard,False if mws_too else own_mws,altitude_m,table)
   if not r['applied']:return r
   e=target-altitude_m;c=ldeg if e>large else sdeg if e>small else 0. if e>=-small else -sdeg if e>=-large else -ldeg
   hits=[i for i,v in enumerate(table) if abs(v-math.radians(c))<=1e-9]
   if len(hits)!=1:return dict(r,applied=False,applied_pitch=int(nn_pitch))
   return dict(r,applied_pitch=hits[0],command_deg=c)
  return decide
 for label,kw in (('hold 11,000 m',dict(target=11000.)),('hold 13,000 m',dict(target=13000.)),('small band 500 m',dict(small=500.)),('large band 1,000 m',dict(large=1000.)),
                  ('angles 10/15',dict(sdeg=10.,ldeg=15.)),('also under own MWS',dict(mws_too=True))):
  ad.g2.decide_hold=decide_variant(**kw)
  try:mutants[label]=sweep('G2H',mutate=True,**MUTANT)
  except AssertionError:mutants[label]='detected'
  ad.g2.decide_hold=orig_decide
 def hold_variant(select):
  def f(agent,snapshot,decision,action):
   r,rec=orig_hold(agent,snapshot,decision,action)
   if snapshot is None:return r,rec
   t,own_name,friends,escort,enemies,own_mws=snapshot
   if not select(t,own_name,friends,escort,decision,own_mws,rec):return action,dict(rec,applied=False,applied_pitch=int(action['pitch']))
   alt=-float(next(x.p for x in friends if x.name==own_name)[2]);idx=g2.pitch_index([float(x) for x in agent.pitchTable],alt)
   if idx is None:return action,dict(rec,applied=False,applied_pitch=int(action['pitch']))
   copied=dict(action);copied['pitch']=idx
   return copied,dict(rec,applied=True,applied_pitch=idx)
  return f
 def strikers_of(decision):return decision.get('strikers') or []
 def nearest_to_escort(friends,escort,decision):
  armed=sorted((math.hypot(x.p[0]-escort.p[0],x.p[1]-escort.p[1]),x.name) for x in friends if x.name not in strikers_of(decision) and x.ammo>=1)
  return armed[0][1] if armed else None
 def after_switch(t):
  sw=ad.GUARD_AFTER_S;return sw is None or t>=sw
 variants=(('every armed support',lambda t,o,fr,es,d,m,rec:d.get('strikers') is not None and o not in strikers_of(d) and m is False and after_switch(t) and next(x.ammo for x in fr if x.name==o)>=1,'G2H'),
           ('the guard and the striker',lambda t,o,fr,es,d,m,rec:rec['applied'] or (o in strikers_of(d) and m is False),'G2H'),
           ('guard = support nearest to the escort',lambda t,o,fr,es,d,m,rec:d.get('strikers') is not None and m is False and after_switch(t) and nearest_to_escort(fr,es,d)==o,'G2H'),
           ('ignoring the L2 switch time',lambda t,o,fr,es,d,m,rec:d.get('strikers') is not None and m is False and ad.l1.guard_of([(x.name,x.p,x.ammo) for x in fr],strikers_of(d),es.p)[0]==o,'S3_plus_hold'),
           ('not while D2-assigned',lambda t,o,fr,es,d,m,rec:rec['applied'] and (d.get('l1') or {}).get('reason')!='D2 assigned','G2H'),
           ('only outside the leash',lambda t,o,fr,es,d,m,rec:rec['applied'] and (d.get('l1') or {}).get('reason')=='return to the station','G2H'))
 for label,select,config in variants:
  ad._guard_hold=hold_variant(select)
  try:mutants[label]=sweep(config,mutate=True,**MUTANT)
  except AssertionError:mutants[label]='detected'
  ad._guard_hold=orig_hold
 assert all(v=='detected' for v in mutants.values()),mutants
 # 旗：GUARD_HOLD_ALTITUDE_M=None ならS3 adapterと、返す行動・判断が完全一致（g2の記録も付かない）。3つの旗の組すべて
 equal={}
 for config in CONFIGS:
  equal[config]=0
  for layout,own,mws,scene,t,ammo in itertools.product(('A','B','E'),('F1','F2','F3','F4'),(False,True),SCENES,(0.,630.),(0,4)):
   LAYOUT['name']=layout;AMMO['v']=ammo;ALT['v']=(None,2000.,12800.)[equal[config]%3];AMMO['zero']=None;CUR['own']=own
   for target in sorted({0,len(SCENES[scene])}):
    action=dict(turn=5,pitch=4,target=target,shotInterval=1,shotThreshold=2)
    set_flags(config,hold=False)
    a=run(adapter,own,scene,mws,t,action);b=run(s3_adapter,own,scene,mws,t,action)
    assert a[0]==b[0] and a[1]==b[1] and 'g2' not in a[1];equal[config]+=1
 AMMO['v']=4;ALT['v']=None;AMMO['zero']=None
 # 失敗の切り分け：判定の例外・arm の保持高度の不一致・守りの位置の旗off・合法snapshotなしで、直前の行動のまま返し、reason='invalid: …'／'no legal snapshot' を記録
 set_flags('G2H');case=None
 for layout,own,scene in itertools.product(LAYOUTS,('F1','F2','F3','F4'),SCENES):
  LAYOUT['name']=layout;CUR['own']=own
  incoming=dict(turn=5,pitch=4,target=0,shotInterval=3,shotThreshold=2)
  normal_r,normal_d,_=run(adapter,own,scene,False,0.,incoming)
  if normal_d['g2']['applied'] and normal_r['pitch']!=incoming['pitch']:case=(layout,own,scene,incoming);break
 assert case is not None
 layout,own,scene,incoming=case;LAYOUT['name']=layout
 want=run(s3_adapter,own,scene,False,0.,incoming)[0]
 assert want['pitch']==incoming['pitch'] and normal_r==dict(want,pitch=normal_r['pitch'])
 def boom(*args):raise ValueError('g2 failure')
 ad.g2.decide_hold=boom
 r,d,_=run(adapter,own,scene,False,0.,incoming)
 ad.g2.decide_hold=orig_decide
 assert r==want and d['g2']['reason'].startswith('invalid:') and not d['g2']['applied']
 adapter.GUARD_HOLD_ALTITUDE_M=11000.
 r,d,_=run(adapter,own,scene,False,0.,incoming)
 assert r==want and d['g2']['reason'].startswith('invalid:');adapter.GUARD_HOLD_ALTITUDE_M=12000.
 set_flags('G2H',station=False)
 r,d,_=run(adapter,own,scene,False,0.,incoming);b=run(s3_adapter,own,scene,False,0.,incoming)
 assert r==b[0] and d['g2']['reason']=='invalid: the guard hold requires the L1 guard station' and 'l1' not in d
 set_flags('G2H')
 a,name,raw=agent(own,'none',scene);del raw[own]['spec']['weapon']['numMsls']
 CLOCK['t']=0.;r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(incoming))
 assert r==incoming and a._s1_last_decision['mode']=='R0_INVALID' and a._s1_last_decision['g2']['reason']=='no legal snapshot'
 LAYOUT['name']='A'
 units=reference_units()
 imports=set()
 for f in HELPERS:
  if f=='s1_reference.py':continue
  tree=ast.parse((HERE/'helpers'/f).read_text())
  imports|={n.names[0].name.split('.')[0] for n in ast.walk(tree) if isinstance(n,ast.Import)}|{n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) and n.level==0}
 assert imports<={'math'},imports
 same=[f for f in HELPERS if f not in ('g2_reference.py','s1_adapter.py')]
 for f in same:assert sha(HERE/'helpers'/f)==sha(S3_HELPERS/f),f
 for f in ('s1_adapter.py','g2_reference.py'):
  text=(HERE/'helpers'/f).read_text();assert '.truth' not in text and 'isSame' not in text,f
 # adapter の差分は G2H の部分だけ（S3 adapterの行は全部残り、足したのは docstring・import・旗・_guard_hold・apply_turn の段）
 old=(S3_HELPERS/'s1_adapter.py').read_text().splitlines();new=(HERE/'helpers'/'s1_adapter.py').read_text().splitlines()
 import difflib
 removed=[l for l in difflib.ndiff(old,new) if l.startswith('- ')]
 assert removed==['- どちらも false/None（またはs1_armに定数が無い）ならQ2のadapterと同じ行動・判断を返す。"""'],removed
 checks=dict(status='passed',sweep=results,deploy=deploy_res,mutants=mutants,flag_equalities=equal,reference_unit_checks=units,failure_isolation_checked=True,stdlib_only_imports=sorted(imports),
   reference_bytes_equal_S3=same,track_truth_not_referenced_in_submission_modules=True,adapter_lines_removed_from_S3=removed,
   constants=dict(HOLD_ALTITUDE_M=HOLD_ALTITUDE_M),configs={k:v for k,v in CONFIGS.items()},native_compatibility_claimed=False,performance_claimed=False,
   files_sha256={n:sha(HERE/n) for n in ('package.py','test_agent.py',*('helpers/'+h for h in HELPERS),'helpers/s1_arm.py')})
 save(HERE/'local_checks.json',checks);print({k:v for k,v in checks.items() if k not in ('files_sha256','configs')})

if __name__=='__main__':main()
