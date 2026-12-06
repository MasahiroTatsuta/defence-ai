"""LC（L2＋探索を通った因子の組み合わせ、experiments/2026-12-06_lc-design）の adapter の手元検査。native互換性は別途Kaggle。新しい対戦0、POST0。
stubの世界は RC の検査（experiments/2026-12-06_rc-source/test_agent.py、その中の PD・EV1 の検査の stub）をそのまま読み込み、
E2 の検査（experiments/2026-12-05_e2-source/test_agent.py）の30km前後の相手護衛の航跡を同じ値で足す。
(1) 組み合わせの総当たり：4つの因子（E2・EVF・PD・RC）の部分集合16通りのそれぞれで、LC の adapter（helpers/s1_adapter.py、RCLの候補ZIPと同一bytes）に
    L2 の旗＋その部分集合の旗を置くと、deploy（apply_turn）の行動・判断が、L2 の提出ZIPの adapter（bytes は ZIP から読む）の結果に、
    各因子の独立に書いた規則を adapter の段の順に重ねたものと一致する。
    - 段の順：E2（target、Q1 の後）→ PD（turn、L1/L2 の後）→ RC（射撃閾値、最後の target で判断）→ EVF（control 用の値を残すだけ）。
    - 独立の規則：E2 はこの検査の中で書き、PD は PD の検査の indep_pd、RC は RC の検査の indep_rc を使う。
    - 判断の記録：L2 の記録はそのまま。E2（'e1'）・PD（'pd'）・RC（'rc'）の記録は選んだ因子の分だけ付き、中身も期待どおり。applied_turn は PD が当たれば PD の値。
    - EVF：選んだときだけ機体ごとに control 用の値（_evf_memory）を残し、その値も期待どおり。選ばないときは属性も作らない。
    旗を1つずつ切った組（部分集合）も同じ総当たりに入るので、「その因子を除いた組と一致」も確かめている。
(2) control（EVF）：EVF を含む部分集合では、deploy の後の control の記録と回避の向き（dstDir）が、同じ世界の {EVF} だけの組（＝LF）と一致する。
(3) 実R0の Agent の deploy（L2 の提出ZIPの bytes から ast で deploy を取り出す）：4因子すべての組で、hook に LC adapter を渡した出力と、
    hook なしに「L2 adapter＋独立の4因子」の行動を渡した出力が一致する（PD の弾・RC の RNorm を含む世界）。
(4) 変異（組み合わせでだけ起きる誤り）を必ず検出する：RC が E2 の前の target で判断する、RC が有効だと E2 が働かない、
    E2 が有効だと PD が働かない、PD の後に E2 が turn を戻す、EVF の値が PD の前の turn を残す。
出力 local_checks.json。"""
import ast,copy,importlib.util,itertools,json,math,sys,types,zipfile
from pathlib import Path
HERE0=Path(__file__).resolve().parent
RC_SOURCE=HERE0.parent/'2026-12-06_rc-source'
# RC の検査を別名で読む（その中で PD の検査と EV1 の検査の stub を読む）。LC の common より先に読む
sys.path.insert(0,str(RC_SOURCE))
_spec=importlib.util.spec_from_file_location('rc_test_agent',RC_SOURCE/'test_agent.py');R=importlib.util.module_from_spec(_spec);sys.modules['rc_test_agent']=R;_spec.loader.exec_module(R)
while str(RC_SOURCE) in sys.path:sys.path.remove(str(RC_SOURCE))
del sys.modules['common']
sys.path.insert(0,str(HERE0))
from common import HERE,ROOT,save,sha
assert HERE==HERE0
E=R.E;T=R.T
# PD2：stub の kill された弾を native と同じ形（fullName・isAlive=false・spec だけ）にする。PD2 の検査（experiments/2026-12-06_pd2-source/test_agent.py）の
# attach をそのまま PD の検査の stub（E）の中で定義し直す（E.run・deploy の検査はこの attach を使う）
PD2_TEST=HERE0.parent/'2026-12-06_pd2-source'/'test_agent.py'
_attach=next(n for n in ast.parse(PD2_TEST.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='attach')
exec(compile(ast.Module(body=[_attach],type_ignores=[]),str(PD2_TEST),'exec'),E.__dict__)
assert 'isAlive=False,spec=' in ast.get_source_segment(PD2_TEST.read_text(),_attach)
_pkg=types.ModuleType('lc_test');_pkg.__path__=[str(HERE/'helpers')];sys.modules['lc_test']=_pkg
import lc_test.s1_adapter as adapter
assert Path(adapter.__file__).parent==HERE/'helpers'
_pspec=importlib.util.spec_from_file_location('lc_package',HERE/'package.py');P=importlib.util.module_from_spec(_pspec);sys.modules['lc_package']=P;_pspec.loader.exec_module(P)

L2_ZIP=ROOT/'submissions/learnerr0_l2_v120_20261128_experimental.zip'
PKG=HERE/'_l2_orig_pkg'   # L2のZIPの判断モジュールだけを取り出す一時dir（Git対象外、終わったら消す）
FACTORS=('E2','EVF','PD','RC')
SUBSETS=[tuple(f for i,f in enumerate(FACTORS) if m>>i&1) for m in range(16)]
L2_FLAGS=dict(STRIKERS=1,INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,
  SUPPORT_CLOSING_DISCIPLINE=True,GUARD_STATION=True,GUARD_AFTER_S=630.0)
LATER_OFF=dict(ESCORT_RANGE_HOLD=False,STRIKER_CLOSING_DISCIPLINE=False,ESCORT_RANGE_BY_ALTITUDE=False,STRIKER_HOLD_ALTITUDE_M=None,GUARD_HOLD_ALTITUDE_M=None,
  STRIKER_THREAT_DESCENT=False,EVASION_TOWARD_NOSE=False,ESCORT_RANGE_M=None,EVASION_FAST=False,POST_LAUNCH_DRAG=False,SHOT_RANGE_CAP=False)
FLAG_ON=P.FLAGS
assert set(FLAG_ON)==set(FACTORS)
LIMIT=30000.0
# E2 の検査と同じ値の30km前後の相手護衛（自チーム座標）。配置Dの F4（90km,0,高度10km）から ESC_29 29km・ESC_30 ちょうど30km・ESC_31 31km。
E2_TRACKS=dict(ESC_29=((119000.,0.,-10000.),(0.,250.,0.)),ESC_30=((120000.,0.,-10000.),(0.,-250.,0.)),ESC_31=((121000.,0.,-10000.),(0.,250.,0.)),
  ESC_HI=((122000.,5000.,-10600.),(0.,250.,0.)),ESC_SLOW=((118000.,-5000.,-10000.),(150.,0.,0.)))
E2_SCENES={26:('ESC_30','ESC_31','ESC_29'),27:('FA','ESC_31','ESC','ESC_NEAR'),28:('ESC_HI','ESC_SLOW','ESC_40','ESC_FAR'),29:('IN_NEAR','ESC','ESC_30')}
for k,v in E2_TRACKS.items():assert T.TRACKS.get(k,v)==v,k
for k,v in E2_SCENES.items():assert T.SCENES.get(k,v)==v,k
T.TRACKS.update(E2_TRACKS);T.SCENES.update(E2_SCENES)
assert all(n in T.TRACKS for v in E2_SCENES.values() for n in v)
# 世界：E2（護衛の航跡と30km前後）、RC（低い・境界の高度の航跡）、PD（自機の弾、'recent'・'mixed'）、侵入航跡（P1/D2 が target を替える）、L2 の守り（630秒）
SCENES=(26,27,29,31,33,34,3)
WORLD=dict(layouts=('A','D'),owns=('F1','F2','F4'),mws=('none','ahead_left10'),times=(0.,630.),msets=('none','recent','mixed','dead_recent'),geoms=(E.GEOMS[0],E.GEOMS[2]),thresholds=(2,5))


def load_l2():
    if PKG.exists():
        for p in PKG.iterdir():p.unlink()
    else:PKG.mkdir()
    z=zipfile.ZipFile(L2_ZIP)
    names=[n for n in z.namelist() if n in ('s1_adapter.py','s1_arm.py') or n.endswith('_reference.py')]
    for n in names:(PKG/n).write_bytes(z.read(n))
    pkg=types.ModuleType('lc_l2_orig');pkg.__path__=[str(PKG)];sys.modules['lc_l2_orig']=pkg
    import lc_l2_orig.s1_adapter as l2_adapter
    for k,v in L2_FLAGS.items():setattr(l2_adapter,k,v)
    return l2_adapter,names


def set_lc(subset,mod=None):
    mod=mod or adapter
    for k,v in dict(L2_FLAGS,**LATER_OFF).items():setattr(mod,k,v)
    for f in subset:
        for k,v in FLAG_ON[f].items():setattr(mod,k,v)


def indep_e2(own,scene,layout,target,strikers):
    """独立の期待値（E2 の検査と同じ規則をこの検査の中で書いたもの）：S1 の役割がある行で、target が相手護衛の特徴を満たす航跡を指し、
    自機からの3次元距離が30kmを越えるなら target を0。戻り値は e1 の記録の期待値（boundary：距離が30kmから1e-6m以内）。"""
    keep=lambda reason,rng=None,esc=None:dict(applied=False,applied_target=target,range=rng,escort_track=esc,reason=reason,boundary=False)
    if strikers is None:return keep('no S1 roles')
    if target==0:return keep('no target')
    if target>min(len(T.SCENES[scene]),5):return keep('target outside the track list')
    p,v=R.team_track(scene,target)
    if not all(math.isfinite(x) for x in (*p,*v)):return keep('non-finite target track')
    if not R.indep_escort(p,v):return keep('not an escort track',None,False)
    rng=math.dist(p,E.own_team_position(own,layout))
    if not rng>LIMIT:return dict(keep('escort within range',rng,True),boundary=abs(rng-LIMIT)<=1e-6)
    return dict(applied=True,applied_target=0,range=rng,escort_track=True,reason='hold fire on a distant escort track',boundary=abs(rng-LIMIT)<=1e-6)


def compose(subset,base_r,base_d,ctx,e2_override=None):
    """L2 adapter の結果に、選んだ因子の独立の規則を段の順に重ねる。戻り値 (行動, 因子ごとの期待値)。
    e2_override：距離がちょうど30kmの境界で、adapter の e1 の記録（自分の距離と一致している）を採るときに使う。"""
    own,scene,layout,mws,t,yaw,angle,missiles,action=ctx
    want=dict(base_r);exp={}
    if 'E2' in subset:
        e=e2_override or indep_e2(own,scene,layout,base_r['target'],base_d.get('strikers'))
        exp['E2']=e
        if e['applied']:want['target']=0
    if 'PD' in subset:
        idx,reason,pick=E.indep_pd(own,base_d,missiles,mws!='none',yaw,angle,layout,base_r['turn'])
        exp['PD']=(idx,reason,pick)
        if idx is not None:want['turn']=idx
    if 'RC' in subset:
        idx,reason=R.indep_rc(dict(want,shotThreshold=base_r['shotThreshold']),scene)
        exp['RC']=(idx,reason)
        if idx is not None:want['shotThreshold']=idx
    if 'EVF' in subset:
        had=mws!='none'
        exp['EVF']=dict(t=float(t),mws=had,nn_turn=int(action['turn']),nn_pitch=int(action['pitch']),turn=int(want['turn']) if had else None,
                        pitch=int(want['pitch']) if had else int(action['pitch']),early_t=None)
    return want,exp


def check_case(subset,got,base,ctx,counts=None):
    """1つの入力・1つの部分集合の照合。食い違いは AssertionError。"""
    got_r,got_d,got_a,_=got;base_r,base_d,base_a,_=base
    own,scene,layout,mws,t,yaw,angle,missiles,action=ctx
    override=None
    if 'E2' in subset:
        e=indep_e2(own,scene,layout,base_r['target'],base_d.get('strikers'))
        if e['boundary']:
            r=got_d['e1']
            assert r['range'] is not None and abs(r['range']-LIMIT)<=1e-6 and r['applied']==(r['range']>LIMIT),('E2 boundary',r)
            override=dict(e,applied=r['applied'],applied_target=0 if r['applied'] else base_r['target'],
                          reason='hold fire on a distant escort track' if r['applied'] else 'escort within range')
            if counts is not None:counts['e2_boundary']+=1
    want,exp=compose(subset,base_r,base_d,ctx,override)
    assert got_r==want,('action',got_r,want)
    assert {k:v for k,v in got_d.items() if k not in ('e1','pd','rc','applied_turn')}=={k:v for k,v in base_d.items() if k!='applied_turn'},'decision differs from L2'
    for f,key in (('E2','e1'),('PD','pd'),('RC','rc')):
        assert (key in got_d)==(f in subset),('record presence',key,subset)
    if 'E2' in subset:
        r=got_d['e1'];e=exp['E2']
        assert r['applied']==e['applied'] and r['applied_target']==e['applied_target'] and r['nn_target']==base_r['target'] and r['reason']==e['reason'],('e1',r,e)
        assert r['escort_track']==e['escort_track'] and r['limit']==LIMIT and not isinstance(r['limit'],bool),('e1 escort/limit',r,e)
        assert (r['range'] is None)==(e['range'] is None) and (r['range'] is None or abs(r['range']-e['range'])<=1e-6),('e1 range',r,e)
    turn_after_l2=base_r['turn']
    if 'PD' in subset:
        r=got_d['pd'];idx,reason,pick=exp['PD']
        assert r['reason']==reason and r['nn_turn']==turn_after_l2 and bool(r['applied'])==(idx is not None),('pd',r,reason)
        mine=[m for m in missiles if m[0]==own]
        assert r['launched']==sum(1 for m in mine if m[2]) and r['total']==len(mine),('pd launched/total',r['launched'],r['total'],mine)
        assert r['applied_turn']==(idx if idx is not None else turn_after_l2),('pd turn',r)
        assert got_d['applied_turn']==(idx if idx is not None else base_d['applied_turn']),('applied_turn',got_d['applied_turn'])
    else:assert got_d['applied_turn']==base_d['applied_turn'],'applied_turn without PD'
    if 'RC' in subset:
        r=got_d['rc'];idx,reason=exp['RC']
        assert r['reason']==reason and bool(r['applied'])==(idx is not None) and r['nn_threshold']==base_r['shotThreshold'],('rc',r,reason)
        assert r['target']==want['target'] and r['applied_threshold']==(idx if idx is not None else base_r['shotThreshold']),('rc target',r,want)
    memory=getattr(got_a,'_evf_memory',None)
    if 'EVF' in subset:
        name=[n for n in memory] if memory else []
        assert memory is not None and len(memory)==1 and memory[name[0]]==exp['EVF'],('evf memory',memory,exp['EVF'])
    else:assert memory is None,('evf memory without EVF',memory)
    assert getattr(base_a,'_evf_memory',None) is None
    return want,exp


def inputs(world=WORLD,scenes=SCENES):
    for layout,own,scene,mws,t,mset,(yaw,angle) in itertools.product(world['layouts'],world['owns'],scenes,world['mws'],world['times'],world['msets'],world['geoms']):
        for target in R.scene_targets(scene):
            for th in world['thresholds']:
                yield layout,own,scene,mws,t,mset,yaw,angle,dict(turn=5,pitch=4,target=target,shotInterval=2,shotThreshold=th)


def sweep(l2_adapter,mod=None,mutate=False,subsets=SUBSETS,world=WORLD,scenes=SCENES):
    """(1)。mod は LC adapter の代わり（変異の検査で apply_turn を包んだもの）。mutate なら最初の食い違いで 'detected'。"""
    mod=mod or adapter
    c=dict(inputs=0,cases=0,e2_boundary=0,by_subset={},applied={f:0 for f in FACTORS if f!='EVF'},evf_memory_with_mws=0,
           e2_then_rc_no_target=0,rc_on_e2_kept_target=0,pd_and_rc_same_row=0,e2_and_pd_same_row=0,all_three_same_row=0,rc_would_differ_on_pre_e2_target=0)
    for layout,own,scene,mws,t,mset,yaw,angle,action in inputs(world,scenes):
        base=E.run(l2_adapter,own,scene,mset,mws,t,action,yaw,angle,layout)
        ctx=(own,scene,layout,mws,t,yaw,angle,base[3],action)
        c['inputs']+=1
        for subset in subsets:
            set_lc(subset,adapter)
            got=E.run(mod,own,scene,mset,mws,t,action,yaw,angle,layout)
            try:want,exp=check_case(subset,got,base,ctx,None if mutate else c)
            except AssertionError as error:
                if mutate:return 'detected'
                raise AssertionError((subset,layout,own,scene,mws,t,mset,yaw,angle,action),error)
            if mutate:continue
            c['cases']+=1;k='+'.join(subset) or 'L2';c['by_subset'][k]=c['by_subset'].get(k,0)+1
            if subset==('E2','EVF','PD','RC'):
                e2=exp['E2']['applied'];pd=exp['PD'][0] is not None;rc=exp['RC'][0] is not None
                c['applied']['E2']+=e2;c['applied']['PD']+=pd;c['applied']['RC']+=rc
                c['e2_then_rc_no_target']+=e2 and exp['RC'][1]=='no target'
                c['rc_on_e2_kept_target']+=rc and exp['E2']['escort_track'] is not None
                c['pd_and_rc_same_row']+=pd and rc;c['e2_and_pd_same_row']+=e2 and pd;c['all_three_same_row']+=e2 and pd and rc
                c['evf_memory_with_mws']+=mws!='none'
                if e2:
                    pre,_=R.indep_rc(dict(base[0]),scene)
                    c['rc_would_differ_on_pre_e2_target']+=pre is not None
    return c


# ---- (2) EVF の control ----
CONTROL_MWS=(('none','ahead_left10'),('ahead_left10','right90'),('two_front','none'))


def control_trace(subset,own,scene,mset,mws,t,action,yaw,angle,layout):
    set_lc(subset)
    a,name,raw=E.world(own,scene,mws,yaw,angle,layout)
    T.CLOCK['t']=0.;adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
    T.CLOCK['t']=t;E.attach(raw,own,mset,layout,angle,E.NOW0+t)
    result=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
    info=a.actionInfos[name];info.dstDir=T.Vec([.31,.42,-.5])
    out=[dict(result),copy.deepcopy(a._evf_memory)]
    for k,(m1,m2) in enumerate(CONTROL_MWS):
        for dt,cm in ((0.,mws),(1.,m1),(2.,m2)):
            T.CLOCK['t']=t+dt;a.mws[0]=T.mws_tracks(cm,yaw+angle)
            adapter.control_evasion(a)
            out.append((copy.deepcopy(a._evf_records),list(info.dstDir)))
    return out


def control_check():
    n=dict(cases=0,applied_controls=0)
    for layout,own,scene,mws,t,mset,(yaw,angle) in itertools.product(('A','D'),('F1','F2','F4'),(27,33,3),('none','ahead_left10'),(0.,630.),('none','recent'),E.GEOMS[:2]):
        action=dict(turn=5,pitch=4,target=1,shotInterval=2,shotThreshold=5)
        ref=control_trace(('EVF',),own,scene,mset,mws,t,action,yaw,angle,layout)
        for subset in SUBSETS:
            if 'EVF' not in subset or subset==('EVF',):continue
            got=control_trace(subset,own,scene,mset,mws,t,action,yaw,angle,layout)
            assert got[1]==ref[1] and got[2:]==ref[2:],(subset,layout,own,scene,mws,t,mset,yaw,angle)
            n['cases']+=1
        n['applied_controls']+=sum(1 for recs,_ in ref[2:] for r in recs if r.get('applied'))
    assert n['applied_controls']>0,n
    return n


# ---- (3) 実R0の deploy ----
def deploy_functions():
    """実R0の deploy：L2 の提出ZIPの Agent（hook あり）から、hook なしのものと、hook に LC adapter を渡したものを作る（RC の検査と同じ作り方）。"""
    patched=zipfile.ZipFile(L2_ZIP).read('R8ContestPyAgentSample01.py').decode();source=T.restore(patched)
    assert T.transform(source)==patched
    def deploy(tree):return next(n for c in tree.body if isinstance(c,ast.ClassDef) for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='deploy')
    ns=dict(np=types.SimpleNamespace(zeros=lambda shape,**kw:T.Vec([0]*shape[0]),array=lambda a:T.Vec(a),float32=float,inf=float('inf'),linalg=types.SimpleNamespace(norm=lambda v:math.sqrt(sum(x*x for x in v)))),
      atan2=math.atan2,cos=math.cos,sin=math.sin,Track3D=lambda:T.Track((0.,0.,0.),(0.,0.,0.)),calcRNorm=T.fake_rnorm,_s1_apply_turn=adapter.apply_turn)
    functions=[]
    for tree in (ast.parse(source),ast.parse(patched)):
        local=dict(ns);exec(compile(ast.Module(body=[deploy(tree)],type_ignores=[]),'<actual-R0-LC-deploy>','exec'),local);functions.append(local['deploy'])
    return functions


def run_once(mod,own,scene,mset,mws,t,action,yaw,angle,layout):
    a,name,raw=E.world(own,scene,mws,yaw,angle,layout)
    T.CLOCK['t']=t;missiles=E.attach(raw,own,mset,layout,angle,E.NOW0+t)
    result=mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action))
    return dict(result),copy.deepcopy(a._s1_last_decision),a,missiles


def deploy_check(l2_adapter,functions):
    subset=FACTORS;n=dict(cases=0,output_changed=0,changed_by={f:0 for f in ('E2','PD','RC')})
    for layout,own,scene,(yaw,angle),rn,mset in itertools.product(('A','D'),('F1','F2','F4'),(27,33,34,3),E.GEOMS[:2],(.25,.35,.45,.55),('none','recent')):
        T.RANGE['value']=rn
        for target in R.scene_targets(scene):
            for th in (2,5):
                incoming=dict(turn=5,pitch=4,target=target,shotInterval=0,shotThreshold=th)
                base=run_once(l2_adapter,own,scene,mset,'none',0.,incoming,yaw,angle,layout)
                set_lc(subset)
                got=run_once(adapter,own,scene,mset,'none',0.,incoming,yaw,angle,layout)
                want,exp=check_case(subset,got,base,(own,scene,layout,'none',0.,yaw,angle,base[3],incoming))
                outs=[]
                for k,fn in enumerate(functions):
                    a,name,raw=E.world(own,scene,'none',yaw,angle,layout);T.CLOCK['t']=0.;E.attach(raw,own,mset,layout,angle,E.NOW0)
                    fn(a,[dict(want)] if k==0 else [dict(incoming)]);outs.append(T.output(a,name))
                key=(layout,own,scene,yaw,angle,rn,mset,target,th)
                assert outs[0]==outs[1],key
                a,name,raw=E.world(own,scene,'none',yaw,angle,layout);T.CLOCK['t']=0.;E.attach(raw,own,mset,layout,angle,E.NOW0)
                functions[0](a,[dict(base[0])]);plain=T.output(a,name)
                if plain!=outs[1]:
                    n['output_changed']+=1
                    n['changed_by']['E2']+=exp['E2']['applied'];n['changed_by']['PD']+=exp['PD'][0] is not None;n['changed_by']['RC']+=exp['RC'][0] is not None
                n['cases']+=1
    T.RANGE['value']=.1
    assert n['output_changed']>0 and all(v>0 for v in n['changed_by'].values()),n
    return n


# ---- (4) 変異 ----
def wrapped(fn):
    return types.SimpleNamespace(apply_turn=fn)


def mutants(l2_adapter):
    out={}
    small=dict(layouts=('D',),owns=('F1','F2','F4'),mws=('none','ahead_left10'),times=(0.,),msets=('recent',),geoms=(E.GEOMS[0],),thresholds=(2,5))
    def trial(label,mod,subsets,scenes=(26,27,29,33,3)):
        try:out[label]=sweep(l2_adapter,mod=mod,mutate=True,subsets=subsets,world=small,scenes=scenes)
        except AssertionError:out[label]='detected'
    orig_cap=adapter._range_cap
    def pre_e2_target(agent,snapshot,action):
        d=agent._s1_last_decision
        before=d['e1']['nn_target'] if 'e1' in d else action['target']
        res,rec=orig_cap(agent,snapshot,dict(action,target=before))
        return dict(res,target=action['target']),rec
    adapter._range_cap=pre_e2_target;trial('RC decides on the target before E2',None,[('E2','RC'),('E2','EVF','PD','RC')]);adapter._range_cap=orig_cap
    orig_apply=adapter.apply_turn
    def flip(off,when):
        def fn(*args,**kw):
            if all(getattr(adapter,w) for w in when):
                saved={k:getattr(adapter,k) for k in off};[setattr(adapter,k,v) for k,v in off.items()]
                try:return orig_apply(*args,**kw)
                finally:[setattr(adapter,k,v) for k,v in saved.items()]
            return orig_apply(*args,**kw)
        return wrapped(fn)
    trial('E2 off whenever RC is on',flip(dict(ESCORT_RANGE_HOLD=False),('SHOT_RANGE_CAP',)),[('E2','RC')])
    trial('PD off whenever E2 is on',flip(dict(POST_LAUNCH_DRAG=False),('ESCORT_RANGE_HOLD',)),[('E2','PD')])
    orig_escort=adapter._escort_range
    def e2_resets_turn(agent,snapshot,decision,result):
        res,rec=orig_escort(agent,snapshot,decision,result)
        return (dict(res,turn=agent._lc_nn_turn) if rec.get('applied') else res),rec
    def remember_nn(*args,**kw):
        args[0]._lc_nn_turn=args[6]['turn'];return orig_apply(*args,**kw)
    adapter._escort_range=e2_resets_turn;trial('E2 puts the NN turn back',wrapped(remember_nn),[('E2','PD'),('E2','EVF','PD','RC')]);adapter._escort_range=orig_escort
    orig_remember=adapter._evf_remember
    def remember_pre_pd(agent,own_name,action,result,my_mws):
        d=agent._s1_last_decision
        if 'pd' in d and d['pd'].get('applied'):result=dict(result,turn=d['pd']['nn_turn'])
        return orig_remember(agent,own_name,action,result,dict.fromkeys(range(1)) if my_mws==[] and False else my_mws)
    adapter._evf_remember=remember_pre_pd
    # PD は自機MWSの行で当たらないので、この誤りは「自機MWSなしの行で turn を残す」ときにだけ見える：control 用の値が turn を持たない行（mws なし）では食い違わない。
    # そこで、自機MWSの有無によらず turn を残す誤り（PD の前の値）を足して確かめる。
    def remember_always(agent,own_name,action,result,my_mws):
        orig_remember(agent,own_name,action,result,my_mws)
        d=agent._s1_last_decision
        if 'pd' in d and d['pd'].get('applied'):agent._evf_memory[own_name]['turn']=d['pd']['nn_turn']
    adapter._evf_remember=remember_always;trial('EVF keeps the turn before PD',None,[('EVF','PD')]);adapter._evf_remember=orig_remember
    assert all(v=='detected' for v in out.values()),out
    return out


def killed_missile_regression():
    """PD2 の直しの回帰：kill された自機の弾がある世界で、RCL の adapter（PD の段は直す前）に PD を on にすると invalid: 'hasLaunched' になり、
    LC の adapter（直した後）は発射済みに数えて正しく評価する。"""
    out={}
    old=R.adapter
    flags={**L2_FLAGS,**LATER_OFF,'POST_LAUNCH_DRAG':True}
    missing=object();saved={k:getattr(old,k,missing) for k in flags}   # RCL の adapter の旗は終わったら元へ戻す（ほかの検査へ漏らさない）
    for layout,own,mset in itertools.product(('A','D'),('F1','F2','F4'),('dead_recent','mixed')):
        for k,v in flags.items():setattr(old,k,v)
        set_lc(('PD',))
        action=dict(turn=5,pitch=4,target=0,shotInterval=2,shotThreshold=5)
        got=[]
        for mod in (old,adapter):
            a,name,raw=E.world(own,0,'none',E.GEOMS[0][0],E.GEOMS[0][1],layout);T.CLOCK['t']=0.;E.attach(raw,own,mset,layout,E.GEOMS[0][1],E.NOW0)
            raw[own]['weapon']['missiles'].append(dict(fullName=own+':MissileK',isAlive=False,spec=dict(weapon='missile')))
            r=mod.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(action));got.append(copy.deepcopy(a._s1_last_decision['pd']))
        assert got[0]['reason']=="invalid: 'hasLaunched'" and not got[1]['reason'].startswith('invalid'),(layout,own,mset,got)
        out[got[1]['reason']]=out.get(got[1]['reason'],0)+1
    for k,v in saved.items():
        if v is missing:delattr(old,k)
        else:setattr(old,k,v)
    assert 'drag after own launch' in out,out
    return out


def main():
    l2_adapter,names=load_l2()
    try:
        flags_l2={x.targets[0].id:ast.literal_eval(x.value) for x in ast.parse((PKG/'s1_arm.py').read_text()).body if isinstance(x,ast.Assign)}
        assert flags_l2==L2_FLAGS,flags_l2
        res=sweep(l2_adapter)
        # E2 は相手護衛と識別した航跡の target だけを0にし、RC は相手護衛と識別した航跡には当たらない（indep_rc の 'escort track'）。
        # したがって RC が E2 の前の target を見ても後の target を見ても結果は同じ（E2 が当たった行で RC の期待値が変わる行は0）＝この2段は順を入れ替えても同じ。
        assert res['e2_then_rc_no_target']>0 and res['pd_and_rc_same_row']>0 and res['e2_and_pd_same_row']>0 and res['rc_would_differ_on_pre_e2_target']==0,res
        assert all(v>0 for v in res['applied'].values()) and res['evf_memory_with_mws']>0,res
        ctl=control_check()
        functions=deploy_functions()
        dep=deploy_check(l2_adapter,functions)
        mut=mutants(l2_adapter)
        reg=killed_missile_regression()
        checks=dict(status='passed',composition_sweep=res,evf_control_equal_LF=ctl,actual_R0_deploy_all_four=dep,mutants=mut,killed_missile_regression=reg,subsets=['+'.join(s) or 'L2' for s in SUBSETS],
                    L2_flags=flags_l2,L2_zip_sha256=sha(L2_ZIP),L2_modules_read=sorted(names),adapter_sha256=sha(HERE/'helpers'/'s1_adapter.py'),
                    native_compatibility_claimed=False,performance_claimed=False,
                    files_sha256={n:sha(HERE/n) for n in ('test_agent.py','package.py','helpers/s1_adapter.py')})
        save(HERE/'local_checks.json',checks)
        print(json.dumps({k:v for k,v in checks.items() if k not in ('files_sha256','subsets')},ensure_ascii=False))
    finally:
        for p in PKG.iterdir():p.unlink()
        PKG.rmdir()


if __name__=='__main__':main()
