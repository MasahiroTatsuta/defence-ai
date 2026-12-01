"""S3 adapterを、Q2 adapter（Q2 sourceの実bytes、Q2の検査 local_checks.json 合格）に対して照合する。native互換性は別途Kaggle。
期待値は「Q2 adapterが返す行動・判断」に、この検査内で独立に書いたS3の規則を重ねたもの：
(b) S1の役割がある行で、E1の前の target（Q1の後）が相手護衛の航跡（この検査の配置では ESC・ESC_40・ESC_NEAR・ESC_FAR）を指すとき、
    自機の高度が10,000m以上なら上限60km、未満なら40kmで、3次元距離が上限を越えるなら target を0、越えなければ残す（Q2 adapterは40kmで切る）。
    Q2の規則は護衛の航跡には掛からないので、(b)で残った target はそのまま出る。
(a) S1の突破役で、S1が介入している行（mode が STRIKE か SEARCH）だけ、pitch を高度12,000m保持の指令（e＝12,000−高度：>1500→+10°、>250→+5°、|e|≤250→0°、≥−1500→−5°、それ未満→−10°）の pitchTable の番号にする。
turn・射撃設定・P1/W1/W2/Q1/L1/L2の記録は変えない。判断には s3 の記録が足され、e1 の記録に altitude・limit が足される。
実R0のdeployを通しても一致し、差し替え（target・pitch）が出力まで届くこと、変異を必ず検出すること、
旗 ESCORT_RANGE_BY_ALTITUDE=false・STRIKER_HOLD_ALTITUDE_M=None でQ2 adapterと完全一致すること、片方だけ入れたときにもう片方が何も変えないことも確かめる。"""
import ast,copy,itertools,math,random,sys,types,zipfile
from common import HERE,ROOT,save,sha
from package import BASE,transform,restore,ARMS,arm_source,HELPERS,HOLD_ALTITUDE_M,HIGH_ALTITUDE_M,HIGH_RANGE_M,LOW_RANGE_M
Q2_HELPERS=ROOT/'experiments/2026-11-30_q2-source/helpers'
S2_HELPERS=ROOT/'experiments/2026-11-16_s2-source/helpers'
for name,path in (('s3_test',HERE/'helpers'),('q2_orig',Q2_HELPERS),('s2_orig',S2_HELPERS)):
 pkg=types.ModuleType(name);pkg.__path__=[str(path)];sys.modules[name]=pkg
import s3_test.s1_adapter as adapter
import s3_test.s3_reference as s3
import s3_test.e1_reference as e1ref
import q2_orig.s1_adapter as q2_adapter
import s2_orig.s2_reference as s2ref

RANGE=dict(value=.1);CLOCK=dict(t=0.);BREAK=dict(ident=None)
def fake_rnorm(*args):return RANGE['value']
fake=types.ModuleType('s3_fake_agent_module');fake.calcRNorm=fake_rnorm;sys.modules['s3_fake_agent_module']=fake
class AgentStub(types.SimpleNamespace):pass
AgentStub.__module__='s3_fake_agent_module'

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




# 自機の高度：None は配置どおり（10,000m、(b)の区切りちょうど→60km）。(a)の5つの指令（+10°:2000・9999.5・10000、+5°:10500＝差1500ちょうど、0°:11750＝差250ちょうど、−5°:12800、−10°:14000）と、(b)の区切りのすぐ下（9999.5）を含める
ALTITUDES=(None,2000.,9999.5,10500.,11750.,12800.,14000.)
TIMES=(0.,630.)
PITCH_DEG=(-45,-30,-15,-10,-5,0,5,10,15)

def output(a,name):
 info=vars(a.actionInfos[name]).copy();info['target']=info['target'].to_json()
 return dict(info=info,last=a.last_action_obs,observables=a.observables)

def set_flags(hold=False,b_on=True,a_on=True):
 for m in (adapter,q2_adapter):
  m.STRIKERS=1;m.INCOMING_RETARGET=True;m.AMMO_RESERVE=True;m.DUAL_ENGAGE=True;m.SUPPORT_ALTITUDE_HOLD=hold;m.SUPPORT_AMMO_RESERVE=True;m.SUPPORT_CLOSING_DISCIPLINE=True
  m.GUARD_STATION=True;m.GUARD_AFTER_S=630.0;m.ESCORT_RANGE_HOLD=True;m.STRIKER_CLOSING_DISCIPLINE=True
 adapter.ESCORT_RANGE_BY_ALTITUDE=b_on;adapter.STRIKER_HOLD_ALTITUDE_M=12000.0 if a_on else None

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

def independent(own,scene,result,decision):
 """独立の期待値：(b) E1の前の target が護衛の航跡で、上限（高度10,000m以上で60km、未満40km）以内なら残す／越えれば0。(a) 介入中の突破役の pitch を保持の指令へ。"""
 pos=own_position(own);alt=-pos[2];strikers=decision.get('strikers')
 rec=dict(b_applied=None,b_changed=False,limit=60000. if alt>=10000. else 40000.,range=None,a_applied=False,command=None)
 out=dict(result)
 pre=int(decision['e1']['nn_target'])
 if strikers is not None and 1<=pre<=min(len(SCENES[scene]),5) and SCENES[scene][pre-1] in ESCORT_TRACKS:
  p=TRACKS[SCENES[scene][pre-1]][0];r=math.sqrt(sum((p[j]-pos[j])**2 for j in range(3)));rec['range']=r
  rec['b_applied']=r>rec['limit']
  want=0 if rec['b_applied'] else pre
  rec['b_changed']=want!=int(result['target']);out['target']=want
 if strikers is not None and own in strikers and decision.get('intervenes') is True and decision.get('mode') in ('STRIKE','SEARCH'):
  c=independent_command(alt);rec.update(a_applied=True,command=c);out['pitch']=PITCH_DEG.index(int(c))
 return out,rec

def sweep(hold=False,mutate=False,altitudes=ALTITUDES,layouts=None,ammos=(1,4),times=TIMES):
 set_flags(hold)
 c=dict(cases=0,b_escort_rows=0,b_kept_high=0,b_changed=0,b_boundary_60=0,b_boundary_40=0,b_support_changed=0,a_applied=0,a_changed=0,a_kept_not_striker=0,a_kept_not_intervening=0,
        a_under_mws=0,a_supports=0,a_by_command={},with_l2_turn=0,q2_applied=0)
 for layout,own,mws,scene,alt,ammo in itertools.product(layouts or LAYOUTS,('F1','F2','F3','F4'),(False,True),SCENES,altitudes,ammos):
  LAYOUT['name']=layout;ALT['v']=alt;AMMO['v']=ammo;AMMO['zero']=None
  for target,t in itertools.product(range(0,len(SCENES[scene])+1),times):
   action=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
   base_r,base_d,_=run(q2_adapter,own,scene,mws,t,action)
   want_r,rec=independent(own,scene,base_r,base_d)
   got_r,got_d,_=run(adapter,own,scene,mws,t,action)
   if mutate:
    if got_r!=want_r or bool(got_d.get('s3',{}).get('applied'))!=rec['a_applied']:return 'detected'
    continue
   e=got_d['e1'];s=got_d['s3'];q=got_d['q2']
   assert got_r==want_r,(layout,own,mws,scene,alt,ammo,target,t,got_r,want_r,rec,e,s)
   assert {k:v for k,v in got_d.items() if k not in ('e1','q2','s3','n1')}=={k:v for k,v in base_d.items() if k not in ('e1','q2','n1')},(layout,own,scene,target,t)
   if 'n1' in base_d:
    # N1の旗をonにした検査：N1は(a)の後なので、突破役のn1の記録のnn_pitchは(a)の後のpitch（N1は突破役に掛からない）。支援機はQ2 adapterと同じ
    if own in (base_d.get('strikers') or []):assert not got_d['n1']['applied'] and got_d['n1']['nn_pitch']==got_d['n1']['applied_pitch']==want_r['pitch'],got_d['n1']
    else:assert got_d['n1']==base_d['n1'],(got_d['n1'],base_d['n1'])
   # e1：E1の前の target は同じ。altitude・limit を記録し、(b)の結果だけが違う
   be=base_d['e1'];pos=own_position(own)
   assert e['nn_target']==be['nn_target'] and e['altitude']==-pos[2] and e['limit']==rec['limit'] and not str(e['reason']).startswith('invalid'),(e,rec)
   if rec['b_applied'] is None:assert {k:v for k,v in e.items() if k not in ('altitude','limit')}==be,(e,be)
   else:
    assert e['applied']==rec['b_applied'] and e['escort_track'] is True and abs(e['range']-rec['range'])<=1e-9*rec['range'],(e,rec)
    c['b_escort_rows']+=1;c['b_kept_high']+=(not e['applied']) and rec['range']>40000.;c['b_boundary_60']+=abs(rec['range']-60000.)<1e-6;c['b_boundary_40']+=abs(rec['range']-40000.)<1e-6
   # q2：(b)で target が変わらなければQ2と同じ。変わった（護衛の航跡を残した）行は護衛なのでQ2は掛からない
   if not rec['b_changed']:assert q==base_d['q2'],(q,base_d['q2'])
   else:assert q['nn_target']==want_r['target'] and not q['applied'] and q['reason']==('escort track' if own in (base_d.get('strikers') or []) else 'not a striker'),q
   c['b_changed']+=rec['b_changed'];strk=base_d.get('strikers') or [];c['b_support_changed']+=rec['b_changed'] and own not in strk
   # s3：(a)
   assert s['nn_pitch']==action['pitch'] and s['applied']==rec['a_applied']   # (a)はN1より前なので、記録のnn_pitchは入ってきた行動のpitch（N1の旗をonにした検査ではQ2 adapterの出力のpitchと違う） and s['applied_pitch']==want_r['pitch'] and not str(s['reason']).startswith('invalid'),(s,rec)
   assert s['altitude']==-pos[2]
   if rec['a_applied']:
    assert s['command_deg']==rec['command'];c['a_by_command'][rec['command']]=c['a_by_command'].get(rec['command'],0)+1
   c['cases']+=1;c['a_applied']+=s['applied'];c['a_changed']+=s['applied'] and s['applied_pitch']!=action['pitch']
   c['a_kept_not_striker']+=s['reason']=='not a striker';c['a_kept_not_intervening']+=s['reason']=='S1 not intervening'
   c['a_under_mws']+=s['applied'] and mws;c['a_supports']+=s['applied'] and own not in strk
   c['with_l2_turn']+=bool(got_d.get('l1',{}).get('applied'));c['q2_applied']+=bool(q['applied'])
 c['a_by_command']={str(k):v for k,v in sorted(c['a_by_command'].items())}
 return c

def deploy_check(functions):
 set_flags(False);n=dict(cases=0,changed=0,changed_reaches_output=0,target_changed=0,pitch_changed=0)
 for layout,own,scene,alt in itertools.product(('B','D','E'),('F1','F2','F3','F4'),(4,6,9,12,14,16),(None,2000.,12800.)):
  LAYOUT['name']=layout;ALT['v']=alt;AMMO['v']=4;AMMO['zero']=None
  for target in range(1,len(SCENES[scene])+1):
   incoming=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
   base_r,base_d,_=run(q2_adapter,own,scene,False,0.,incoming);want_r,rec=independent(own,scene,base_r,base_d)
   outs=[]
   for k,fn in enumerate(functions):
    a,name,raw=agent(own,'none',scene)
    CLOCK['t']=0.;actual=[dict(want_r)] if k==0 else [dict(incoming)]
    fn(a,actual);outs.append(output(a,name))
   assert outs[0]==outs[1],(layout,own,scene,target,alt)
   if want_r!=base_r:
    n['changed']+=1;n['target_changed']+=want_r['target']!=base_r['target'];n['pitch_changed']+=want_r['pitch']!=base_r['pitch']
    a,name,raw=agent(own,'none',scene);CLOCK['t']=0.;functions[0](a,[dict(base_r)]);n['changed_reaches_output']+=output(a,name)!=outs[0]
   n['cases']+=1
 ALT['v']=None
 assert n['target_changed']>0 and n['pitch_changed']>0 and n['changed_reaches_output']==n['changed'],n
 return n

def reference_units():
 n=0;esc=lambda p,v:p[0]>100000
 table=[math.radians(x) for x in PITCH_DEG]
 # (b) 上限：ちょうど10,000mは60km、すぐ下は40km。非有限・型違いは拒否
 assert s3.escort_range_limit(10000.)==60000. and s3.escort_range_limit(10000)==60000. and s3.escort_range_limit(9999.999999)==40000. and s3.escort_range_limit(15000.)==60000. and s3.escort_range_limit(-5.)==40000.;n+=5
 for bad in (math.nan,math.inf,-math.inf,None,True,'1e4'):
  try:s3.escort_range_limit(bad);raise AssertionError(bad)
  except ValueError:n+=1
 # (b) 判定：上限40kmではE1と完全に同じ（ランダムな位置・航跡・target）
 rng=random.Random(11)
 for _ in range(3000):
  own=(rng.uniform(-5e4,1.5e5),rng.uniform(-1e5,1e5),-rng.uniform(1e3,1.5e4))
  en=[((rng.uniform(5e4,1.6e5),rng.uniform(-1e5,1e5),-rng.uniform(9.4e3,1.06e4)),(rng.uniform(-300,300),rng.uniform(-300,300),0.)) for _ in range(rng.randint(0,6))]
  k=rng.randint(0,6);st=rng.choice((None,['S'],['S','T']))
  from s3_test.s1_reference import is_escort_track
  assert s3.decide_escort(k,st,own,en,5,is_escort_track,40000.)==e1ref.decide(k,st,own,en,5,is_escort_track)
 n+=1
 E=[((130000.,0.,-10000.),(0.,250.,0.)),((70000.,0.,-10000.),(0.,0.,0.))]
 own=(70000.,0.,-10000.)
 r=s3.decide_escort(1,['S'],own,E,5,esc,60000.);assert not r['applied'] and r['range']==60000. and r['reason']=='escort within range';n+=1   # ちょうど60kmは撃てる
 r=s3.decide_escort(1,['S'],(69999.,0.,-10000.),E,5,esc,60000.);assert r['applied'] and r['applied_target']==0;n+=1
 r=s3.decide_escort(1,['S'],(69999.,0.,-10000.),E,5,esc,40000.);assert r['applied'];n+=1
 r=s3.decide_escort(1,None,(0.,0.,0.),E,5,esc,60000.);assert not r['applied'] and r['reason']=='no S1 roles';n+=1
 for bad in ((1,['S'],own,E,5,esc,0.),(1,['S'],own,E,5,esc,math.nan),(1,['S'],own,E,5,esc,None),(1,['S'],own,E,5,esc,True),(-1,['S'],own,E,5,esc,6e4),(1,['S'],own,E,0,esc,6e4)):
  try:s3.decide_escort(*bad);raise AssertionError(bad)
  except ValueError:n+=1
 # (a) 指令：S2（s2_reference、12km腕）と同じ指令・同じ番号（区切りの両側と乱数の高度）
 alts=[12000.-d for b in (250.,1500.) for d in (b,-b,b+1e-9,b-1e-9,-b+1e-9,-b-1e-9)]+[rng.uniform(-1e3,2e4) for _ in range(3000)]+[0.,12000.,2000.,15000.]
 for a in alts:
  assert s3.pitch_command_deg(a)==s2ref.pitch_command_deg(a,12000.) and s3.pitch_index(table,a)==s2ref.pitch_index(table,a,12000.),a
 n+=1
 for a,deg in ((12000.,0.),(11750.,0.),(12250.,0.),(11749.,5.),(10500.,5.),(10499.,10.),(12251.,-5.),(13500.,-5.),(13501.,-10.)):assert s3.pitch_command_deg(a)==deg,(a,deg);n+=1
 for bad in (math.nan,math.inf,None,True):assert s3.pitch_command_deg(bad) is None;n+=1
 keep=lambda r,reason:not r['applied'] and r['reason']==reason and r['applied_pitch']==4
 assert keep(s3.decide_hold('S',4,None,'STRIKE',True,2000.,table),'no S1 roles') and keep(s3.decide_hold('X',4,['S'],'STRIKE',True,2000.,table),'not a striker');n+=2
 for mode,iv in (('R0_EVADE',False),('R0_UNKNOWN_MWS',False),('R0_INVALID',False),('STRIKE',False),('R0_SUPPORT',True),('SEARCH',1)):assert keep(s3.decide_hold('S',4,['S'],mode,iv,2000.,table),'S1 not intervening'),(mode,iv);n+=1
 assert keep(s3.decide_hold('S',4,['S'],'STRIKE',True,math.nan,table),'non-finite altitude');n+=1
 r=s3.decide_hold('S',1,['S'],'STRIKE',True,2000.,[0.,0.1]);assert not r['applied'] and r['applied_pitch']==1 and r['reason']=='no unique pitch table entry' and r['command_deg']==10.;n+=1
 r=s3.decide_hold('S',4,['S'],'STRIKE',True,2000.,table+[math.radians(10.)]);assert not r['applied'] and r['reason']=='no unique pitch table entry';n+=1
 r=s3.decide_hold('S',4,['S'],'SEARCH',True,2000.,table);assert r['applied'] and r['applied_pitch']==7 and r['command_deg']==10.;n+=1
 r=s3.decide_hold('S',4,['S'],'STRIKE',True,12000.,table);assert r['applied'] and r['applied_pitch']==5;n+=1
 r=s3.decide_hold('S',4,['S'],'STRIKE',True,14000.,table);assert r['applied'] and r['applied_pitch']==3;n+=1
 for bad in (('S',9,['S'],'STRIKE',True,2000.,table),('S',-1,['S'],'STRIKE',True,2000.,table),('S',True,['S'],'STRIKE',True,2000.,table),('S',1.5,['S'],'STRIKE',True,2000.,table)):
  try:s3.decide_hold(*bad);raise AssertionError(bad)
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
  local=dict(ns);exec(compile(ast.Module(body=[deploy(tree)],type_ignores=[]),'<actual-R0-S3-deploy>','exec'),local);functions.append(local['deploy'])
 results={}
 c=sweep(False);results['Q2_base']=c
 assert c['b_changed']>0 and c['b_kept_high']>0 and c['b_boundary_60']>0 and c['b_boundary_40']>0 and c['b_support_changed']>0,c
 assert c['a_applied']>0 and c['a_changed']>0 and c['a_kept_not_striker']>0 and c['a_kept_not_intervening']>0 and c['a_under_mws']==0 and c['a_supports']==0 and len(c['a_by_command'])==5,c
 c=sweep(True,altitudes=(None,2000.,12800.));results['Q2_with_N1_hold_flag']=c
 deploy_res=deploy_check(functions)
 # 変異：保持高度・区切り・角度・対象・高度の区切り・上限・距離の測り方を変えると、独立の期待値との食い違いで必ず検出される（期待値は本来の規則のまま、実装側を変える）
 # 変異の検査は(a)(b)が時刻・残弾によらないので時刻0・残弾4に絞り、境界の配置（D・E）を先に、(a)の区切りの内側（差400m）を加えた高度で回す
 MUTANT_SWEEP=dict(altitudes=ALTITUDES+(11600.,),layouts=('D','E','B','C','A','F'),ammos=(4,),times=(0.,))
 mutants={};orig_hold=s3.decide_hold;orig_limit=s3.escort_range_limit;orig_escort=s3.decide_escort
 import s3_test.s1_adapter as ad
 def hold_variant(target=12000.,small=250.,large=1500.,sdeg=5.,ldeg=10.,role='striker',any_mode=False,mws_too=False):
  def decide(own_name,nn_pitch,strikers,mode,intervenes,altitude_m,table):
   r=orig_hold(own_name,nn_pitch,strikers,mode,intervenes,altitude_m,table)
   if strikers is None:return r
   is_striker=own_name in strikers
   eligible=(is_striker if role=='striker' else (not is_striker) if role=='support' else True)
   active=(intervenes is True and mode in ('STRIKE','SEARCH')) or any_mode or (mws_too and mode=='R0_EVADE')
   if not (eligible and active):return dict(r,applied=False,applied_pitch=int(nn_pitch))
   e=target-altitude_m;c=ldeg if e>large else sdeg if e>small else 0. if e>=-small else -sdeg if e>=-large else -ldeg
   hits=[i for i,v in enumerate(table) if abs(v-math.radians(c))<=1e-9]
   if len(hits)!=1:return dict(r,applied=False,applied_pitch=int(nn_pitch))
   return dict(r,applied=True,applied_pitch=hits[0],command_deg=c)
  return decide
 def limit_variant(threshold=10000.,high=60000.,low=40000.,strict=False):
  def limit(a):
   if not math.isfinite(a):raise ValueError('x')
   return high if (a>threshold if strict else a>=threshold) else low
  return limit
 def escort_variant(inclusive=False,horizontal=False,ignore_altitude=False):
  def decide(nn_target,strikers,own_p,enemies,max_enemy,is_esc,limit_m):
   r=orig_escort(nn_target,strikers,own_p,enemies,max_enemy,is_esc,40000. if ignore_altitude else limit_m)
   if r['range'] is None:return r
   p=enemies[int(nn_target)-1][0];dims=2 if horizontal else 3
   rr=math.sqrt(sum((p[j]-own_p[j])**2 for j in range(dims)))
   lim=40000. if ignore_altitude else limit_m
   hold=rr>=lim if inclusive else rr>lim
   return dict(r,applied=hold,applied_target=0 if hold else int(nn_target),range=rr)
  return decide
 for label,kw in (('hold 11,000 m',dict(target=11000.)),('hold 13,000 m',dict(target=13000.)),('small band 500 m',dict(small=500.)),('large band 1,000 m',dict(large=1000.)),
                  ('angles 10/15',dict(sdeg=10.,ldeg=15.)),('supports instead of the striker',dict(role='support')),('every fighter regardless of S1 intervention',dict(role='all',any_mode=True)),
                  ('also when S1 does not intervene',dict(any_mode=True)),('also under own MWS',dict(mws_too=True))):
  ad.s3.decide_hold=hold_variant(**kw)
  try:mutants['(a) '+label]=sweep(False,mutate=True,**MUTANT_SWEEP)
  except AssertionError:mutants['(a) '+label]='detected'
  ad.s3.decide_hold=orig_hold
 for label,kw in (('altitude threshold 9,000 m',dict(threshold=9000.)),('altitude threshold 11,000 m',dict(threshold=11000.)),('exactly 10,000 m is low',dict(strict=True)),
                  ('high limit 50 km',dict(high=50000.)),('high limit 70 km',dict(high=70000.)),('low limit 50 km',dict(low=50000.))):
  ad.s3.escort_range_limit=limit_variant(**kw)
  try:mutants['(b) '+label]=sweep(False,mutate=True,**MUTANT_SWEEP)
  except AssertionError:mutants['(b) '+label]='detected'
  ad.s3.escort_range_limit=orig_limit
 for label,kw in (('exactly the limit held',dict(inclusive=True)),('horizontal range',dict(horizontal=True)),('altitude ignored (E1 40 km)',dict(ignore_altitude=True))):
  ad.s3.decide_escort=escort_variant(**kw)
  try:mutants['(b) '+label]=sweep(False,mutate=True,**MUTANT_SWEEP)
  except AssertionError:mutants['(b) '+label]='detected'
  ad.s3.decide_escort=orig_escort
 # 支援機には(b)を当てない変異：支援機の行だけ40kmのままにする（自機名は apply_turn を包んで渡す）
 CUR=dict(own=None);orig_apply=ad.apply_turn
 def apply_with_own(agent,p_idx,own_name,*a):CUR['own']=own_name;return orig_apply(agent,p_idx,own_name,*a)
 def support_low(nn_target,strikers,own_p,enemies,max_enemy,is_esc,limit_m):
  return orig_escort(nn_target,strikers,own_p,enemies,max_enemy,is_esc,limit_m if CUR['own'] in (strikers or []) else 40000.)
 ad.apply_turn=apply_with_own;ad.s3.decide_escort=support_low
 try:mutants['(b) strikers only (supports keep 40 km)']=sweep(False,mutate=True,**MUTANT_SWEEP)
 except AssertionError:mutants['(b) strikers only (supports keep 40 km)']='detected'
 ad.apply_turn=orig_apply;ad.s3.decide_escort=orig_escort
 assert all(v=='detected' for v in mutants.values()),mutants
 # 旗：両方off ならQ2 adapterと、返す行動・判断が完全一致（s3の記録も e1 の altitude・limit も付かない）。片方だけなら、もう片方は何も変えない
 equal=dict(both_off=0,b_only=0,a_only=0)
 for layout,own,mws,scene,t,alt in itertools.product(('B','D','E'),('F1','F2','F3','F4'),(False,True),SCENES,(0.,630.),(None,2000.)):
  LAYOUT['name']=layout;AMMO['v']=4;ALT['v']=alt
  for target in range(0,len(SCENES[scene])+1):
   action=dict(turn=5,pitch=4,target=target,shotInterval=1,shotThreshold=2)
   set_flags(b_on=False,a_on=False)
   a=run(adapter,own,scene,mws,t,action);b=run(q2_adapter,own,scene,mws,t,action)
   assert a[0]==b[0] and a[1]==b[1] and 's3' not in a[1] and 'limit' not in a[1]['e1'];equal['both_off']+=1
   set_flags(b_on=True,a_on=False)
   a=run(adapter,own,scene,mws,t,action);want,rec=independent(own,scene,b[0],b[1])
   assert a[0]==dict(want,pitch=b[0]['pitch']) and 's3' not in a[1];equal['b_only']+=1
   set_flags(b_on=False,a_on=True)
   a=run(adapter,own,scene,mws,t,action)
   assert a[0]==dict(want,target=b[0]['target']) and a[1]['e1']==b[1]['e1'] and a[1]['q2']==b[1]['q2'] and 's3' in a[1];equal['a_only']+=1
 set_flags(False);AMMO['v']=4;ALT['v']=None;AMMO['zero']=None
 # 失敗の切り分け：(a)・(b)の判定が例外でも、その前の行動のまま返す。両方が実際に働く場面を探して使う
 case=None
 for layout,own,scene in itertools.product(LAYOUTS,('F1','F2','F3','F4'),SCENES):
  LAYOUT['name']=layout
  for target in range(1,len(SCENES[scene])+1):
   incoming=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
   normal_r,normal_d,_=run(adapter,own,scene,False,0.,incoming)
   if normal_d['s3']['applied'] and normal_d['e1']['escort_track'] and not normal_d['e1']['applied'] and normal_d['e1']['range']>40000.:case=(layout,own,scene,incoming);break
  if case:break
 assert case is not None
 layout,own,scene,incoming=case;LAYOUT['name']=layout
 want=run(q2_adapter,own,scene,False,0.,incoming)[0]
 assert want['target']==0 and normal_r['target']==incoming['target'] and normal_r['pitch']!=want['pitch'],(want,normal_r)
 def boom(*args):raise ValueError('s3 failure')
 ad.s3.decide_hold=boom
 r,d,_=run(adapter,own,scene,False,0.,incoming)
 ad.s3.decide_hold=orig_hold
 assert r==dict(normal_r,pitch=want['pitch']) and d['s3']['reason'].startswith('invalid:') and not d['s3']['applied']
 ad.s3.decide_escort=boom
 r,d,_=run(adapter,own,scene,False,0.,incoming)
 ad.s3.decide_escort=orig_escort
 # E1の判定が例外ならE1の前の target（Q2も護衛なので掛からない）のまま。記録は invalid・altitude/limit=None
 assert r==normal_r and d['e1']['reason'].startswith('invalid:') and d['e1']['altitude'] is None and d['e1']['limit'] is None
 adapter.STRIKER_HOLD_ALTITUDE_M=11000.
 r,d,_=run(adapter,own,scene,False,0.,incoming)
 assert r['pitch']==want['pitch'] and d['s3']['reason'].startswith('invalid:');adapter.STRIKER_HOLD_ALTITUDE_M=12000.
 a,name,raw=agent(own,'none',scene);del raw[own]['spec']['weapon']['numMsls']
 CLOCK['t']=0.;r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],[],dict(incoming))
 assert r==incoming and a._s1_last_decision['mode']=='R0_INVALID' and a._s1_last_decision['s3']['reason']=='no legal snapshot' and a._s1_last_decision['e1']['limit'] is None
 LAYOUT['name']='A'
 units=reference_units()
 imports=set()
 for f in ('p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','w2_reference.py','q1_reference.py','l1_reference.py','l2_reference.py','e1_reference.py','q2_reference.py','s3_reference.py','s1_adapter.py'):
  tree=ast.parse((HERE/'helpers'/f).read_text())
  imports|={n.names[0].name.split('.')[0] for n in ast.walk(tree) if isinstance(n,ast.Import)}|{n.module for n in ast.walk(tree) if isinstance(n,ast.ImportFrom) and n.level==0}
 assert imports<={'math'},imports
 for f in ('s1_reference.py','p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','w2_reference.py','q1_reference.py','l1_reference.py','l2_reference.py','e1_reference.py','q2_reference.py'):assert sha(HERE/'helpers'/f)==sha(Q2_HELPERS/f),f
 for f in ('s1_adapter.py','s3_reference.py'):
  text=(HERE/'helpers'/f).read_text();assert '.truth' not in text and 'isSame' not in text,f
 checks=dict(status='passed',sweep=results,deploy=deploy_res,mutants=mutants,flag_equalities=equal,reference_unit_checks=units,failure_isolation_checked=True,stdlib_only_imports=sorted(imports),
   s1_p1_w1_d2_n1_w2_q1_l1_l2_e1_q2_reference_bytes_equal_Q2=True,track_truth_not_referenced_in_submission_modules=True,
   constants=dict(HOLD_ALTITUDE_M=HOLD_ALTITUDE_M,HIGH_ALTITUDE_M=HIGH_ALTITUDE_M,HIGH_RANGE_M=HIGH_RANGE_M,LOW_RANGE_M=LOW_RANGE_M),native_compatibility_claimed=False,performance_claimed=False,
   files_sha256={n:sha(HERE/n) for n in ('package.py','test_agent.py',*('helpers/'+h for h in HELPERS),'helpers/s1_arm.py')})
 save(HERE/'local_checks.json',checks);print({k:v for k,v in checks.items() if k!='files_sha256'})

if __name__=='__main__':main()
