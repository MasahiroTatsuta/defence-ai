"""PDL（L2の提出ZIP＋PD）の deploy を、L2の提出ZIPの adapter（実ZIP7合格・公開の①、bytesはZIPから読む）に対して照合する。native互換性は別途Kaggle。
- PD の adapter に L2 の旗（POST_LAUNCH_DRAG なし）を置くと、deploy（apply_turn）の行動・判断が L2 adapter と完全一致する（pd の記録も付かない）。
- L2 の旗＋POST_LAUNCH_DRAG=True（PDL）なら、L2 adapter の行動・判断に、test_agent.py の中で独立に書いた PD を重ねたものと一致する。
  試合の時刻は L2 の守りの切り替え（630秒）の前後、自機の高度は既定と2,000m、自機MWSは無し・前、自チーム座標の回転 0・π・0.7、自機・味方の弾の組。
- 実R0の deploy（L2 の Agent と PDL の Agent〈同じ bytes〉、ast で deploy を取り出す）を stub の上で動かして、PD が当たらない行は出力が一致し、
  当たる行は L2 の deploy に PD の turn を渡したものと一致する。
- PDL の候補ZIP：s1_arm の旗（L2の旗＋POST_LAUNCH_DRAG）、adapter・pd_reference の bytes が helpers と同じ、Agent 本体と重みは L2 と同じ bytes。
出力 l2_base_checks.json。"""
import ast,importlib.util,itertools,json,math,sys,types,zipfile
from pathlib import Path
HERE0=Path(__file__).resolve().parent
# PD の検査（test_agent.py）を別名で読む（その中で EV1 の検査の stub を test_agent として読むため）。common より先に読む
_spec=importlib.util.spec_from_file_location('pd_test_agent',HERE0/'test_agent.py');E=importlib.util.module_from_spec(_spec);sys.modules['pd_test_agent']=E;_spec.loader.exec_module(E)
T=E.T
from common import HERE,ROOT,save,sha
assert HERE==HERE0 and Path(E.adapter.__file__).parent==HERE/'helpers'
L2_ZIP=ROOT/'submissions/learnerr0_l2_v120_20261128_experimental.zip'
PKG=HERE/'_l2_orig_pkg'   # L2のZIPの判断モジュールだけを取り出す一時dir（Git対象外、終わったら消す）
L2_FLAGS=dict(STRIKERS=1,INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,
  SUPPORT_CLOSING_DISCIPLINE=True,GUARD_STATION=True,GUARD_AFTER_S=630.0)
LATER_OFF=dict(ESCORT_RANGE_HOLD=False,STRIKER_CLOSING_DISCIPLINE=False,ESCORT_RANGE_BY_ALTITUDE=False,STRIKER_HOLD_ALTITUDE_M=None,GUARD_HOLD_ALTITUDE_M=None,
  STRIKER_THREAT_DESCENT=False,EVASION_TOWARD_NOSE=False,ESCORT_RANGE_M=None,EVASION_FAST=False)
TIMES=(0.,629.,630.,700.)
SCENES=(0,2,3,11,17,22)
MSETS=('none','recent','edge15','old','two_recent','mixed','dead_recent')
# 自機の高度：T.agent の ALT と同じく、自機の位置の z だけを変える（E.world は高度を既定に戻すので、その後で変える）
ALT=dict(v=None)
_world=E.world
def _world_alt(own,scene,mws,yaw,angle,layout):
    a,name,raw=_world(own,scene,mws,yaw,angle,layout)
    if ALT['v'] is not None:a.ourMotion[0].p[2]=-ALT['v']
    return a,name,raw
E.world=_world_alt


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


def set_arm(l2_adapter,pd_on):
    for k,v in L2_FLAGS.items():setattr(l2_adapter,k,v)
    for k,v in dict(L2_FLAGS,**LATER_OFF).items():setattr(E.adapter,k,v)
    E.adapter.POST_LAUNCH_DRAG=pd_on


def sweep(l2_adapter,pd_on):
    set_arm(l2_adapter,pd_on)
    c=dict(cases=0,applied=0,changed=0,guard_rows=0,mws_cases=0,low_altitude_cases=0)
    for layout,own,mws,scene,t,alt,mset,(yaw,angle) in itertools.product(('A','B','D','E'),('F1','F2','F3','F4'),('none','ahead_left10'),SCENES,TIMES,(None,2000.),MSETS,E.GEOMS):
        for target in sorted({0,min(1,len(T.SCENES[scene]))}):
            action=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
            ALT['v']=alt
            base=E.run(l2_adapter,own,scene,mset,mws,t,action,yaw,angle,layout)
            got=E.run(E.adapter,own,scene,mset,mws,t,action,yaw,angle,layout)
            key=(layout,own,mws,scene,t,alt,mset,yaw,angle,target)
            if not pd_on:
                assert got[0]==base[0] and got[1]==base[1] and 'pd' not in got[1],key
            else:
                base_r,base_d=base[0],base[1]
                idx,reason,pick=E.indep_pd(own,base_d,base[3],mws!='none',yaw,angle,layout,base_r['turn'])   # PD は水平の方位だけを使う（自機の高度は入らない）
                want=dict(base_r)
                if idx is not None:want['turn']=idx
                assert got[0]==want,(key,got[0],want,got[1].get('pd'))
                assert {k:v for k,v in got[1].items() if k not in ('pd','applied_turn')}=={k:v for k,v in base_d.items() if k!='applied_turn'},key
                r=got[1]['pd'];assert r['reason']==reason and bool(r['applied'])==(idx is not None),(key,r,reason)
                c['applied']+=idx is not None;c['changed']+=idx is not None and idx!=base_r['turn']
            c['guard_rows']+=bool((base[1].get('l1') or {}).get('applied'));c['mws_cases']+=mws!='none';c['low_altitude_cases']+=alt is not None;c['cases']+=1
    ALT['v']=None
    assert c['guard_rows']>0 and c['mws_cases']>0,c
    if pd_on:assert c['applied']>0 and c['changed']>0,c
    return c


def deploy_fn(source,apply_turn):
    tree=ast.parse(source)
    node=next(x for cl in tree.body if isinstance(cl,ast.ClassDef) for x in cl.body if isinstance(x,ast.FunctionDef) and x.name=='deploy')
    ns=dict(np=types.SimpleNamespace(zeros=lambda shape,**kw:T.Vec([0]*shape[0]),array=lambda a:T.Vec(a),float32=float,inf=float('inf'),
            linalg=types.SimpleNamespace(norm=lambda v:math.sqrt(sum(x*x for x in v)))),
            atan2=math.atan2,cos=math.cos,sin=math.sin,Track3D=lambda:T.Track((0.,0.,0.),(0.,0.,0.)),calcRNorm=T.fake_rnorm,_s1_apply_turn=apply_turn)
    exec(compile(ast.Module(body=[node],type_ignores=[]),'<actual-R0-deploy>','exec'),ns)
    return ns['deploy']


def deploy_check(l2_adapter,l2_source,pdl_source):
    """L2 の deploy（L2 adapter）と PDL の deploy（PD adapter）を、同じ手順（時刻0に1回、弾を付けて時刻 t にもう1回）で動かして出力を比べる。"""
    set_arm(l2_adapter,True)
    l2_fn=deploy_fn(l2_source,l2_adapter.apply_turn);pdl_fn=deploy_fn(pdl_source,E.adapter.apply_turn)
    n=dict(cases=0,applied=0,changed=0,changed_reaches_output=0)
    def two_calls(fn,own,scene,mset,t,yaw,angle,layout,act):
        incoming=dict(turn=5,pitch=4,target=0,shotInterval=3,shotThreshold=2)
        a,name,raw=E.world(own,scene,'none',yaw,angle,layout);T.CLOCK['t']=0.;fn(a,[dict(incoming)])
        T.CLOCK['t']=t;E.attach(raw,own,mset,layout,angle,E.NOW0+t);fn(a,[dict(act)]);return T.output(a,name)
    for layout,own,mset,scene,t,(yaw,angle) in itertools.product(('A','D'),('F1','F2','F4'),('none','recent','two_recent','old'),(0,3,17),(0.,700.),E.GEOMS):
        incoming=dict(turn=5,pitch=4,target=0,shotInterval=3,shotThreshold=2)
        base=E.run(l2_adapter,own,scene,mset,'none',t,incoming,yaw,angle,layout)
        idx,_,_=E.indep_pd(own,base[1],base[3],False,yaw,angle,layout,base[0]['turn'])
        l2_out=two_calls(l2_fn,own,scene,mset,t,yaw,angle,layout,incoming)
        pdl_out=two_calls(pdl_fn,own,scene,mset,t,yaw,angle,layout,incoming)
        if idx is None:
            assert pdl_out==l2_out,(layout,own,mset,scene,t,yaw,angle)
        else:
            # L2 の deploy に PD の turn へ替えた行動を渡したもの（PD が当たる行では L2 adapter は turn を変えない）
            want=two_calls(l2_fn,own,scene,mset,t,yaw,angle,layout,dict(incoming,turn=idx))
            assert pdl_out==want,(layout,own,mset,scene,t,yaw,angle)
            n['applied']+=1
            if idx!=base[0]['turn']:n['changed']+=1;n['changed_reaches_output']+=pdl_out!=l2_out
        n['cases']+=1
    assert n['applied']>0 and n['changed']>0 and n['changed_reaches_output']==n['changed'],n
    return n


def main():
    l2_adapter,names=load_l2()
    try:
        flags_l2={x.targets[0].id:ast.literal_eval(x.value) for x in ast.parse((PKG/'s1_arm.py').read_text()).body if isinstance(x,ast.Assign)}
        assert flags_l2==L2_FLAGS,flags_l2
        z=zipfile.ZipFile(HERE/'PDL_candidate.zip')
        flags={x.targets[0].id:ast.literal_eval(x.value) for x in ast.parse(z.read('s1_arm.py').decode()).body if isinstance(x,ast.Assign)}
        assert flags==dict(L2_FLAGS,POST_LAUNCH_DRAG=True),flags
        for n in ('s1_adapter.py','pd_reference.py','evf_reference.py','ev1_reference.py'):assert z.read(n)==(HERE/'helpers'/n).read_bytes(),n
        l2z=zipfile.ZipFile(L2_ZIP)
        for n in ('R8ContestPyAgentSample01.py','model.pth','config.json','args.json'):assert z.read(n)==l2z.read(n),n
        l2_source=l2z.read('R8ContestPyAgentSample01.py').decode();pdl_source=z.read('R8ContestPyAgentSample01.py').decode()
        # adapter が読む PD の旗の既定は off（getattr の既定）
        tree=ast.parse((HERE/'helpers'/'s1_adapter.py').read_text())
        defaults={x.targets[0].id:ast.literal_eval(x.value.args[2]) for x in tree.body if isinstance(x,ast.Assign) and isinstance(x.value,ast.Call)
                  and getattr(x.value.func,'id',None)=='getattr' and len(x.value.args)==3}
        assert defaults['POST_LAUNCH_DRAG'] is False and defaults['EVASION_FAST'] is False,defaults
        off=sweep(l2_adapter,False)
        on=sweep(l2_adapter,True)
        dep=deploy_check(l2_adapter,l2_source,pdl_source)
        out=dict(status='passed',flag_off_deploy_equal_L2=off,PDL_deploy_equal_L2_plus_independent_PD=on,actual_R0_deploy=dep,L2_flags=flags_l2,candidate_flags=flags,
                 pd_flag_default=False,L2_zip_sha256=sha(L2_ZIP),PDL_zip_sha256=sha(HERE/'PDL_candidate.zip'),L2_modules_read=sorted(names),
                 native_compatibility_claimed=False,performance_claimed=False,files_sha256={n:sha(HERE/n) for n in ('test_l2_base.py','test_agent.py','helpers/s1_adapter.py','package.py')})
        save(HERE/'l2_base_checks.json',out)
        print(json.dumps(dict(off=off,on=on,deploy=dep),ensure_ascii=False))
    finally:
        for p in PKG.iterdir():p.unlink()
        PKG.rmdir()


if __name__=='__main__':main()
