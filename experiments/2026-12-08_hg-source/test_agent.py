"""HG adapter の手元検査。native互換性は別途Kaggle。stubの世界は PD の検査（experiments/2026-12-06_pd-source/test_agent.py、その中の EV1 の検査の stub）を
そのまま読み込み、1つの Agent に行を時間順に流す（引き金は機体〈Agent〉ごとの状態なので、行の並びで検査する）。
(1) 旗 RAID_GUARD=True（L2 の旗）：各行の行動・判断が、次の独立の期待値と一致する。
    - 引き金：この検査の中で独立に書いた規則（相手護衛でない高度10,500m以上・3次元の速さ400m/s以上の航跡を見た最初の時刻と、同じ行に高度6,000m未満の
      航跡が2つ以上あった最初の時刻が、両方そろった行の時刻が300秒以下なら、その行から働く。値が有限でない航跡は数えない）。
    - 働いていない行：RC の adapter（RCLの候補ZIPと同一bytes。L2 の旗では L2 の提出ZIPと同じ行動：rc-source の test_l2_base）に L2 の旗を置いたもの。
    - 働いている行：同じ RC の adapter に、L1 を開始から評価する旗（GUARD_AFTER_S なし）と G2H（GUARD_HOLD_ALTITUDE_M=12,000m）を置いたもの。
      ただし decision['l2'] は L2 と同じ（switch_time 630、t≥630）。
    - どちらの行も decision['hg'] は独立の引き金の値（reason 'evaluated'）。
(2) 旗 off：RC の adapter と、行動・判断が完全一致（hg の記録も付かない）。L2・RCL・PDL・E2L・G2H の旗の組。
(3) L2 の提出ZIPの adapter（bytes は ZIP から読む）との照合：旗 off なら全行一致、旗 on なら引き金が働かない行（働く前の行を含む）は一致。
(4) 変異（高度 10,000m・11,000m、速さ 350・450m/s、低い 5,000m・7,000m、低い数 1・3、期限 250・350秒、護衛も数える、2次元の速さ、
    引き金を覚えない、L1 を早めない、高度保持をしない、保持高度 11,000m、守り役以外にも保持）を必ず検出する。
(5) 失敗の切り分け：引き金の評価の例外では状態を進めず invalid を記録し、行動はその前の状態のまま決まる。
出力 local_checks.json。"""
import copy,importlib.util,itertools,math,sys,types,zipfile
from pathlib import Path
HERE0=Path(__file__).resolve().parent
PD_SOURCE=HERE0.parent/'2026-12-06_pd-source'
RC_SOURCE=HERE0.parent/'2026-12-06_rc-source'
sys.path.insert(0,str(PD_SOURCE))
_spec=importlib.util.spec_from_file_location('pd_test_agent',PD_SOURCE/'test_agent.py');E=importlib.util.module_from_spec(_spec);sys.modules['pd_test_agent']=E;_spec.loader.exec_module(E)
sys.path.remove(str(PD_SOURCE));del sys.modules['common']
sys.path.insert(0,str(HERE0))
from common import HERE,ROOT,save,sha
assert HERE==HERE0
T=E.T
for _name,_path in (('rc_base',RC_SOURCE/'helpers'),('hg_test',HERE/'helpers')):
    _pkg=types.ModuleType(_name);_pkg.__path__=[str(_path)];sys.modules[_name]=_pkg
import rc_base.s1_adapter as base_adapter
import hg_test.s1_adapter as adapter
import hg_test.hg_reference as hgref
import hg_test.g2_reference as hg_g2
assert Path(adapter.__file__).parent==HERE/'helpers' and Path(base_adapter.__file__).parent==RC_SOURCE/'helpers'
assert zipfile.ZipFile(RC_SOURCE/'RCL_candidate.zip').read('s1_adapter.py')==(RC_SOURCE/'helpers/s1_adapter.py').read_bytes()
L2_ZIP=ROOT/'submissions/learnerr0_l2_v120_20261128_experimental.zip'
PKG=HERE/'_l2_orig_pkg'   # L2のZIPの判断モジュールだけを取り出す一時dir（Git対象外、終わったら消す）

L2_FLAGS=dict(E.L2_FLAGS,POST_LAUNCH_DRAG=False,SHOT_RANGE_CAP=False)
L2_ONLY=dict(STRIKERS=1,INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,
  SUPPORT_CLOSING_DISCIPLINE=True,GUARD_STATION=True,GUARD_AFTER_S=630.0)
ACTIVE_FLAGS=dict(L2_FLAGS,GUARD_AFTER_S=None,GUARD_HOLD_ALTITUDE_M=12000.0)
OFF_SETS=dict(L2=dict(L2_FLAGS),RCL=dict(L2_FLAGS,SHOT_RANGE_CAP=True),PDL=dict(L2_FLAGS,POST_LAUNCH_DRAG=True),
  E2L=dict(L2_FLAGS,ESCORT_RANGE_HOLD=True,ESCORT_RANGE_M=30000.0),G2H=dict(L2_FLAGS,GUARD_HOLD_ALTITUDE_M=12000.0))

# 航跡（自チーム座標）。HF_3D は水平300m/s・上昇270m/s（3次元403.6m/s）。ESC_HF は相手護衛の特徴（x 105〜155km・高度10,000±500m・水平180〜330m/s）を
# 満たしつつ高度10,500m・3次元403.6m/s（護衛を数える変異で引き金が立つ）。境界：HF_EDGE（10,500m・400m/s ちょうど、数える）、
# HF_LOWALT（10,499m）、HF_SLOW（399.9m/s）、L_EDGE（5,999.9m、数える）、L_6000（6,000m ちょうど、数えない）。
TR=dict(HF=((90000.,10000.,-12000.),(-450.,0.,0.)),HF_EDGE=((95000.,0.,-10500.),(-400.,0.,0.)),HF_LOWALT=((95000.,5000.,-10499.),(-500.,0.,0.)),
  HF_SLOW=((95000.,-5000.,-12000.),(-399.9,0.,0.)),HF_3D=((96000.,0.,-11000.),(-300.,0.,-270.)),ESC_HF=((120000.,0.,-10500.),(0.,300.,-270.)),
  HF_MID=((97000.,2000.,-10800.),(-420.,0.,0.)),HF_380=((98000.,0.,-12500.),(-380.,0.,0.)),
  L_A=((60000.,10000.,-2000.),(-250.,0.,0.)),L_B=((65000.,-10000.,-2500.),(-250.,0.,0.)),L_C=((58000.,-4000.,-3000.),(-200.,50.,0.)),
  L_EDGE=((62000.,3000.,-5999.9),(-250.,0.,0.)),L_6000=((63000.,-3000.,-6000.),(-250.,0.,0.)),L_6500=((64000.,7000.,-6500.),(-250.,0.,0.)),
  L_5500=((66000.,-7000.,-5500.),(-250.,0.,0.)),L_NAN=((61000.,0.,-2000.),(math.nan,0.,0.)))
F=float
TIMELINES={
  'trig180':[(F(0),()),(F(150),('HF',)),(F(180),('L_A','L_B')),(F(181),()),(F(400),('HF',)),(F(629),()),(F(630),()),(F(700),('L_A',))],
  'same300':[(F(0),()),(F(299),('HF',)),(F(300),('HF','L_A','L_B')),(F(301),()),(F(640),())],
  'at300':[(F(0),('L_A','L_B')),(F(300),('HF_MID',)),(F(301),()),(F(650),())],
  'late':[(F(0),()),(F(100),('HF',)),(F(300.5),('L_A','L_B')),(F(500),('HF','L_A','L_B')),(F(640),())],
  'lowfirst':[(F(0),('L_A','L_B')),(F(200),()),(F(299),('HF_3D',)),(F(450),()),(F(631),('L_C',))],
  'split':[(F(0),('L_A',)),(F(100),('L_B',)),(F(150),('HF',)),(F(200),('L_A','L_6000')),(F(250),('L_EDGE','L_6000','HF_LOWALT')),(F(640),())],
  'edges':[(F(0),('HF_EDGE',)),(F(10),('L_EDGE','L_A')),(F(20),()),(F(700),())],
  'not_high':[(F(0),('HF_LOWALT','HF_SLOW','ESC_HF')),(F(50),('L_A','L_B','HF_SLOW')),(F(100),('ESC_HF','L_A','L_B')),(F(200),('HF_380','L_B','L_C')),(F(640),())],
  'nan':[(F(0),('L_NAN','L_A','HF')),(F(50),('L_NAN','L_A','L_B')),(F(60),()),(F(640),())],
  'equal_t':[(F(0),()),(F(100),('HF',)),(F(100),('L_A','L_B')),(F(101),()),(F(660),())],
  'band':[(F(0),('HF_MID','L_6500','L_5500')),(F(240),('HF','L_5500','L_C')),(F(260),()),(F(700),())],
  'none':[(F(0),()),(F(200),('L_A',)),(F(400),()),(F(630),()),(F(700),())]}
ACTIONS=(dict(turn=5,pitch=4,target=0,shotInterval=2,shotThreshold=3),dict(turn=0,pitch=8,target=1,shotInterval=1,shotThreshold=5))
LAYOUTS=('A','B','C','D','E','F')


def indep_escort(p,v):
    """公開ルールの相手護衛の特徴（S1設計の値）を、この検査の中で独立に書いたもの。"""
    return 105000.<=p[0]<=155000. and abs(-p[2]-10000.)<=500. and 180.<=math.hypot(v[0],v[1])<=330.


def indep_trigger(tl,skip=()):
    """独立の期待値：各行の decision['hg']。skip の行は評価に失敗した行（状態を進めず、high・low は None）。"""
    high_t=low_t=trig=None;out=[]
    for i,(t,keys) in enumerate(tl):
        if i in skip:
            out.append(dict(active=trig is not None,trigger_time=trig,high_time=high_t,low_time=low_t,high=None,low=None));continue
        hi=lo=0
        for k in keys:
            p,v=TR[k]
            if not all(math.isfinite(x) for x in (*p,*v)) or indep_escort(p,v):continue
            if -p[2]>=10500. and math.sqrt(v[0]**2+v[1]**2+v[2]**2)>=400.:hi+=1
            elif -p[2]<6000.:lo+=1
        if trig is None:
            if high_t is None and hi>=1:high_t=t
            if low_t is None and lo>=2:low_t=t
            if high_t is not None and low_t is not None and t<=300.:trig=t
        out.append(dict(active=trig is not None,trigger_time=trig,high_time=high_t,low_time=low_t,high=hi,low=lo))
    return out


def set_flags(mod,flags,raid=None):
    for k,v in flags.items():setattr(mod,k,v)
    if raid is not None:mod.RAID_GUARD=raid


def run_seq(mod,own,tl,mws,yaw,angle,layout,action,per_row=None):
    """1つの Agent に行を時間順に流す。per_row(i) は行の前に旗を置く。"""
    a,name,raw=E.world(own,0,mws,yaw,angle,layout)
    outs=[]
    for i,(t,keys) in enumerate(tl):
        if per_row:per_row(i)
        T.CLOCK['t']=t
        a.lastTrackInfo=[T.Track(tuple(E.rot(TR[k][0],angle)),tuple(E.rot(TR[k][1],angle)),ident=k) for k in keys]
        r=mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
        outs.append((dict(r),copy.deepcopy(a._s1_last_decision)))
    return outs


def expected(own,tl,mws,yaw,angle,layout,action,trig):
    def per_row(i):set_flags(base_adapter,ACTIVE_FLAGS if trig[i]['active'] else L2_FLAGS)
    outs=run_seq(base_adapter,own,tl,mws,yaw,angle,layout,action,per_row)
    want=[]
    for (r,d),(t,_),h in zip(outs,tl,trig):
        d=dict(d);d['l2']=dict(switch_time=630.0,active=t>=630.)
        d['hg']=dict(h,reason='evaluated') if h['high'] is not None else d.get('hg')
        want.append((r,d))
    return want


def cases():
    for name,layout,own,mws,(yaw,angle),action in itertools.product(TIMELINES,LAYOUTS,('F1','F2','F3','F4'),('none','ahead_left10'),E.GEOMS,ACTIONS):
        yield name,layout,own,mws,yaw,angle,action


def sweep(mutate=False,limit=None):
    c=dict(sequences=0,rows=0,active_rows=0,early_l1_rows=0,early_turn_changed=0,hold_applied=0,hold_changed=0,triggered_sequences=0,inactive_rows=0)
    for n,(name,layout,own,mws,yaw,angle,action) in enumerate(cases()):
        if limit is not None and n>=limit:break
        tl=TIMELINES[name];trig=indep_trigger(tl)
        set_flags(adapter,L2_FLAGS,True)
        got=run_seq(adapter,own,tl,mws,yaw,angle,layout,action)
        want=expected(own,tl,mws,yaw,angle,layout,action,trig)
        for i,((gr,gd),(wr,wd),(t,_)) in enumerate(zip(got,want,tl)):
            wd=dict(wd,hg=dict(trig[i],reason='evaluated'))
            if trig[i]['active']:
                pass
            else:
                assert 'g2' not in wd
            if mutate:
                if gr!=wr or gd!=wd:return 'detected'
                continue
            key=(name,layout,own,mws,yaw,angle,action['turn'],i)
            assert gr==wr,(key,gr,wr)
            assert gd==wd,(key,{k:(gd.get(k),wd.get(k)) for k in set(gd)|set(wd) if gd.get(k)!=wd.get(k)})
            c['rows']+=1
            if trig[i]['active']:
                c['active_rows']+=1
                if t<630.:
                    c['early_l1_rows']+=gd['l1']['reason']!='before the switch time'
                    c['early_turn_changed']+=bool(gd['l1']['applied'])
                c['hold_applied']+=bool(gd['g2']['applied']);c['hold_changed']+=gd['g2']['applied_pitch']!=gd['g2']['nn_pitch']
            else:
                c['inactive_rows']+=1
                assert 'g2' not in gd and (t>=630. or gd['l1']['reason']=='before the switch time'),key
        c['sequences']+=1;c['triggered_sequences']+=trig[-1]['active']
    return 'not detected' if mutate else c


def flag_off_equal():
    """旗 RAID_GUARD=False なら RC の adapter と、返す行動・判断が完全一致（hg の記録も付かない）。"""
    n=0
    for base,flags in OFF_SETS.items():
        set_flags(adapter,flags,False);set_flags(base_adapter,flags)
        for name,layout,own,mws in itertools.product(TIMELINES,('A','D','F'),('F1','F2','F3','F4'),('none','ahead_left10')):
            yaw,angle=E.GEOMS[n%3];action=ACTIONS[n%2]
            a=run_seq(adapter,own,TIMELINES[name],mws,yaw,angle,layout,action);b=run_seq(base_adapter,own,TIMELINES[name],mws,yaw,angle,layout,action)
            assert a==b and all('hg' not in d for _,d in a),(base,name,layout,own,mws);n+=1
    return n


def load_l2():
    if PKG.exists():
        for p in PKG.iterdir():p.unlink()
    else:PKG.mkdir()
    z=zipfile.ZipFile(L2_ZIP)
    names=[n for n in z.namelist() if n=='s1_adapter.py' or n=='s1_arm.py' or n.endswith('_reference.py')]
    for n in names:(PKG/n).write_bytes(z.read(n))
    pkg=types.ModuleType('l2_orig');pkg.__path__=[str(PKG)];sys.modules['l2_orig']=pkg
    import l2_orig.s1_adapter as l2_adapter
    return l2_adapter


def l2_zip_equal(l2_adapter):
    """L2 の提出ZIPの adapter（L2 の旗）との照合。旗 off は全行一致、旗 on は引き金が働かない行（働く前の行を含む）は一致し、hg の記録だけが増える。"""
    set_flags(l2_adapter,L2_ONLY)
    c=dict(off_rows=0,on_inactive_rows=0,on_active_rows=0)
    for name,layout,own,mws,(yaw,angle),action in itertools.product(TIMELINES,LAYOUTS,('F1','F2','F3','F4'),('none','ahead_left10'),E.GEOMS,ACTIONS):
        tl=TIMELINES[name];trig=indep_trigger(tl)
        ref=run_seq(l2_adapter,own,tl,mws,yaw,angle,layout,action)
        set_flags(adapter,L2_FLAGS,False)
        off=run_seq(adapter,own,tl,mws,yaw,angle,layout,action)
        assert off==ref,(name,layout,own);c['off_rows']+=len(tl)
        set_flags(adapter,L2_FLAGS,True)
        on=run_seq(adapter,own,tl,mws,yaw,angle,layout,action)
        for i,((r,d),(rr,rd)) in enumerate(zip(on,ref)):
            if trig[i]['active']:c['on_active_rows']+=1;continue
            assert r==rr and {k:v for k,v in d.items() if k!='hg'}==rd and d['hg']['active'] is False,(name,layout,own,i)
            c['on_inactive_rows']+=1
    for p in PKG.iterdir():p.unlink()
    PKG.rmdir()
    return c


class Mut:
    """変異の差し込みと戻し。"""
    def __init__(self):self.undo=[]
    def attr(self,obj,name,value):self.undo.append((obj,name,getattr(obj,name)));setattr(obj,name,value)
    def restore(self):
        for obj,name,value in reversed(self.undo):setattr(obj,name,value)
        self.undo=[]


def mutations():
    hg=adapter.hg;orig_step=hg.step;orig_station=adapter._guard_station;orig_hold=adapter._raid_hold;orig_counts=hg.counts
    def no_latch(state,t,enemies,is_escort):
        new,rec=orig_step(state,t,enemies,is_escort)
        both=rec['high']>=1 and rec['low']>=2 and t<=300.
        return new,dict(rec,active=both,trigger_time=t if both else None)
    def no_early(agent,snapshot,decision,action,my_motion):
        d=dict(decision);d.pop('hg',None);r=orig_station(agent,snapshot,d,action,my_motion)
        return r
    def no_hold(agent,snapshot,decision,action):
        result,rec=orig_hold(agent,snapshot,decision,action);return action,dict(rec,applied=False,applied_pitch=rec['nn_pitch'])
    def any_hold(agent,snapshot,decision,action):
        d=dict(decision);d['l1']=dict(d['l1'],guard=snapshot[1]) if d.get('l1') else d.get('l1');return orig_hold(agent,snapshot,d,action)
    def speed2d(enemies,is_escort):
        return orig_counts([(p,(v[0],v[1],0.)) for p,v in enemies],is_escort)
    out={}
    for name,setup in (('high_10000',lambda m:m.attr(hg,'HIGH_ALTITUDE_M',10000.)),('high_11000',lambda m:m.attr(hg,'HIGH_ALTITUDE_M',11000.)),
                       ('speed_350',lambda m:m.attr(hg,'HIGH_SPEED_MPS',350.)),('speed_450',lambda m:m.attr(hg,'HIGH_SPEED_MPS',450.)),
                       ('low_5000',lambda m:m.attr(hg,'LOW_ALTITUDE_M',5000.)),('low_7000',lambda m:m.attr(hg,'LOW_ALTITUDE_M',7000.)),
                       ('low_count_1',lambda m:m.attr(hg,'LOW_COUNT',1)),('low_count_3',lambda m:m.attr(hg,'LOW_COUNT',3)),
                       ('deadline_250',lambda m:m.attr(hg,'DEADLINE_S',250.)),('deadline_350',lambda m:m.attr(hg,'DEADLINE_S',350.)),
                       ('count_escort',lambda m:m.attr(hg,'counts',lambda enemies,is_escort:orig_counts(enemies,lambda p,v:False))),('speed_2d',lambda m:m.attr(hg,'counts',speed2d)),
                       ('no_latch',lambda m:m.attr(hg,'step',no_latch)),('no_early_l1',lambda m:m.attr(adapter,'_guard_station',no_early)),
                       ('no_hold',lambda m:m.attr(adapter,'_raid_hold',no_hold)),('hold_11000',lambda m:m.attr(hg_g2,'HOLD_ALTITUDE_M',11000.)),
                       ('hold_every_support',lambda m:m.attr(adapter,'_raid_hold',any_hold))):
        m=Mut();setup(m)
        try:out[name]=sweep(mutate=True)
        except (AssertionError,ValueError,TypeError,KeyError) as e:out[name]='detected_by_exception: '+type(e).__name__   # 例外で止まるのも検出（区別して残す）
        finally:m.restore()
        assert hg.step is orig_step and adapter._guard_station is orig_station and adapter._raid_hold is orig_hold and hg.counts is orig_counts
        assert hg_g2.HOLD_ALTITUDE_M==12000.0 and hg.HIGH_ALTITUDE_M==10500.0 and hg.LOW_COUNT==2
    return out


def failure_isolation():
    """引き金の評価の例外：その行は状態を進めず invalid を記録し、行動はその前の状態で決まる（その行の航跡は数えない）。"""
    hg=adapter.hg;orig_step=hg.step;n=0
    for name,fail_row in (('trig180',2),('trig180',1),('lowfirst',2),('same300',2),('equal_t',2),('trig180',4)):
        tl=TIMELINES[name];trig=indep_trigger(tl,skip=(fail_row,))
        for layout,own in itertools.product(('A','D'),('F1','F2','F3','F4')):
            yaw,angle=E.GEOMS[0];action=ACTIONS[0];calls=[0]
            def failing(state,t,enemies,is_escort):
                calls[0]+=1
                if calls[0]==fail_row+1:raise ValueError('injected failure')
                return orig_step(state,t,enemies,is_escort)
            set_flags(adapter,L2_FLAGS,True);hg.step=failing
            try:got=run_seq(adapter,own,tl,'none',yaw,angle,layout,action)
            finally:hg.step=orig_step
            want=expected(own,tl,'none',yaw,angle,layout,action,trig)
            for i,((gr,gd),(wr,wd)) in enumerate(zip(got,want)):
                if i==fail_row:
                    h=gd['hg'];assert h['reason']=='invalid: injected failure' and h['high'] is None and h['low'] is None,(name,i,h)
                    assert {k:h[k] for k in ('active','trigger_time','high_time','low_time')}=={k:trig[i][k] for k in ('active','trigger_time','high_time','low_time')},(name,i,h)
                    wd=dict(wd,hg=h)
                else:wd=dict(wd,hg=dict(trig[i],reason='evaluated'))
                assert gr==wr and gd==wd,(name,fail_row,layout,own,i)
                n+=1
    return n


def zip_check():
    z=zipfile.ZipFile(HERE/'HGL_candidate.zip')
    assert z.read('s1_adapter.py')==(HERE/'helpers/s1_adapter.py').read_bytes() and z.read('hg_reference.py')==(HERE/'helpers/hg_reference.py').read_bytes()
    l2=zipfile.ZipFile(L2_ZIP)
    assert z.read('R8ContestPyAgentSample01.py')==l2.read('R8ContestPyAgentSample01.py') and z.read('model.pth')==l2.read('model.pth')
    import ast
    flags={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(z.read('s1_arm.py').decode()).body if isinstance(n,ast.Assign)}
    assert flags==dict(L2_ONLY,RAID_GUARD=True),flags
    return dict(zip_sha256=sha(HERE/'HGL_candidate.zip'),flags=flags)


def main():
    res=dict(sweep=sweep())
    c=res['sweep'];assert c['active_rows']>0 and c['inactive_rows']>0 and c['early_turn_changed']>0 and c['hold_changed']>0 and c['early_l1_rows']>0,c
    res['flag_off_equal_sequences']=flag_off_equal()
    res['l2_zip']=l2_zip_equal(load_l2())
    res['failure_isolation_rows']=failure_isolation()
    res['mutations']=mutations()
    assert all(v.startswith('detected') for v in res['mutations'].values()),res['mutations']
    res['candidate_zip']=zip_check()
    res.update(status='passed',adapter_sha256=sha(HERE/'helpers/s1_adapter.py'),hg_reference_sha256=sha(HERE/'helpers/hg_reference.py'),
               test_sha256=sha(Path(__file__)),rc_adapter_sha256=sha(RC_SOURCE/'helpers/s1_adapter.py'),posts=0,native_verified=False)
    save(HERE/'local_checks.json',res)
    print({k:v for k,v in res.items() if k not in ('mutations',)})
    print(res['mutations'])


if __name__=='__main__':main()
