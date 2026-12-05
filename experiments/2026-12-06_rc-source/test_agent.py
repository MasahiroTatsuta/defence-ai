"""RC adapter の手元検査。native互換性は別途Kaggle。stubの世界は PD の検査（experiments/2026-12-06_pd-source/test_agent.py、その中の EV1 の検査の stub）を
そのまま読み込んで使い、RC の検査用に低い・境界の高度の航跡を足す。
(1) deploy（apply_turn）：RC の旗 on なら、PD adapter（PDLの候補ZIPと同一bytes、RC の段が無い）の返す行動・判断に、この検査の中で独立に書いた RC
    （最後の target が相手護衛と識別できない航跡で、その高度〈自チーム座標の −z〉が8,000m未満、選んだ射撃閾値が .3 より大きいなら、射撃閾値の番号を .3 の番号に）を
    重ねたものと一致する（L2・E2L・EVL・PDL の旗の組。E2 は target を変え、PD は弾を読む）。旗 off なら PD adapter と完全一致（rc の記録も付かない）。
(2) 実R0の Agent の deploy（L2 の提出ZIPの bytes から ast で取り出す）を stub の上で動かし、RC の閾値が出力まで届くこと：
    RNorm が .3 より大きく、もとの閾値以下のときだけ、発射が取り消され出力が変わる（それ以外は同じ出力）。
(3) 変異（上限 .2・.4、高度の境界 7,000m・9,000m・8,000m ちょうどを含める、NN の target で判断する、護衛にも当てる、射撃間隔を変える、
    閾値を0にする、高度を自チーム座標へ移さない〈親座標の z〉）を必ず検出する。
(4) 失敗の切り分け：例外・不正な値で、直前の行動のまま invalid を記録する。
出力 local_checks.json。"""
import ast,copy,difflib,importlib.util,itertools,math,sys,types,zipfile
from pathlib import Path
HERE0=Path(__file__).resolve().parent
PD_SOURCE=HERE0.parent/'2026-12-06_pd-source'
# PD の検査（test_agent.py）を別名で読む（その中で EV1 の検査の stub を test_agent として読み、ASRCAISim1.core の stub を入れる）
sys.path.insert(0,str(PD_SOURCE))
_spec=importlib.util.spec_from_file_location('pd_test_agent',PD_SOURCE/'test_agent.py');E=importlib.util.module_from_spec(_spec);sys.modules['pd_test_agent']=E;_spec.loader.exec_module(E)
sys.path.remove(str(PD_SOURCE));del sys.modules['common']
sys.path.insert(0,str(HERE0))
from common import HERE,ROOT,save,sha
assert HERE==HERE0
T=E.T
base_adapter=E.adapter          # PD adapter（PD source の helpers＝PDLの候補ZIPと同一bytes）
assert Path(base_adapter.__file__).parent==PD_SOURCE/'helpers'
_pkg=types.ModuleType('rc_test');_pkg.__path__=[str(HERE/'helpers')];sys.modules['rc_test']=_pkg
import rc_test.s1_adapter as adapter
import rc_test.rc_reference as rc
import rc_test.s1_reference as s1ref
assert Path(adapter.__file__).parent==HERE/'helpers'

# RC の検査用の航跡（自チーム座標）。どれも護衛の特徴（x 105〜155km・高度10,000±500m・水平速度180〜330m/s）を満たさない（RC_ESC_HIGH だけ満たす）。
# 高度：7,999m・8,000m ちょうど・8,001m・6,999m・9,001m（変異の境界 7,000m・9,000m を見分ける）・1,000m。
RC_TRACKS=dict(RC_7999=((70000.,10000.,-7999.),(-250.,0.,0.)),RC_8000=((72000.,-10000.,-8000.),(-250.,0.,0.)),RC_8001=((74000.,0.,-8001.),(-250.,0.,0.)),
  RC_6999=((60000.,5000.,-6999.),(-300.,50.,0.)),RC_9001=((80000.,-5000.,-9001.),(-300.,0.,0.)),RC_LOW=((50000.,-15000.,-1000.),(-200.,100.,0.)),
  RC_ESC_HIGH=((120000.,10000.,-10000.),(0.,250.,0.)),RC_NAN=((65000.,0.,-3000.),(math.nan,0.,0.)))
T.TRACKS.update(RC_TRACKS)
# 場面：低い航跡の前に高い航跡、境界の高度の組、侵入航跡（P1/D2 が target を替える）、相手護衛（E2 が target を替える）
SCENES={30:('RC_7999','RC_8000','RC_8001'),31:('RC_ESC_HIGH','RC_6999','RC_9001','RC_LOW'),32:('FA','IN_NEAR','ESC'),33:('ESC','RC_7999','IN_NEAR2'),
        34:('HEAD_SLOW','RC_LOW','TH_LOW','TH_ALT6','CHASE_UP'),35:('RC_NAN','RC_LOW'),36:()}
T.SCENES.update(SCENES)
L2_FLAGS=dict(E.L2_FLAGS,POST_LAUNCH_DRAG=False)
BASE_SETS=dict(L2=dict(L2_FLAGS),E2L=dict(L2_FLAGS,ESCORT_RANGE_HOLD=True,ESCORT_RANGE_M=30000.0),EVL=dict(L2_FLAGS,EVASION_TOWARD_NOSE=True),
  PDL=dict(L2_FLAGS,POST_LAUNCH_DRAG=True))
TABLE=(0.,.1,.2,.3,.4,.5)


def set_flags(flags,rc_on):
    for mod in (adapter,base_adapter):
        for k,v in flags.items():setattr(mod,k,v)
    adapter.SHOT_RANGE_CAP=rc_on


def team_track(scene,target):
    """独立の期待値に使う、target が指す航跡（自チーム座標、stub の定義そのもの）。"""
    return T.TRACKS[T.SCENES[scene][target-1]]


def indep_escort(p,v):
    """公開ルールの相手護衛の特徴（S1設計の値）を、この検査の中で独立に書いたもの。"""
    return 105000.<=p[0]<=155000. and abs(-p[2]-10000.)<=500. and 180.<=math.hypot(v[0],v[1])<=330.


def indep_rc(base_r,scene):
    """独立の期待値：(射撃閾値の番号 or None, reason)。base_r は RC の前の行動（PD adapter の出力）。"""
    target=base_r['target'];th=base_r['shotThreshold']
    if target==0:return None,'no target'
    if target>min(len(T.SCENES[scene]),5):return None,'target outside the track list'
    p,v=team_track(scene,target)
    if not all(math.isfinite(x) for x in (*p,*v)):return None,'non-finite target track'
    if indep_escort(p,v):return None,'escort track'
    if -p[2]>=8000.:return None,'high target'
    if TABLE[th]<=.3:return None,'threshold within the cap'
    return 3,'cap the shot threshold on a low fighter track'


def scene_targets(scene):return range(0,min(len(T.SCENES[scene]),5)+1)


def sweep(mutate=False,bases=tuple(BASE_SETS),geoms=E.GEOMS,scenes=tuple(SCENES)+(3,17,18)):
    c=dict(cases=0,applied=0,by_reason={},by_base={},final_target_differs_from_nn=0,applied_where_nn_target_would_differ=0)
    for base in bases:
        set_flags(BASE_SETS[base],True)
        msets=('none','recent') if base=='PDL' else ('none',)
        for layout,own,scene,mws,t,mset,(yaw,angle) in itertools.product(('A','D'),('F1','F2','F4'),scenes,('none','ahead_left10'),(0.,630.),msets,geoms):
            for target in scene_targets(scene):
                for th in range(6):
                    action=dict(turn=5,pitch=4,target=target,shotInterval=2,shotThreshold=th)
                    base_r,base_d,base_a,_=E.run(base_adapter,own,scene,mset,mws,t,action,yaw,angle,layout)
                    got_r,got_d,got_a,_=E.run(adapter,own,scene,mset,mws,t,action,yaw,angle,layout)
                    idx,reason=indep_rc(base_r,scene)
                    want_r=dict(base_r)
                    if idx is not None:want_r['shotThreshold']=idx
                    r=got_d.get('rc')
                    if mutate:
                        if got_r!=want_r or r is None or bool(r['applied'])!=(idx is not None) or r['reason']!=reason:return 'detected'
                        continue
                    key=(base,layout,own,scene,mws,t,mset,yaw,angle,target,th)
                    assert got_r==want_r,(key,got_r,want_r,r)
                    assert r is not None and r['reason']==reason and bool(r['applied'])==(idx is not None),(key,r,reason)
                    assert r['nn_threshold']==th and r['target']==base_r['target'] and r['applied_threshold']==(idx if idx is not None else th),(key,r)
                    # RC は射撃閾値だけを変え、ほかの段の記録・判断は変えない
                    assert {k:v for k,v in got_d.items() if k!='rc'}==base_d,key
                    assert getattr(got_a,'_evf_memory',None)==getattr(base_a,'_evf_memory',None),key
                    if r['altitude'] is not None:
                        p,v=team_track(scene,base_r['target']);assert abs(r['altitude']-(-p[2]))<=1e-6,(key,r)
                    if base_r['target']!=target:
                        c['final_target_differs_from_nn']+=1
                        if target>0:
                            nn_want,_=indep_rc(dict(base_r,target=target),scene)
                            c['applied_where_nn_target_would_differ']+=(nn_want is None)!=(idx is None)
                    c['applied']+=idx is not None
                    c['by_reason'][reason]=c['by_reason'].get(reason,0)+1;c['by_base'][base]=c['by_base'].get(base,0)+1;c['cases']+=1
    return c


def flag_off_equal():
    """旗 SHOT_RANGE_CAP=False なら PD adapter と、返す行動・判断・EVF の記録が完全一致（rc の記録も付かない）。"""
    n=0
    for base in BASE_SETS:
        set_flags(BASE_SETS[base],False)
        for layout,own,scene,mws,t,(yaw,angle) in itertools.product(('A','D'),('F1','F2','F3','F4'),(30,31,32,34),('none','ahead_left10'),(0.,630.),E.GEOMS):
            for target in scene_targets(scene):
                action=dict(turn=(0,5,10)[n%3],pitch=4,target=target,shotInterval=1,shotThreshold=(n%6))
                mset='recent' if base=='PDL' else 'none'
                a=E.run(adapter,own,scene,mset,mws,t,action,yaw,angle,layout);b=E.run(base_adapter,own,scene,mset,mws,t,action,yaw,angle,layout)
                assert a[0]==b[0] and a[1]==b[1] and 'rc' not in a[1] and getattr(a[2],'_evf_memory',None)==getattr(b[2],'_evf_memory',None);n+=1
    return n


def deploy_functions():
    """実R0の deploy：L2 の提出ZIPの Agent（hook あり）から、hook なしのものと、hook に RC adapter を渡したものを作る。"""
    l2zip=ROOT/'submissions/learnerr0_l2_v120_20261128_experimental.zip'
    patched=zipfile.ZipFile(l2zip).read('R8ContestPyAgentSample01.py').decode();source=T.restore(patched)
    assert T.transform(source)==patched
    assert zipfile.ZipFile(HERE/'RCL_candidate.zip').read('R8ContestPyAgentSample01.py').decode()==patched
    def deploy(tree):return next(n for c in tree.body if isinstance(c,ast.ClassDef) for n in c.body if isinstance(n,ast.FunctionDef) and n.name=='deploy')
    ns=dict(np=types.SimpleNamespace(zeros=lambda shape,**kw:T.Vec([0]*shape[0]),array=lambda a:T.Vec(a),float32=float,inf=float('inf'),linalg=types.SimpleNamespace(norm=lambda v:math.sqrt(sum(x*x for x in v)))),
      atan2=math.atan2,cos=math.cos,sin=math.sin,Track3D=lambda:T.Track((0.,0.,0.),(0.,0.,0.)),calcRNorm=T.fake_rnorm,_s1_apply_turn=adapter.apply_turn)
    functions=[]
    for tree in (ast.parse(source),ast.parse(patched)):
        local=dict(ns);exec(compile(ast.Module(body=[deploy(tree)],type_ignores=[]),'<actual-R0-RC-deploy>','exec'),local);functions.append(local['deploy'])
    return functions


def deploy_check(functions):
    """hook なし（期待する行動を渡す）と hook あり（RC adapter が閾値を差し替える）の出力が一致し、
    RC の差し替えは RNorm が (.3, もとの閾値] のときだけ出力（発射・標的・last_action_obs・lastShotTimes）を変える。"""
    set_flags(BASE_SETS['L2'],True)
    n=dict(cases=0,applied=0,output_changed=0,applied_without_effect=0,fired_without_rc=0,fired_with_rc=0)
    for layout,own,scene,(yaw,angle),rn in itertools.product(('A','D'),('F1','F2','F4'),(30,31,34),E.GEOMS,(.25,.3,.35,.45,.5,.55)):
        for target in scene_targets(scene):
            for th in range(6):
                incoming=dict(turn=5,pitch=4,target=target,shotInterval=0,shotThreshold=th)
                T.RANGE['value']=rn
                base_r,base_d,_,_=E.run(base_adapter,own,scene,'none','none',0.,incoming,yaw,angle,layout)
                idx,_=indep_rc(base_r,scene)
                want_r=dict(base_r)
                if idx is not None:want_r['shotThreshold']=idx
                outs=[]
                for k,fn in enumerate(functions):
                    a,name,raw=E.world(own,scene,'none',yaw,angle,layout);T.CLOCK['t']=0.
                    fn(a,[dict(want_r)] if k==0 else [dict(incoming)]);outs.append(T.output(a,name))
                key=(layout,own,scene,yaw,angle,rn,target,th)
                assert outs[0]==outs[1],key
                a,name,raw=E.world(own,scene,'none',yaw,angle,layout);T.CLOCK['t']=0.;functions[0](a,[dict(base_r)]);plain=T.output(a,name)
                fired_plain=plain['info']['launchFlag'];fired_rc=outs[1]['info']['launchFlag']
                n['fired_without_rc']+=fired_plain;n['fired_with_rc']+=fired_rc
                if idx is not None:
                    n['applied']+=1
                    blocked=.3<rn<=TABLE[th]
                    assert (plain!=outs[0])==blocked,(key,blocked)
                    assert fired_plain==(rn<=TABLE[th]) and fired_rc==(rn<=.3),(key,fired_plain,fired_rc)
                    if blocked:
                        n['output_changed']+=1
                        assert outs[1]['last'][name][3]==1 and outs[1]['last'][name][3+base_r['target']]==0,(key,'no-shot slot')
                    else:n['applied_without_effect']+=1
                else:assert plain==outs[0],key
                n['cases']+=1
    T.RANGE['value']=.1
    assert n['applied']>0 and n['output_changed']>0 and n['applied_without_effect']>0,n
    return n


def reference_units():
    n=0
    esc=lambda p,v:indep_escort(p,v)
    assert rc.CAP==.3 and rc.ALT_MAX_M==8000.;n+=1
    assert rc.cap_index(TABLE)==3 and rc.cap_index([.3])==0 and rc.cap_index([.5,.29999999999999998,.1])==1;n+=3
    for bad in ([],[.1,.2],[.3,.3],[math.nan,.3],[.3000001]):
        try:rc.cap_index(bad);raise AssertionError(bad)
        except ValueError:n+=1
    low=[((60000.,0.,-3000.),(-300.,0.,0.))];hi=[((60000.,0.,-12000.),(-300.,0.,0.))]
    keep=lambda r,reason:not r['applied'] and r['reason']==reason
    assert keep(rc.decide(0,5,low,5,TABLE,esc),'no target');n+=1
    assert keep(rc.decide(2,5,low,5,TABLE,esc),'target outside the track list');n+=1
    assert rc.decide(1,5,low*6,5,TABLE,esc)['applied'];n+=1
    r=rc.decide(1,5,low,5,TABLE,esc);assert r['applied'] and r['applied_threshold']==3 and r['altitude']==3000. and r['escort_track'] is False;n+=1
    r=rc.decide(1,4,low,5,TABLE,esc);assert r['applied'] and r['applied_threshold']==3;n+=1
    for th in (0,1,2,3):
        r=rc.decide(1,th,low,5,TABLE,esc);assert keep(r,'threshold within the cap') and r['applied_threshold']==th;n+=1
    assert keep(rc.decide(1,5,hi,5,TABLE,esc),'high target');n+=1
    assert keep(rc.decide(1,5,[((60000.,0.,-8000.),(-300.,0.,0.))],5,TABLE,esc),'high target');n+=1          # 8,000m ちょうどは当てない
    assert rc.decide(1,5,[((60000.,0.,-7999.999),(-300.,0.,0.))],5,TABLE,esc)['applied'];n+=1
    assert keep(rc.decide(1,5,[((120000.,0.,-10000.),(0.,250.,0.))],5,TABLE,esc),'escort track');n+=1
    assert keep(rc.decide(1,5,[((120000.,0.,-3000.),(0.,250.,0.))],5,TABLE,lambda p,v:True),'escort track');n+=1   # 護衛の判定は高度より先
    assert keep(rc.decide(1,5,[((60000.,math.nan,-3000.),(-300.,0.,0.))],5,TABLE,esc),'non-finite target track');n+=1
    assert keep(rc.decide(6,5,low*6,5,TABLE,esc),'target outside the track list');n+=1   # maxEnemyNum を超える番号
    for args in ((True,5),(-1,5),(1.5,5),(1,6),(1,-1),(1,True),(1,2.5)):
        try:rc.decide(args[0],args[1],low,5,TABLE,esc);raise AssertionError(args)
        except (ValueError,TypeError):n+=1
    for bad_max in (0,True,2.5):
        try:rc.decide(1,5,low,bad_max,TABLE,esc);raise AssertionError(bad_max)
        except ValueError:n+=1
    try:rc.decide(1,5,[((60000.,0.),(-300.,0.,0.))],5,TABLE,esc);raise AssertionError
    except ValueError:n+=1
    return n


def main():
    functions=deploy_functions()
    res=sweep()
    br=res['by_reason']
    for reason in ('no target','escort track','high target','threshold within the cap','cap the shot threshold on a low fighter track','non-finite target track'):
        assert br.get(reason,0)>0,(reason,br)
    assert res['applied']>0 and res['final_target_differs_from_nn']>0 and res['applied_where_nn_target_would_differ']>0,res
    deploy_res=deploy_check(functions)
    equal=flag_off_equal()
    # 変異：実装側を変えると、独立の期待値（本来の規則）との食い違いで必ず検出される
    mutants={}
    small=dict(bases=('L2','E2L'),geoms=E.GEOMS[:2])
    def trial(label,**kw):
        try:mutants[label]=sweep(mutate=True,**dict(small,**kw))
        except AssertionError:mutants[label]='detected'
    for label,cap in (('cap .2',.2),('cap .4',.4)):
        rc.CAP=cap;trial(label);rc.CAP=.3
    for label,alt in (('altitude limit 7,000 m',7000.),('altitude limit 9,000 m',9000.)):
        rc.ALT_MAX_M=alt;trial(label);rc.ALT_MAX_M=8000.
    orig_decide=rc.decide
    def inclusive(target,threshold,enemies,max_enemy,table,is_escort):
        r=orig_decide(target,threshold,enemies,max_enemy,table,is_escort)
        if not r['applied'] and r['reason']=='high target' and r['altitude']==rc.ALT_MAX_M and table[threshold]>rc.CAP+1e-9:
            r=dict(r,applied=True,applied_threshold=rc.cap_index(table),reason='cap the shot threshold on a low fighter track')
        return r
    rc.decide=inclusive;trial('8,000 m inclusive');rc.decide=orig_decide
    rc.decide=lambda tg,th,en,mx,tb,ie:orig_decide(tg,th,en,mx,tb,lambda p,v:False);trial('cap escort tracks too',scenes=(31,33,32));rc.decide=orig_decide
    def to_zero(*args):
        r=orig_decide(*args)
        return dict(r,applied_threshold=0) if r['applied'] else r
    rc.decide=to_zero;trial('threshold to zero');rc.decide=orig_decide
    orig_cap=adapter._range_cap
    def nn_target(agent,snapshot,action):
        d=agent._s1_last_decision
        first=next((d[k]['nn_target'] for k in ('p1','w1','w2','q1','e1') if k in d and 'nn_target' in d[k]),action['target'])
        out,rec=orig_cap(agent,snapshot,dict(action,target=first))
        return dict(out,target=action['target']),rec
    adapter._range_cap=nn_target;trial('decide on the NN target');adapter._range_cap=orig_cap
    def interval_too(agent,snapshot,action):
        out,rec=orig_cap(agent,snapshot,action)
        return (dict(out,shotInterval=0) if rec['applied'] else out),rec
    adapter._range_cap=interval_too;trial('also change the shot interval');adapter._range_cap=orig_cap
    def parent_z(agent,snapshot,action):
        t,own_name,friends,escort,enemies,own_mws=snapshot
        tilted=[((p[0],p[1],-(-p[2]+2500.)),v) for p,v in enemies]   # 自チーム座標へ移す前の値を使う誤り（高度がずれる）を模す
        return orig_cap(agent,(t,own_name,friends,escort,tilted,own_mws),action)
    adapter._range_cap=parent_z;trial('altitude from a shifted frame');adapter._range_cap=orig_cap
    assert all(v=='detected' for v in mutants.values()),mutants
    # 失敗の切り分け：直前の行動のまま返し reason を記録（ほかの段の記録・行動は変えない）
    set_flags(BASE_SETS['L2'],True);fails={}
    inc=dict(turn=5,pitch=4,target=1,shotInterval=2,shotThreshold=5)
    want=E.run(base_adapter,'F1',30,'none','none',0.,inc,.7,0.,'A')
    ok=E.run(adapter,'F1',30,'none','none',0.,inc,.7,0.,'A');assert ok[1]['rc']['applied'] and ok[0]['shotThreshold']==3,ok[1]['rc']
    def broken_table(a):a.shotThresholdTable=T.RuntimeTable([0,.1,.2,.35,.4,.5])
    def nan_table(a):a.shotThresholdTable=T.RuntimeTable([0,.1,.2,.3,.4,math.nan])
    def no_rmax(a):a.use_Rmax_fire=False
    def short_table(a):a.shotThresholdTable=T.RuntimeTable([0,.1,.3])
    for label,patch,reason in (('table without .3',broken_table,'invalid: shotThresholdTable must hold the cap exactly once'),
                               ('non-finite table',nan_table,'invalid: shotThresholdTable must be finite and non-empty'),
                               ('threshold outside the table',short_table,'invalid: shot threshold action outside the table'),
                               ('use_Rmax_fire off',no_rmax,'shot threshold not used')):
        a,name,raw=E.world('F1',30,'none',.7,0.,'A');T.CLOCK['t']=0.;patch(a)
        r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(inc))
        a2,name2,raw2=E.world('F1',30,'none',.7,0.,'A');T.CLOCK['t']=0.;patch(a2)
        r2=base_adapter.apply_turn(a2,0,name2,a2.ourMotion[0],a2.ourObservables[0],a2.mws[0],dict(inc))
        assert r==r2==inc and a._s1_last_decision['rc']['reason']==reason and not a._s1_last_decision['rc']['applied'],(label,a._s1_last_decision['rc'])
        assert {k:v for k,v in a._s1_last_decision.items() if k!='rc'}==a2._s1_last_decision,label
        fails[label]=a._s1_last_decision['rc']['reason']
    a,name,raw=E.world('F1',30,'none',.7,0.,'A');T.CLOCK['t']=0.;del raw['F2']   # shared/fighter の形が崩れる → snapshot なし
    raw['F1']['shared']['fighter'].pop('F2',None)
    r=adapter.apply_turn(a,0,name,a.ourMotion[0],a.ourObservables[0],a.mws[0],dict(inc))
    assert r==inc and a._s1_last_decision['rc']['reason']=='no legal snapshot' and not a._s1_last_decision['rc']['applied'],a._s1_last_decision['rc'];fails['no snapshot']=a._s1_last_decision['rc']['reason']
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
                for nd in ast.walk(fn):inside.setdefault(id(nd),fn.name)
        for nd in ast.walk(tree):
            if isinstance(nd,ast.Import):
                assert id(nd) not in inside,(f,'import inside a function');imports|={a.name.split('.')[0] for a in nd.names}
            elif isinstance(nd,ast.ImportFrom) and nd.level==0:
                if id(nd) in inside:lazy.append((f,inside[id(nd)],nd.module,[a.name for a in nd.names]))
                else:imports.add(nd.module)
    assert imports<={'math'},imports
    assert lazy==[('s1_adapter.py','_own_missiles','ASRCAISim1.core',['Time','Track3D'])],lazy
    same=[f for f in helpers if f not in ('rc_reference.py','s1_adapter.py','s1_arm.py')]
    for f in same:assert sha(HERE/'helpers'/f)==sha(PD_SOURCE/'helpers'/f),f
    for f in ('s1_adapter.py','rc_reference.py'):
        text=(HERE/'helpers'/f).read_text();assert '.truth' not in text and 'isSame' not in text and 'UUID' not in text.replace('No UUID or IRST order is consulted',''),f
    old=(PD_SOURCE/'helpers'/'s1_adapter.py').read_text().splitlines();new=(HERE/'helpers'/'s1_adapter.py').read_text().splitlines()
    removed=[l for l in difflib.ndiff(old,new) if l.startswith('- ')]
    assert removed==['- applied なら decision[\'applied_turn\'] も更新する。false（またはs1_armに定数が無い）なら EVF の adapter（旗の値ごと）と同じ行動・判断を返す。"""'],removed
    # 候補ZIPの adapter・rc_reference は helpers と同じ bytes
    z=zipfile.ZipFile(HERE/'RCL_candidate.zip')
    for f in ('s1_adapter.py','rc_reference.py'):assert z.read(f)==(HERE/'helpers'/f).read_bytes(),f
    checks=dict(status='passed',sweep=res,deploy=deploy_res,mutants=mutants,flag_off_equalities=equal,reference_unit_checks=units,failure_isolation=fails,
      stdlib_only_imports=sorted(imports),lazy_native_imports=lazy,reference_bytes_equal_PD=same,track_truth_not_referenced_in_submission_modules=True,
      adapter_lines_removed_from_PD=removed,constants=dict(CAP=rc.CAP,ALT_MAX_M=rc.ALT_MAX_M),native_compatibility_claimed=False,performance_claimed=False,
      files_sha256={n:sha(HERE/n) for n in ('package.py','test_agent.py','RCL_candidate.zip',*('helpers/'+h for h in helpers))})
    save(HERE/'local_checks.json',checks);print({k:v for k,v in checks.items() if k not in ('files_sha256',)})

if __name__=='__main__':main()
