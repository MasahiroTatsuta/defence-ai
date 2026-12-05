"""RCL（L2の提出ZIP＋RC）の deploy を、L2の提出ZIPの adapter（実ZIP7合格・公開の①、bytesはZIPから読む）に対して照合する。native互換性は別途Kaggle。
- RC の adapter に L2 の旗（SHOT_RANGE_CAP なし）を置くと、deploy（apply_turn）の行動・判断が L2 adapter と完全一致する（rc の記録も付かない）。
- L2 の旗＋SHOT_RANGE_CAP=True（RCL）なら、L2 adapter の行動・判断に、test_agent.py の中で独立に書いた RC を重ねたものと一致する。
  試合の時刻は L2 の守りの切り替え（630秒）の前後、自機MWSは無し・前、自チーム座標の回転 0・π・0.7、低い・境界の高度・護衛・侵入の航跡の組。
- 実R0の deploy（L2 の Agent と RCL の Agent〈同じ bytes〉、ast で deploy を取り出す）を stub の上で動かして、RC が当たらない行は出力が一致し、
  当たる行は L2 の deploy に RC の射撃閾値を渡したものと一致する（RNorm が (.3, もとの閾値] のときだけ出力が変わる）。
- RCL の候補ZIP：s1_arm の旗（L2の旗＋SHOT_RANGE_CAP）、adapter・rc_reference の bytes が helpers と同じ、Agent 本体と重みは L2 と同じ bytes。
出力 l2_base_checks.json。"""
import ast,importlib.util,itertools,json,math,sys,types,zipfile
from pathlib import Path
HERE0=Path(__file__).resolve().parent
# RC の検査（test_agent.py）を別名で読む（その中で PD の検査・EV1 の検査の stub を読む）。common より先に読む
_spec=importlib.util.spec_from_file_location('rc_test_agent',HERE0/'test_agent.py');R=importlib.util.module_from_spec(_spec);sys.modules['rc_test_agent']=R;_spec.loader.exec_module(R)
E=R.E;T=R.T
from common import HERE,ROOT,save,sha
assert HERE==HERE0 and Path(R.adapter.__file__).parent==HERE/'helpers'
L2_ZIP=ROOT/'submissions/learnerr0_l2_v120_20261128_experimental.zip'
PKG=HERE/'_l2_orig_pkg'   # L2のZIPの判断モジュールだけを取り出す一時dir（Git対象外、終わったら消す）
L2_FLAGS=dict(STRIKERS=1,INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,
  SUPPORT_CLOSING_DISCIPLINE=True,GUARD_STATION=True,GUARD_AFTER_S=630.0)
LATER_OFF=dict(ESCORT_RANGE_HOLD=False,STRIKER_CLOSING_DISCIPLINE=False,ESCORT_RANGE_BY_ALTITUDE=False,STRIKER_HOLD_ALTITUDE_M=None,GUARD_HOLD_ALTITUDE_M=None,
  STRIKER_THREAT_DESCENT=False,EVASION_TOWARD_NOSE=False,ESCORT_RANGE_M=None,EVASION_FAST=False,POST_LAUNCH_DRAG=False)
TIMES=(0.,629.,630.,700.)
SCENES=(30,31,32,33,34,35,3,17,18)
TABLE=(0.,.1,.2,.3,.4,.5)


def load_l2():
    if PKG.exists():
        for p in PKG.iterdir():p.unlink()
    else:PKG.mkdir()
    z=zipfile.ZipFile(L2_ZIP)
    names=[n for n in z.namelist() if n=='s1_adapter.py' or n=='s1_arm.py' or n.endswith('_reference.py')]
    for n in names:(PKG/n).write_bytes(z.read(n))
    pkg=types.ModuleType('l2_orig');pkg.__path__=[str(PKG)];sys.modules['l2_orig']=pkg
    import l2_orig.s1_adapter as l2_adapter
    return l2_adapter,names


def set_arm(l2_adapter,rc_on):
    for k,v in L2_FLAGS.items():setattr(l2_adapter,k,v)
    for k,v in dict(L2_FLAGS,**LATER_OFF).items():setattr(R.adapter,k,v)
    R.adapter.SHOT_RANGE_CAP=rc_on


def sweep(l2_adapter,rc_on):
    set_arm(l2_adapter,rc_on)
    c=dict(cases=0,applied=0,guard_rows=0,mws_cases=0,target_changed_by_rules=0)
    for layout,own,mws,scene,t,(yaw,angle) in itertools.product(('A','B','D','E'),('F1','F2','F3','F4'),('none','ahead_left10'),SCENES,TIMES,E.GEOMS):
        for target in R.scene_targets(scene):
            for th in (0,3,4,5):
                action=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=th)
                base=E.run(l2_adapter,own,scene,'none',mws,t,action,yaw,angle,layout)
                got=E.run(R.adapter,own,scene,'none',mws,t,action,yaw,angle,layout)
                key=(layout,own,mws,scene,t,yaw,angle,target,th)
                if not rc_on:
                    assert got[0]==base[0] and got[1]==base[1] and 'rc' not in got[1],key
                else:
                    idx,reason=R.indep_rc(base[0],scene)
                    want=dict(base[0])
                    if idx is not None:want['shotThreshold']=idx
                    assert got[0]==want,(key,got[0],want,got[1].get('rc'))
                    assert {k:v for k,v in got[1].items() if k!='rc'}==base[1],key
                    r=got[1]['rc'];assert r['reason']==reason and bool(r['applied'])==(idx is not None) and r['target']==base[0]['target'],(key,r,reason)
                    c['applied']+=idx is not None
                c['target_changed_by_rules']+=base[0]['target']!=target
                c['guard_rows']+=bool((base[1].get('l1') or {}).get('applied'));c['mws_cases']+=mws!='none';c['cases']+=1
    assert c['guard_rows']>0 and c['mws_cases']>0 and c['target_changed_by_rules']>0,c
    if rc_on:assert c['applied']>0,c
    return c


def deploy_fn(source,apply_turn):
    tree=ast.parse(source)
    node=next(x for cl in tree.body if isinstance(cl,ast.ClassDef) for x in cl.body if isinstance(x,ast.FunctionDef) and x.name=='deploy')
    ns=dict(np=types.SimpleNamespace(zeros=lambda shape,**kw:T.Vec([0]*shape[0]),array=lambda a:T.Vec(a),float32=float,inf=float('inf'),
            linalg=types.SimpleNamespace(norm=lambda v:math.sqrt(sum(x*x for x in v)))),
            atan2=math.atan2,cos=math.cos,sin=math.sin,Track3D=lambda:T.Track((0.,0.,0.),(0.,0.,0.)),calcRNorm=T.fake_rnorm,_s1_apply_turn=apply_turn)
    exec(compile(ast.Module(body=[node],type_ignores=[]),'<actual-R0-deploy>','exec'),ns)
    return ns['deploy']


def deploy_check(l2_adapter,l2_source,rcl_source):
    """L2 の deploy（L2 adapter）と RCL の deploy（RC adapter）を、同じ世界で1回ずつ動かして出力を比べる。"""
    set_arm(l2_adapter,True)
    l2_fn=deploy_fn(l2_source,l2_adapter.apply_turn);rcl_fn=deploy_fn(rcl_source,R.adapter.apply_turn)
    n=dict(cases=0,applied=0,output_changed=0,applied_without_effect=0)
    def one_call(fn,own,scene,yaw,angle,layout,act):
        a,name,raw=E.world(own,scene,'none',yaw,angle,layout);T.CLOCK['t']=0.;fn(a,[dict(act)]);return T.output(a,name)
    for layout,own,scene,(yaw,angle),rn in itertools.product(('A','D'),('F1','F2','F4'),(30,31,33,34),E.GEOMS,(.25,.3,.35,.45,.55)):
        for target in R.scene_targets(scene):
            for th in range(6):
                incoming=dict(turn=5,pitch=4,target=target,shotInterval=0,shotThreshold=th)
                T.RANGE['value']=rn
                base=E.run(l2_adapter,own,scene,'none','none',0.,incoming,yaw,angle,layout)
                idx,_=R.indep_rc(base[0],scene)
                l2_out=one_call(l2_fn,own,scene,yaw,angle,layout,incoming)
                rcl_out=one_call(rcl_fn,own,scene,yaw,angle,layout,incoming)
                key=(layout,own,scene,yaw,angle,rn,target,th)
                if idx is None:
                    assert rcl_out==l2_out,key
                else:
                    # L2 の deploy に RC の射撃閾値へ替えた行動を渡したもの（L2 adapter は射撃閾値を変えない）
                    want=one_call(l2_fn,own,scene,yaw,angle,layout,dict(incoming,shotThreshold=idx))
                    assert rcl_out==want,key
                    blocked=.3<rn<=TABLE[th]
                    assert (rcl_out!=l2_out)==blocked,(key,blocked)
                    n['applied']+=1;n['output_changed']+=blocked;n['applied_without_effect']+=not blocked
                n['cases']+=1
    T.RANGE['value']=.1
    assert n['applied']>0 and n['output_changed']>0 and n['applied_without_effect']>0,n
    return n


def main():
    l2_adapter,names=load_l2()
    try:
        flags_l2={x.targets[0].id:ast.literal_eval(x.value) for x in ast.parse((PKG/'s1_arm.py').read_text()).body if isinstance(x,ast.Assign)}
        assert flags_l2==L2_FLAGS,flags_l2
        z=zipfile.ZipFile(HERE/'RCL_candidate.zip')
        flags={x.targets[0].id:ast.literal_eval(x.value) for x in ast.parse(z.read('s1_arm.py').decode()).body if isinstance(x,ast.Assign)}
        assert flags==dict(L2_FLAGS,SHOT_RANGE_CAP=True),flags
        for n in ('s1_adapter.py','rc_reference.py','pd_reference.py','evf_reference.py','ev1_reference.py'):assert z.read(n)==(HERE/'helpers'/n).read_bytes(),n
        l2z=zipfile.ZipFile(L2_ZIP)
        for n in ('R8ContestPyAgentSample01.py','model.pth','config.json','args.json'):assert z.read(n)==l2z.read(n),n
        l2_source=l2z.read('R8ContestPyAgentSample01.py').decode();rcl_source=z.read('R8ContestPyAgentSample01.py').decode()
        # adapter が読む RC の旗の既定は off（getattr の既定）
        tree=ast.parse((HERE/'helpers'/'s1_adapter.py').read_text())
        defaults={x.targets[0].id:ast.literal_eval(x.value.args[2]) for x in tree.body if isinstance(x,ast.Assign) and isinstance(x.value,ast.Call)
                  and getattr(x.value.func,'id',None)=='getattr' and len(x.value.args)==3}
        assert defaults['SHOT_RANGE_CAP'] is False and defaults['POST_LAUNCH_DRAG'] is False and defaults['EVASION_FAST'] is False,defaults
        off=sweep(l2_adapter,False)
        on=sweep(l2_adapter,True)
        dep=deploy_check(l2_adapter,l2_source,rcl_source)
        out=dict(status='passed',flag_off_deploy_equal_L2=off,RCL_deploy_equal_L2_plus_independent_RC=on,actual_R0_deploy=dep,L2_flags=flags_l2,candidate_flags=flags,
                 rc_flag_default=False,L2_zip_sha256=sha(L2_ZIP),RCL_zip_sha256=sha(HERE/'RCL_candidate.zip'),L2_modules_read=sorted(names),
                 native_compatibility_claimed=False,performance_claimed=False,files_sha256={n:sha(HERE/n) for n in ('test_l2_base.py','test_agent.py','helpers/s1_adapter.py','package.py')})
        save(HERE/'l2_base_checks.json',out)
        print(json.dumps(dict(off=off,on=on,deploy=dep),ensure_ascii=False))
    finally:
        for p in PKG.iterdir():p.unlink()
        PKG.rmdir()


if __name__=='__main__':main()
