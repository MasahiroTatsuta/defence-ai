"""E2L（L2の提出ZIP＋E2）の adapter を、L2の提出ZIPの adapter（実ZIP7合格・公開の①、bytesはZIPから読む）に対して照合する。native互換性は別途Kaggle。
- 定数 ESCORT_RANGE_M が無い（None）・旗 ESCORT_RANGE_HOLD=False（E1以降の旗もoff＝L2の s1_arm と同じ値）なら、L2 adapterと返す行動・判断が完全一致
  （e1 の記録も付かない）。試合の時刻はL2の守りの切り替え（630秒）の前後を含み、自機の高度は既定（10km）と2,000mの両方。
- 旗 on（ESCORT_RANGE_HOLD=True・ESCORT_RANGE_M=30000.0）なら、L2 adapterの結果に、test_agent.py の独立のE2の規則
  （S1の役割がある行で、target が相手護衛の特徴を満たす航跡を指し、自機からの3次元距離が30km超なら target を0）を重ねたものと一致する。
- 実R0のdeployを通しても一致し、差し替え（target を0）が出力（deployが選んだ標的・発射）まで届く。
- E2L候補ZIPの s1_arm の旗が、L2の旗＋ESCORT_RANGE_HOLD=True＋ESCORT_RANGE_M=30000.0 と一致し、adapterが読むほかの定数（E1以降）は既定のoffになる。
出力 l2_base_checks.json。"""
import ast,importlib.util,itertools,json,math,sys,types,zipfile
from pathlib import Path
HERE0=Path(__file__).resolve().parent
# E2の検査（test_agent.py）を別名で読む（その中で EV1 の検査の stub を test_agent として読むため、名前が重ならないようにする）。common より先に読む
_spec=importlib.util.spec_from_file_location('e2_test_agent',HERE0/'test_agent.py');E=importlib.util.module_from_spec(_spec);sys.modules['e2_test_agent']=E;_spec.loader.exec_module(E)
T=E.T
from common import HERE,ROOT,save,sha
assert HERE==HERE0 and Path(E.adapter.__file__).parent==HERE/'helpers'
L2_ZIP=ROOT/'submissions/learnerr0_l2_v120_20261128_experimental.zip'
PKG=HERE/'_l2_orig_pkg'   # L2のZIPの判断モジュールだけを取り出す一時dir（Git対象外、終わったら消す）
L2_FLAGS=dict(STRIKERS=1,INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,
  SUPPORT_CLOSING_DISCIPLINE=True,GUARD_STATION=True,GUARD_AFTER_S=630.0)
LATER_OFF=dict(ESCORT_RANGE_HOLD=False,STRIKER_CLOSING_DISCIPLINE=False,ESCORT_RANGE_BY_ALTITUDE=False,STRIKER_HOLD_ALTITUDE_M=None,
  GUARD_HOLD_ALTITUDE_M=None,STRIKER_THREAT_DESCENT=False,EVASION_TOWARD_NOSE=False)
TIMES=(0.,629.,630.,700.)
SCENES=(0,3,8,11,12,13,22,26,27,28,29)
LIMIT=30000.0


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


def set_flags(l2_adapter,e2_on):
    for k,v in L2_FLAGS.items():
        setattr(l2_adapter,k,v);setattr(E.adapter,k,v)
    for k,v in LATER_OFF.items():setattr(E.adapter,k,v)
    E.adapter.ESCORT_RANGE_HOLD=e2_on
    E.adapter.ESCORT_RANGE_M=LIMIT if e2_on else None


def sweep(l2_adapter,e2_on):
    set_flags(l2_adapter,e2_on)
    c=dict(cases=0,applied=0,striker_applied=0,support_applied=0,band_30_40=0,kept_within=0,guard_rows=0,low_altitude_cases=0,by_reason={})
    for layout,own,mws,scene,t,alt in itertools.product(('A','B','C','D','E','F'),('F1','F2','F3','F4'),('none','ahead_left10','right90'),SCENES,TIMES,(None,2000.)):
        T.LAYOUT['name']=layout;T.ALT['v']=alt;T.AMMO['v']=4;T.AMMO['zero']=None
        for target in range(len(T.SCENES[scene])+1):
            action=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
            base_r,base_d,_=T.run(l2_adapter,own,scene,mws,t,action,.7)
            got_r,got_d,_=T.run(E.adapter,own,scene,mws,t,action,.7)
            key=(e2_on,layout,own,mws,scene,t,alt,target)
            c['guard_rows']+=bool((base_d.get('l1') or {}).get('applied'))
            if not e2_on:
                assert got_r==base_r and got_d==base_d and 'e1' not in got_d,key
            else:
                strikers=base_d.get('strikers');k=base_r['target']
                hold=E.indep_e2(own,scene,k,strikers)
                want=dict(base_r)
                if hold:want['target']=0
                assert got_r==want,(key,got_r,want)
                r=got_d['e1'];assert r['nn_target']==k and r['applied']==hold and r['applied_target']==want['target'] and r['limit']==LIMIT,(key,r)
                assert {x:y for x,y in got_d.items() if x!='e1'}==base_d,key   # E2の前後の段（L2の守り役を含む）は変えない
                if hold:
                    c['applied']+=1;c['striker_applied']+=own in strikers;c['support_applied']+=own not in strikers
                    c['band_30_40']+=r['range']<=40000.
                c['kept_within']+=r['reason']=='escort within range'
                c['by_reason'][r['reason']]=c['by_reason'].get(r['reason'],0)+1
            c['low_altitude_cases']+=alt is not None;c['cases']+=1
    T.ALT['v']=None
    return c


def deploy_check(l2_adapter,functions):
    set_flags(l2_adapter,True);n=dict(cases=0,changed=0,changed_reaches_output=0)
    for layout,own,scene,t,alt in itertools.product(('A','D'),('F1','F4'),(3,26,27,29),(0.,700.),(None,2000.)):
        T.LAYOUT['name']=layout;T.ALT['v']=alt;T.AMMO['v']=4;T.AMMO['zero']=None
        for target in range(len(T.SCENES[scene])+1):
            incoming=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
            base_r,base_d,_=T.run(l2_adapter,own,scene,'none',t,incoming,.7)
            want=dict(base_r)
            if E.indep_e2(own,scene,base_r['target'],base_d.get('strikers')):want['target']=0
            outs=[]
            for k,fn in enumerate(functions):
                T.YAWS['v']=.7;a,name,raw=T.agent(own,'none',scene);a.mws[0]=T.mws_tracks('none',.7)
                T.CLOCK['t']=t;fn(a,[dict(want)] if k==0 else [dict(incoming)]);outs.append(T.output(a,name))
            # 1回だけ呼ぶ deploy と、t=0 で温めてから呼ぶ run() で S1 の状態がそろうのは t=0 だけなので、t=700 は E2 の差し替えだけを比べる
            if t==0.:assert outs[0]==outs[1],(layout,own,scene,alt,target)
            if want!=base_r:
                n['changed']+=1
                T.YAWS['v']=.7;a,name,raw=T.agent(own,'none',scene);a.mws[0]=T.mws_tracks('none',.7);T.CLOCK['t']=t;functions[0](a,[dict(base_r)])
                n['changed_reaches_output']+=T.output(a,name)!=outs[0]
            n['cases']+=1
    T.ALT['v']=None
    assert n['changed']>0 and n['changed_reaches_output']==n['changed'],n
    return n


def main():
    l2_adapter,names=load_l2()
    try:
        flags_l2={x.targets[0].id:ast.literal_eval(x.value) for x in ast.parse((PKG/'s1_arm.py').read_text()).body if isinstance(x,ast.Assign)}
        assert flags_l2==L2_FLAGS,flags_l2
        e2l=zipfile.ZipFile(HERE/'E2L_candidate.zip')
        flags_e2l={x.targets[0].id:ast.literal_eval(x.value) for x in ast.parse(e2l.read('s1_arm.py').decode()).body if isinstance(x,ast.Assign)}
        assert flags_e2l==dict(L2_FLAGS,ESCORT_RANGE_HOLD=True,ESCORT_RANGE_M=LIMIT),flags_e2l
        assert e2l.read('s1_adapter.py')==(HERE/'helpers'/'s1_adapter.py').read_bytes()
        # adapter が読む E1 以降の旗の既定値は off（getattr の既定）、E2の定数の既定は None
        tree=ast.parse((HERE/'helpers'/'s1_adapter.py').read_text())
        defaults={x.targets[0].id:ast.literal_eval(x.value.args[2]) for x in tree.body if isinstance(x,ast.Assign) and isinstance(x.value,ast.Call)
                  and getattr(x.value.func,'id',None)=='getattr' and len(x.value.args)==3}
        assert {k:defaults[k] for k in LATER_OFF}==LATER_OFF and defaults['ESCORT_RANGE_M'] is None,defaults
        off=sweep(l2_adapter,False);on=sweep(l2_adapter,True)
        assert on['applied']>0 and on['band_30_40']>0 and on['kept_within']>0 and on['striker_applied']>0 and on['support_applied']>0,on
        assert off['guard_rows']>0 and on['guard_rows']==off['guard_rows'],(on,off)
        source=zipfile.ZipFile(T.BASE).read('R8ContestPyAgentSample01.py').decode();patched=T.transform(source)
        assert e2l.read('R8ContestPyAgentSample01.py').decode()==patched
        def deploy(tree):return next(x for c in tree.body if isinstance(c,ast.ClassDef) for x in c.body if isinstance(x,ast.FunctionDef) and x.name=='deploy')
        ns=dict(np=types.SimpleNamespace(zeros=lambda shape,**kw:T.Vec([0]*shape[0]),array=lambda a:T.Vec(a),float32=float,inf=float('inf'),
                linalg=types.SimpleNamespace(norm=lambda v:math.sqrt(sum(x*x for x in v)))),
                atan2=math.atan2,cos=math.cos,sin=math.sin,Track3D=lambda:T.Track((0.,0.,0.),(0.,0.,0.)),calcRNorm=T.fake_rnorm,_s1_apply_turn=E.adapter.apply_turn)
        functions=[]
        for tr in (ast.parse(source),ast.parse(patched)):
            local=dict(ns);exec(compile(ast.Module(body=[deploy(tr)],type_ignores=[]),'<actual-R0-E2L-deploy>','exec'),local);functions.append(local['deploy'])
        dep=deploy_check(l2_adapter,functions)
        out=dict(status='passed',flag_off_equal_L2=off,flag_on=on,deploy=dep,L2_flags=flags_l2,E2L_flags=flags_e2l,later_flag_defaults=defaults,
                 L2_zip_sha256=sha(L2_ZIP),E2L_zip_sha256=sha(HERE/'E2L_candidate.zip'),L2_modules_read=sorted(names),
                 native_compatibility_claimed=False,performance_claimed=False,files_sha256={n:sha(HERE/n) for n in ('test_l2_base.py','test_agent.py','helpers/s1_adapter.py')})
        save(HERE/'l2_base_checks.json',out)
        print(json.dumps(dict(off=off,on=on,deploy=dep),ensure_ascii=False))
    finally:
        for p in PKG.iterdir():p.unlink()
        PKG.rmdir()


if __name__=='__main__':main()
