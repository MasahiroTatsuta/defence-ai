"""LCR adapter の手元検査。新しい対戦0。native互換性は探索の先頭jobの全行再計算（lcr_verify）で確かめる。
stub の世界は HG の検査（experiments/2026-12-08_hg-source/test_agent.py。その中の PD・EV1 の stub）をそのまま読み込み、1つの Agent に行を時間順に流す
（引き金は機体〈Agent〉ごとの状態なので、行の並びで検査する）。自機の高度は、世界を作った後に自機の位置の z だけを書き換えて変える。
(1) 旗 LCR（LCH の旗＋RAID_STRIKER=True・RAID_STRIKER_DEADLINE_S=240）：各行の行動・判断が、LCH の adapter（LCH の候補ZIPと同一bytes、LCH の旗）の
    同じ行の行動・判断に、この検査の中で独立に書いた HR の期待値を当てたものと一致する。
    - gate：HG の検査の独立の引き金（indep_trigger）が働いていて、その時刻が240秒以下。decision['hr'] の reason も3通りを照合する。
    - (b)：e1 に自機の高度を足す。gate で自機の高度が10,000m以上なら上限を60km にし、相手護衛の航跡（HG の検査の独立の識別）までの3次元距離
      （この検査の中で位置から計算）が30km超60km以下で E2 が target を0にした行は target を戻す（reason 'escort within range'）。
      そのとき RC の記録も、target が相手護衛の航跡を指す形（'escort track'、高度は航跡の高度）になり、射撃閾値は変わらない。
    - (a)：gate で、S1 が介入している突破役（STRIKE・SEARCH）なら、pitch を高度保持の指令（12,000m との差が1,500m超なら±10°、250m超なら±5°、
      ±250m以内は0°）の pitchTable の番号にする。nn_pitch は LCH の行動の pitch（HG の高度保持の後）。gate でない行は reason 'not gated'。
(2) 旗 RAID_STRIKER=False：LCH の adapter と行動・判断が完全一致（hr・hr_hold の記録も、e1 の altitude も付かない）。LCH・LC の旗の組。
(3) 変異（期限 230・250秒、高度の境 9,000・11,000m、上限 50・70km、突破役でない機体にも保持、保持しない、保持高度 11,000m、
    gate を常に立てる、(b) を当てない、引き金を E1 の後で進める〈元の位置〉）を必ず検出する。
出力 local_checks.json。"""
import ast,contextlib,copy,importlib.util,itertools,math,sys,types,zipfile
from collections import Counter
from pathlib import Path
HERE0=Path(__file__).resolve().parent
HG_SOURCE=HERE0.parent/'2026-12-08_hg-source'
LCH_SOURCE=HERE0.parent/'2026-12-10_lch-source'
sys.path.insert(0,str(HG_SOURCE))
_spec=importlib.util.spec_from_file_location('hg_test_agent',HG_SOURCE/'test_agent.py');H=importlib.util.module_from_spec(_spec);sys.modules['hg_test_agent']=H;_spec.loader.exec_module(H)
sys.path.remove(str(HG_SOURCE));del sys.modules['common']
sys.path.insert(0,str(HERE0))
from common import HERE,ROOT,save,sha
assert HERE==HERE0
E=H.E;T=H.T;TR=H.TR
for _name,_path in (('lch_base',LCH_SOURCE/'helpers'),('lcr_test',HERE/'helpers')):
    _pkg=types.ModuleType(_name);_pkg.__path__=[str(_path)];sys.modules[_name]=_pkg
import lch_base.s1_adapter as base
import lcr_test.s1_adapter as adapter
assert Path(base.__file__).parent==LCH_SOURCE/'helpers' and Path(adapter.__file__).parent==HERE/'helpers'
assert zipfile.ZipFile(LCH_SOURCE/'LCH_candidate.zip').read('s1_adapter.py')==(LCH_SOURCE/'helpers/s1_adapter.py').read_bytes()


def flags_of(path):
    return {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(Path(path).read_text()).body if isinstance(n,ast.Assign)}


LCH_FLAGS=flags_of(LCH_SOURCE/'helpers/s1_arm.py')
assert LCH_FLAGS==dict(STRIKERS=1,INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,
  SUPPORT_CLOSING_DISCIPLINE=True,GUARD_STATION=True,GUARD_AFTER_S=630.0,ESCORT_RANGE_HOLD=True,ESCORT_RANGE_M=30000.0,EVASION_FAST=True,
  POST_LAUNCH_DRAG=True,SHOT_RANGE_CAP=True,RAID_GUARD=True)
LCR_FLAGS=dict(LCH_FLAGS,RAID_STRIKER=True,RAID_STRIKER_DEADLINE_S=240.0)
OFF_SETS=dict(LCH=dict(LCH_FLAGS,RAID_STRIKER=False),LC=dict(LCH_FLAGS,RAID_GUARD=False,RAID_STRIKER=False))
DEADLINE=240.0
PITCH_DEG=(-45,-30,-15,-10,-5,0,5,10,15)   # stub の pitchTable（度）

# 相手護衛の特徴を満たす航跡（自チーム座標、高度10,000m前後・水平180〜330m/s・x 105〜155km）。配置Dの突破役F4（90km,0,高度10km）から
# E_A 41km・E_B 55.9km・E_C 65.2km、配置DのF3（80km,30km）から E_A 59.2km、配置EのF4（70km,0）から E_A 61km。ちょうど30・60kmは作らない。
TR.update(E_A=((131000.,0.,-10000.),(0.,250.,0.)),E_B=((145000.,10000.,-10000.),(0.,-250.,0.)),E_C=((155000.,-5000.,-10200.),(-200.,100.,0.)))
assert all(H.indep_escort(*TR[k]) for k in ('E_A','E_B','E_C'))
F=float
HR_TIMELINES={
  'hr180':[(F(0),('E_A',)),(F(150),('E_A','HF')),(F(180),('E_B','L_A','L_B')),(F(200),('E_A',)),(F(260),('E_C','HF')),(F(400),('E_B',)),(F(640),('E_A','L_A'))],
  'hr240':[(F(0),('E_B',)),(F(100),('E_A','HF')),(F(240),('E_A','L_A','L_B')),(F(241),('E_B',)),(F(500),('E_C',)),(F(650),('E_A',))],
  'hr245':[(F(0),('E_A',)),(F(100),('E_B','HF')),(F(245),('E_A','L_A','L_B')),(F(246),('E_B',)),(F(500),('E_C',)),(F(650),('E_A',))],
  'hr_none':[(F(0),('E_A',)),(F(100),('E_B','L_A','L_B')),(F(200),('E_C',)),(F(640),('E_A',))]}
TL=dict(HR_TIMELINES,**H.TIMELINES)
ALTS=(None,9500.,2000.,12800.)   # None は配置の高度（10,000m ちょうど、(b) の高い側）


def set_flags(mod,flags):
    for k,v in flags.items():setattr(mod,k,v)


def run(mod,own,tl,mws,yaw,angle,layout,action,alt):
    a,name,raw=E.world(own,0,mws,yaw,angle,layout)
    if alt is not None:a.ourMotion[0].p[2]=-alt
    outs=[]
    for t,keys in tl:
        T.CLOCK['t']=t
        a.lastTrackInfo=[T.Track(tuple(E.rot(TR[k][0],angle)),tuple(E.rot(TR[k][1],angle)),ident=k) for k in keys]
        r=mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
        outs.append((dict(r),copy.deepcopy(a._s1_last_decision)))
    return outs


def indep_command(altitude):
    e=12000.-altitude
    if e>1500.:return 10.
    if e>250.:return 5.
    if e>=-250.:return 0.
    if e>=-1500.:return -5.
    return -10.


def expect(r0,d0,trig,own,layout,alt,keys,c=None):
    """LCH の行（r0, d0）に HR の独立の期待値を当てる。"""
    r=dict(r0);d=copy.deepcopy(d0)
    tt=trig['trigger_time'];gated=bool(trig['active']) and tt<=DEADLINE
    d['hr']=dict(gated=gated,trigger_time=tt,deadline=DEADLINE,reason='trigger not active' if tt is None else 'trigger by the deadline' if gated else 'trigger after the deadline')
    x,y,_=T.LAYOUTS[layout][own];altitude=10000. if alt is None else alt;q=(float(x),float(y),-altitude)
    e1=dict(d['e1']);e1['altitude']=altitude
    assert e1['limit']==30000.
    if gated and altitude>=10000.:
        e1['limit']=60000.
        k=e1['nn_target']
        if e1['escort_track'] and k>=1:
            p,v=TR[keys[k-1]];assert H.indep_escort(p,v);rng=math.dist(q,p);assert abs(rng-e1['range'])<=1e-6*rng,(rng,e1['range'])
            if c is not None:c['band_rows']+=30000.<rng<=60000.
            if e1['applied'] and not rng>60000.:
                assert e1['applied_target']==0 and r['target']==0
                e1.update(applied=False,applied_target=k,reason='escort within range');r['target']=k
                rc=dict(d['rc']);assert rc['target']==0 and rc['reason']=='no target' and not rc['applied'] and rc['applied_threshold']==rc['nn_threshold']
                rc.update(target=k,altitude=-p[2],escort_track=True,reason='escort track');d['rc']=rc
                if c is not None:c['target_restored']+=1
    d['e1']=e1
    p0=r0['pitch'];hold=dict(applied=False,nn_pitch=p0,applied_pitch=p0,altitude=None,command_deg=None,reason='not gated')
    if gated:
        strikers=d0.get('strikers');hold['altitude']=altitude
        if strikers is None:hold['reason']='no S1 roles'
        elif own not in strikers:hold['reason']='not a striker'
        elif not (d0.get('intervenes') is True and d0.get('mode') in ('STRIKE','SEARCH')):hold['reason']='S1 not intervening'
        else:
            cmd=indep_command(altitude);i=PITCH_DEG.index(cmd);hold.update(applied=True,applied_pitch=i,command_deg=cmd,reason='striker altitude hold');r['pitch']=i
            if c is not None:c['hold_applied']+=1;c['hold_changed']+=i!=p0
    d['hr_hold']=hold
    if c is not None:c['gated_rows']+=gated;c['rows']+=1
    return r,d


def cases():
    for name in TL:
        for alt,layout,own,mws,(yaw,angle),action in itertools.product(ALTS if name in HR_TIMELINES else (None,),H.LAYOUTS,('F1','F2','F3','F4'),
                                                                      ('none','ahead_left10'),E.GEOMS,H.ACTIONS):
            yield name,alt,layout,own,mws,yaw,angle,action


def sweep(mutation=None):
    c=Counter()
    for name,alt,layout,own,mws,yaw,angle,action in cases():
        tl=TL[name];trig=H.indep_trigger(tl)
        set_flags(base,LCH_FLAGS);want=run(base,own,tl,mws,yaw,angle,layout,action,alt)
        set_flags(adapter,LCR_FLAGS)
        with (mutation() if mutation else contextlib.nullcontext()):
            got=run(adapter,own,tl,mws,yaw,angle,layout,action,alt)
        for i,((gr,gd),(r0,d0),(t,keys)) in enumerate(zip(got,want,tl)):
            wr,wd=expect(r0,d0,trig[i],own,layout,alt,keys,None if mutation else c)
            if mutation:
                if gr!=wr or gd!=wd:return 'detected'
                continue
            key=(name,alt,layout,own,mws,yaw,angle,action['turn'],i)
            assert gr==wr,(key,gr,wr)
            assert gd==wd,(key,{k:(gd.get(k),wd.get(k)) for k in set(gd)|set(wd) if gd.get(k)!=wd.get(k)})
        c['sequences']+=1
    return 'not detected' if mutation else dict(c)


def flag_off_equal():
    n=0
    for label,flags in OFF_SETS.items():
        for name,layout,own,mws in itertools.product(TL,('A','D','E','F'),('F1','F2','F3','F4'),('none','ahead_left10')):
            yaw,angle=E.GEOMS[n%3];action=H.ACTIONS[n%2];alt=ALTS[n%4]
            set_flags(adapter,flags);set_flags(base,{k:v for k,v in flags.items() if k!='RAID_STRIKER'})
            a=run(adapter,own,TL[name],mws,yaw,angle,layout,action,alt);b=run(base,own,TL[name],mws,yaw,angle,layout,action,alt)
            assert a==b and all('hr' not in d and 'hr_hold' not in d and 'altitude' not in d.get('e1',{}) for _,d in a),(label,name,layout,own,mws);n+=1
    set_flags(base,LCH_FLAGS)
    return n


@contextlib.contextmanager
def patched(mod,**values):
    old={k:getattr(mod,k) for k in values}
    for k,v in values.items():setattr(mod,k,v)
    try:yield
    finally:
        for k,v in old.items():setattr(mod,k,v)


def _hold_everyone():
    orig=adapter.s3.decide_hold
    def f(own,nn,strikers,mode,intervenes,alt,table):return orig(own,nn,[own],'STRIKE',True,alt,table)
    return patched(adapter.s3,decide_hold=f)


def _no_hold():
    orig=adapter.s3.decide_hold
    def f(own,nn,strikers,mode,intervenes,alt,table):return orig(own,nn,None,mode,intervenes,alt,table)
    return patched(adapter.s3,decide_hold=f)


def _late_trigger():
    """引き金を E1 の後（HG の元の位置）で進める：gate は前の行の状態で決まる。"""
    orig=adapter._raid_gate;state={}
    def gate(hg_record):
        out=state.get('prev');state['prev']=orig(hg_record)
        return out if out is not None else dict(gated=False,trigger_time=None,deadline=240.0,reason='trigger not active')
    return patched(adapter,_raid_gate=gate)


MUTATIONS={'deadline_230':lambda:patched(adapter,RAID_STRIKER_DEADLINE_S=230.0),'deadline_250':lambda:patched(adapter,RAID_STRIKER_DEADLINE_S=250.0),
  'high_altitude_9000':lambda:patched(adapter.hr,HIGH_ALTITUDE_M=9000.0),'high_altitude_11000':lambda:patched(adapter.hr,HIGH_ALTITUDE_M=11000.0),
  'range_50km':lambda:patched(adapter.hr,HIGH_RANGE_M=50000.0),'range_70km':lambda:patched(adapter.hr,HIGH_RANGE_M=70000.0),
  'hold_everyone':_hold_everyone,'no_hold':_no_hold,'hold_11000':lambda:patched(adapter.s3,HOLD_ALTITUDE_M=11000.0),
  'always_gated':lambda:patched(adapter,_gated=lambda d:True),'no_range_rule':lambda:patched(adapter.hr,escort_limit=lambda g,a,b:float(b)),
  'late_trigger':_late_trigger}


def main():
    got=sweep()
    assert got['hold_applied']>0 and got['hold_changed']>0 and got['target_restored']>0 and got['gated_rows']>0,got
    off=flag_off_equal()
    mut={}
    for k,m in MUTATIONS.items():
        mut[k]=sweep(m);assert mut[k]=='detected',(k,mut[k])
    ref=zipfile.ZipFile(LCH_SOURCE/'LCH_candidate.zip')
    other=all(p.read_bytes()==ref.read(p.name) for p in (HERE/'helpers').glob('*.py') if p.name not in ('s1_adapter.py','s1_arm.py','hr_reference.py'))
    assert other
    save(HERE/'local_checks.json',dict(status='passed',sweep=got,flag_off_sequences=off,mutations=mut,other_helpers_equal_LCH=other,
         adapter_sha256=sha(HERE/'helpers/s1_adapter.py'),hr_reference_sha256=sha(HERE/'helpers/hr_reference.py'),test_sha256=sha(Path(__file__)),
         lch_adapter_sha256=sha(LCH_SOURCE/'helpers/s1_adapter.py'),
         not_checked='native behaviour on Kaggle; checked by the first job of the exploration (full row recomputation by lcr_verify)',posts=0))
    print('passed',got,'off',off,mut)


if __name__=='__main__':main()
