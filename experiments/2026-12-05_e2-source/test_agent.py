"""E2 adapterを、EV1 adapter（EV1 sourceの実bytes＝EVLの候補ZIPと同一、EV1の検査 local_checks.json 合格）に対して照合する。native互換性は別途Kaggle。
stubの世界（自チーム座標の配置・航跡・自機MWS）は EV1 の検査（experiments/2026-12-05_ev1-source/test_agent.py）のものをそのまま使い、30km前後の相手護衛の航跡を足す。
(1) 旗の組ごとの一致：定数 ESCORT_RANGE_M が無い（None）なら、E2 adapterは EV1 adapter と返す行動・判断が完全一致（L2・E1・EVL・G2Hの旗の組、試合の時刻0秒・700秒）。
(2) E2：L2の旗＋ESCORT_RANGE_HOLD=True＋ESCORT_RANGE_M=30000.0 なら、E1の段より前を変えない EV1 adapter（L2の旗）の結果に、この検査の中で独立に書いたE2の規則
    （S1の役割がある行で、target が相手護衛の特徴〈x 105〜155km・高度10,000±500m・水平速度180〜330m/s〉を満たす航跡を指し、自機からの3次元距離が30kmを越えるなら target を0）
    を重ねたものと一致し、decision['e1'] の記録（range・escort_track・reason・limit）も期待どおり。ESCORT_RANGE_BY_ALTITUDE が true の組では E2 は使われない（S3(b)のまま）。
(3) 変異（上限29km・31km・40km、水平距離、護衛の特徴の判定を外す、突破役だけ、支援機だけ）を必ず検出する。
(4) 失敗の切り分け：判定の例外・不正な上限では、直前の行動のまま返し reason='invalid: …'（limit は None）を記録する。
出力 local_checks.json。"""
import ast,copy,difflib,itertools,math,sys,types
from pathlib import Path
EV1_SOURCE=Path(__file__).resolve().parents[1]/'2026-12-05_ev1-source'
sys.path.insert(0,str(EV1_SOURCE))
import test_agent as T          # EV1の検査の stub（ev1_test＝EV1 adapter、t1_orig＝T1 adapter を読み込む）
sys.path.remove(str(EV1_SOURCE));del sys.modules['common']
sys.path.insert(0,str(Path(__file__).resolve().parent))
from common import HERE,ROOT,save,sha
pkg=types.ModuleType('e2_test');pkg.__path__=[str(HERE/'helpers')];sys.modules['e2_test']=pkg
import e2_test.s1_adapter as adapter
import e2_test.s3_reference as s3
ev1_adapter=T.adapter
assert Path(ev1_adapter.__file__).parent==EV1_SOURCE/'helpers' and Path(adapter.__file__).parent==HERE/'helpers'

L2_FLAGS=dict(STRIKERS=1,INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,
  SUPPORT_CLOSING_DISCIPLINE=True,GUARD_STATION=True,GUARD_AFTER_S=630.0,ESCORT_RANGE_HOLD=False,STRIKER_CLOSING_DISCIPLINE=False,ESCORT_RANGE_BY_ALTITUDE=False,
  STRIKER_HOLD_ALTITUDE_M=None,GUARD_HOLD_ALTITUDE_M=None,STRIKER_THREAT_DESCENT=False,EVASION_TOWARD_NOSE=False)
ARM_SETS=dict(L2=dict(L2_FLAGS),E1=dict(L2_FLAGS,ESCORT_RANGE_HOLD=True),EVL=dict(L2_FLAGS,EVASION_TOWARD_NOSE=True),
  G2H=dict(T.G2H_FLAGS,STRIKER_THREAT_DESCENT=False,EVASION_TOWARD_NOSE=False))
LIMIT=30000.0
# 30km前後の相手護衛（自チーム座標）。配置Dの突破役F4（90km,0,高度10km）から ESC_29 29km・ESC_30 ちょうど30km・ESC_31 31km。
# ESC_HI は高度10,600m（護衛の特徴を満たさない）、ESC_SLOW は水平速度150m/s（満たさない）。
E2_TRACKS=dict(ESC_29=((119000.,0.,-10000.),(0.,250.,0.)),ESC_30=((120000.,0.,-10000.),(0.,-250.,0.)),ESC_31=((121000.,0.,-10000.),(0.,250.,0.)),
  ESC_HI=((122000.,5000.,-10600.),(0.,250.,0.)),ESC_SLOW=((118000.,-5000.,-10000.),(150.,0.,0.)))
T.TRACKS.update(E2_TRACKS)
T.SCENES.update({26:('ESC_30','ESC_31','ESC_29'),27:('FA','ESC_31','ESC','ESC_NEAR'),28:('ESC_HI','ESC_SLOW','ESC_40','ESC_FAR'),29:('IN_NEAR','ESC','ESC_30')})
assert all(T.TRACKS[k][0]!=pos for L in T.LAYOUTS.values() for pos in L.values() for k in E2_TRACKS)
SCENES=(3,8,11,12,13,26,27,28,29)
LAYOUTS=('A','B','D','E')


def set_flags(mod,flags,limit=None):
    for k,v in flags.items():setattr(mod,k,v)
    if mod is adapter:mod.ESCORT_RANGE_M=limit


def escort_like(p,v):
    """独立の期待値：相手護衛の特徴（s1_reference.is_escort_track の説明の数値を、この検査の中で書き直したもの）"""
    return 105000.<=p[0]<=155000. and 9500.<=-p[2]<=10500. and 180.<=math.hypot(v[0],v[1])<=330.


def own_position(layout,own):
    """stub の自機の位置（T.ALT['v'] が与えられていれば高度だけ置き換える。stub の run と同じ）"""
    o=T.LAYOUTS[layout][own]
    return o if T.ALT['v'] is None else (o[0],o[1],-T.ALT['v'])


def indep_e2(own,scene,target,strikers,limit=LIMIT,horizontal=False,check_escort=True,who=None):
    """独立の期待値：target を0にするか。who='striker'/'support' は変異（片方だけに当てる）"""
    if strikers is None or target==0 or target>min(len(T.SCENES[scene]),5):return False
    if who is not None and (own in strikers)!=(who=='striker'):return False
    p,v=T.TRACKS[T.SCENES[scene][target-1]]
    if check_escort and not escort_like(p,v):return False
    o=own_position(T.LAYOUT['name'],own)
    d=math.hypot(p[0]-o[0],p[1]-o[1]) if horizontal else math.dist(p,o)
    return d>limit


def run_pair(own,scene,mws,t,action,yaw,flags_base,flags_e2,limit):
    set_flags(ev1_adapter,flags_base);set_flags(adapter,flags_e2,limit)
    base_r,base_d,_=T.run(ev1_adapter,own,scene,mws,t,action,yaw)
    got_r,got_d,_=T.run(adapter,own,scene,mws,t,action,yaw)
    return base_r,base_d,got_r,got_d


def flag_equalities():
    n=0
    for arm,flags in ARM_SETS.items():
        for layout,own,mws,scene,t in itertools.product(('A','D'),('F1','F3','F4'),('none','ahead_left10'),(0,3,11,26,27),(0.,700.)):
            T.LAYOUT['name']=layout;T.ALT['v']=None;T.AMMO['v']=4;T.AMMO['zero']=None
            for target in range(len(T.SCENES[scene])+1):
                action=dict(turn=(0,5,10)[n%3],pitch=4,target=target,shotInterval=3,shotThreshold=2)
                base_r,base_d,got_r,got_d=run_pair(own,scene,mws,t,action,(.7,-2.5)[n%2],flags,flags,None)
                assert got_r==base_r and got_d==base_d,(arm,layout,own,mws,scene,t,target)
                n+=1
    # S3(b)の組では、上限の定数があっても S3(b)（高度で決まる上限）が使われる
    flags=ARM_SETS['G2H']
    for layout,own,scene in itertools.product(('A','D'),('F1','F4'),(11,26,27)):
        T.LAYOUT['name']=layout
        for target in range(len(T.SCENES[scene])+1):
            action=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
            base_r,base_d,got_r,got_d=run_pair(own,scene,'none',700.,action,.7,flags,flags,LIMIT)
            assert got_r==base_r and got_d==base_d,('S3(b) precedence',layout,own,scene,target)
            n+=1
    return n


def sweep(mutate=None):
    """(2)。mutate は変異の名前（変異した adapter の出力が独立の期待値と食い違えば 'detected'）"""
    c=dict(cases=0,applied=0,striker_applied=0,support_applied=0,kept_within=0,escort_rows=0,band_30_40=0,mws_rows=0,by_reason={})
    flags_e2=dict(L2_FLAGS,ESCORT_RANGE_HOLD=True)
    # 自機の高度：既定（配置の高度10km）と2,000m（相手護衛の航跡との高度差8km。3次元距離と水平距離が違う）
    for layout,own,mws,scene,t,yaw,alt in itertools.product(LAYOUTS,('F1','F2','F3','F4'),('none','ahead_left10','right90'),SCENES,(0.,700.),(.7,-2.5),(None,2000.)):
        T.LAYOUT['name']=layout;T.ALT['v']=alt;T.AMMO['v']=4;T.AMMO['zero']=None
        for target in range(len(T.SCENES[scene])+1):
            action=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
            base_r,base_d,got_r,got_d=run_pair(own,scene,mws,t,action,yaw,L2_FLAGS,flags_e2,LIMIT)
            strikers=base_d.get('strikers');k=base_r['target']
            hold=indep_e2(own,scene,k,strikers)
            want=dict(base_r)
            if hold:want['target']=0
            if mutate is not None:
                if got_r!=want:
                    T.ALT['v']=None;return 'detected'
                continue
            key=(layout,own,mws,scene,t,yaw,alt,target)
            assert got_r==want,(key,got_r,want,got_d.get('e1'))
            r=got_d['e1'];assert r['nn_target']==k and r['applied']==hold and r['applied_target']==(0 if hold else k) and r['limit']==LIMIT,(key,r)
            assert {x:y for x,y in got_d.items() if x!='e1'}=={x:y for x,y in base_d.items()},key   # E2の前の段は変えない（E1の段は target だけ）
            if strikers is not None and 1<=k<=len(T.SCENES[scene]):
                p,v=T.TRACKS[T.SCENES[scene][k-1]];esc=escort_like(p,v)
                assert r['escort_track']==esc,(key,r)
                if esc:
                    d=math.dist(p,own_position(layout,own));assert abs(r['range']-d)<=1e-9*d,(key,r,d)
                    c['escort_rows']+=1;c['band_30_40']+=30000.<d<=40000.;c['kept_within']+=not hold
                    assert r['reason']==('hold fire on a distant escort track' if hold else 'escort within range'),(key,r)
            if hold:
                c['applied']+=1;c['striker_applied']+=own in strikers;c['support_applied']+=own not in strikers
            c['by_reason'][r['reason']]=c['by_reason'].get(r['reason'],0)+1
            c['mws_rows']+=mws!='none';c['cases']+=1
    T.ALT['v']=None
    if mutate is not None:return 'not detected'
    assert c['applied']>0 and c['band_30_40']>0 and c['kept_within']>0 and c['striker_applied']>0 and c['support_applied']>0,c
    return c


def mutants():
    """(3)。判定の関数か E1 の段を包んで変えた adapter が、独立の期待値と食い違うこと"""
    out={};orig=s3.decide_escort
    def wrap(limit=None,horizontal=False,no_escort_check=False):
        def f(nn_target,strikers,own_p,enemies,max_enemy,is_escort_track,limit_m):
            if limit is not None:limit_m=limit
            if horizontal and 1<=nn_target<=len(enemies):own_p=(own_p[0],own_p[1],enemies[nn_target-1][0][2])
            if no_escort_check:is_escort_track=lambda p,v:True
            return orig(nn_target,strikers,own_p,enemies,max_enemy,is_escort_track,limit_m)
        return f
    cases={'limit 29 km':dict(limit=29000.),'limit 31 km':dict(limit=31000.),'limit 40 km (E1)':dict(limit=40000.),
           'horizontal distance':dict(horizontal=True),'escort test removed':dict(no_escort_check=True)}
    for name,kw in cases.items():
        adapter.s3.decide_escort=wrap(**kw)
        try:out[name]=sweep(mutate=name)
        finally:adapter.s3.decide_escort=orig
    # 突破役だけ／支援機だけに当てる：E1の段を包み、当てた行のうち片方の役割の行を元の target に戻す
    orig_range=adapter._escort_range
    for name,who in (('strikers only','striker'),('supports only','support')):
        def g(agent,snapshot,decision,action,who=who):
            res,rec=orig_range(agent,snapshot,decision,action)
            strikers=decision.get('strikers') or []
            if rec['applied'] and ((snapshot[1] in strikers)!=(who=='striker')):
                return action,dict(rec,applied=False,applied_target=rec['nn_target'])
            return res,rec
        adapter._escort_range=g
        try:out[name]=sweep(mutate=name)
        finally:adapter._escort_range=orig_range
    assert all(v=='detected' for v in out.values()),out
    return out


def isolation():
    flags_e2=dict(L2_FLAGS,ESCORT_RANGE_HOLD=True);T.LAYOUT['name']='D';T.ALT['v']=None;T.AMMO['v']=4;T.AMMO['zero']=None
    action=dict(turn=5,pitch=4,target=2,shotInterval=3,shotThreshold=2)   # 場面26の2番＝ESC_31（F4から31km、当たる）
    base_r,base_d,got_r,got_d=run_pair('F4',26,'none',0.,action,.7,L2_FLAGS,flags_e2,LIMIT)
    assert got_d['e1']['applied'] and got_r['target']==0 and base_r['target']==2,(got_r,got_d['e1'])
    orig=s3.decide_escort
    def boom(*a):raise ValueError('e2 failure')
    adapter.s3.decide_escort=boom
    try:
        base_r,base_d,got_r,got_d=run_pair('F4',26,'none',0.,action,.7,L2_FLAGS,flags_e2,LIMIT)
    finally:adapter.s3.decide_escort=orig
    assert got_r==base_r and got_d['e1']['reason']=='invalid: e2 failure' and got_d['e1']['limit'] is None and not got_d['e1']['applied'],got_d['e1']
    for bad in (0.,-1.,math.inf,math.nan,True,'30000'):
        base_r,base_d,got_r,got_d=run_pair('F4',26,'none',0.,action,.7,L2_FLAGS,flags_e2,bad)
        assert got_r==base_r and str(got_d['e1']['reason']).startswith('invalid') and got_d['e1']['limit'] is None,(bad,got_d['e1'])
    return True


def main():
    eq=flag_equalities()
    res=sweep()
    mut=mutants()
    iso=isolation()
    old=(EV1_SOURCE/'helpers/s1_adapter.py').read_text().splitlines();new=(HERE/'helpers/s1_adapter.py').read_text().splitlines()
    removed=[l for l in difflib.ndiff(old,new) if l.startswith('- ')]
    assert removed==['- false（またはs1_armに定数が無い）ならT1のadapter（旗の値ごと）と同じ行動・判断を返す。"""'],removed
    same=sorted(p.name for p in (HERE/'helpers').glob('*.py') if p.name!='s1_adapter.py')
    for f in same:assert sha(HERE/'helpers'/f)==sha(EV1_SOURCE/'helpers'/f),f
    text=(HERE/'helpers/s1_adapter.py').read_text();assert '.truth' not in text and 'isSame' not in text
    checks=dict(status='passed',flag_equalities=eq,sweep=res,mutants=mut,failure_isolation_checked=iso,limit_m=LIMIT,helpers_bytes_equal_EV1=same,
                adapter_lines_removed_from_EV1=removed,native_compatibility_claimed=False,performance_claimed=False,
                files_sha256={n:sha(HERE/n) for n in ('package.py','test_agent.py','E2L_candidate.zip','E2V_candidate.zip','helpers/s1_adapter.py')})
    save(HERE/'local_checks.json',checks);print({k:v for k,v in checks.items() if k!='files_sha256'})


if __name__=='__main__':main()
