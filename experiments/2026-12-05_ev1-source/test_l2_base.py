"""EVL（L2の提出ZIP＋EV1）の adapter を、L2の提出ZIPの adapter（実ZIP7合格・公開の①、bytesはZIPから読む）に対して照合する。native互換性は別途Kaggle。
- 旗 EVASION_TOWARD_NOSE=False（E1以降の旗もoff＝L2の s1_arm と同じ値）なら、L2 adapterと返す行動・判断が完全一致（ev1 の記録も付かない）。
  試合の時刻はL2の守りの切り替え（630秒）の前後を含む。
- 旗 on なら、L2 adapterの結果に、test_agent.py の独立のEV1の規則（自機MWSの方向の和を機体座標へ移した方位 β の大きさ45°以下なら
  β＞0 で +45°、それ以外で −45°の番号）を重ねたものと一致する。
- 実R0のdeployを通しても一致し、差し替えが出力まで届く。
- EVL候補ZIPの s1_arm の旗が、L2の旗＋EVASION_TOWARD_NOSE=True と一致し、adapterが読む定数（E1以降）は既定のoffになる。
出力 l2_base_checks.json。"""
import ast,copy,itertools,json,math,sys,types,zipfile
from common import HERE,ROOT,save,sha
import test_agent as T
L2_ZIP=ROOT/'submissions/learnerr0_l2_v120_20261128_experimental.zip'
PKG=HERE/'_l2_orig_pkg'   # L2のZIPの判断モジュールだけを取り出す一時dir（Git対象外、終わったら消す）
L2_FLAGS=dict(STRIKERS=1,INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,
  SUPPORT_CLOSING_DISCIPLINE=True,GUARD_STATION=True,GUARD_AFTER_S=630.0)
LATER_OFF=dict(ESCORT_RANGE_HOLD=False,STRIKER_CLOSING_DISCIPLINE=False,ESCORT_RANGE_BY_ALTITUDE=False,STRIKER_HOLD_ALTITUDE_M=None,
  GUARD_HOLD_ALTITUDE_M=None,STRIKER_THREAT_DESCENT=False)
TIMES=(0.,300.,629.,630.,700.)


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


def set_flags(l2_adapter,ev1_on):
    for k,v in L2_FLAGS.items():
        setattr(l2_adapter,k,v);setattr(T.adapter,k,v)
    for k,v in LATER_OFF.items():setattr(T.adapter,k,v)
    T.adapter.EVASION_TOWARD_NOSE=ev1_on


def sweep(l2_adapter,ev1_on):
    set_flags(l2_adapter,ev1_on)
    c=dict(cases=0,applied=0,changed=0,guard_rows=0,mws_rows=0,by_reason={})
    for layout,own,mws,scene,yaw in itertools.product(('A','B','C','D','E','F'),('F1','F2','F3','F4'),T.MWS_SETS,(0,3,6,17,22),(.7,-2.5)):
        T.LAYOUT['name']=layout;T.ALT['v']=None;T.AMMO['v']=4;T.AMMO['zero']=None
        for turn,t in itertools.product((0,5,10),TIMES):
            action=dict(turn=turn,pitch=4,target=min(1,len(T.SCENES[scene])),shotInterval=3,shotThreshold=2)
            base_r,base_d,_=T.run(l2_adapter,own,scene,mws,t,action,yaw)
            got_r,got_d,_=T.run(T.adapter,own,scene,mws,t,action,yaw)
            key=(ev1_on,layout,own,mws,scene,yaw,turn,t)
            c['guard_rows']+=bool((base_d.get('l1') or {}).get('applied'))
            c['mws_rows']+=bool(T.MWS_SETS[mws])
            if not ev1_on:
                assert got_r==base_r and got_d==base_d and 'ev1' not in got_d,key
            else:
                idx,reason,beta=T.indep_ev1(mws,yaw)
                want=dict(base_r)
                if idx is not None:want['turn']=idx
                assert got_r==want,(key,got_r,want)
                r=got_d['ev1'];assert r['reason']==reason and r['nn_turn']==base_r['turn'],(key,r)
                assert {k:v for k,v in got_d.items() if k not in ('ev1','applied_turn')}=={k:v for k,v in base_d.items() if k!='applied_turn'},key
                assert got_d['applied_turn']==(idx if idx is not None else base_d['applied_turn']),key
                if T.MWS_SETS[mws]:assert base_r['turn']==turn,(key,base_r)   # 自機MWSの行ではL2の規則は turn を変えない
                c['applied']+=idx is not None;c['changed']+=idx is not None and idx!=base_r['turn']
                c['by_reason'][reason]=c['by_reason'].get(reason,0)+1
            c['cases']+=1
    return c


def deploy_check(l2_adapter,functions):
    set_flags(l2_adapter,True);n=dict(cases=0,changed=0,changed_reaches_output=0)
    # 方向の和が0の組（symmetric_side）は R0 の deploy 自体が正規化で0除算になる（numpy なら NaN）。EV1は当てないので deploy の照合から外す
    for layout,own,mws,scene,yaw,t in itertools.product(('A','D'),('F1','F4'),[m for m in T.MWS_SETS if m!='symmetric_side'],(0,3),(.7,-2.5),(0.,700.)):
        T.LAYOUT['name']=layout;T.ALT['v']=None;T.AMMO['v']=4;T.AMMO['zero']=None
        for turn in (0,5,10):
            incoming=dict(turn=turn,pitch=4,target=0,shotInterval=3,shotThreshold=2)
            base_r,_,_=T.run(l2_adapter,own,scene,mws,t,incoming,yaw);idx,_,_=T.indep_ev1(mws,yaw)
            want=dict(base_r)
            if idx is not None:want['turn']=idx
            outs=[]
            for k,fn in enumerate(functions):
                T.YAWS['v']=yaw;a,name,raw=T.agent(own,'none',scene);a.mws[0]=T.mws_tracks(mws,yaw)
                T.CLOCK['t']=t;fn(a,[dict(want)] if k==0 else [dict(incoming)]);outs.append(T.output(a,name))
            # 1回だけ呼ぶ deploy と、t=0 で温めてから呼ぶ run() で S1 の状態がそろうのは t=0 だけなので、t=700 は EV1 の差し替えだけを比べる
            if t==0.:assert outs[0]==outs[1],(layout,own,mws,scene,yaw,turn)
            if want!=base_r:
                n['changed']+=1
                T.YAWS['v']=yaw;a,name,raw=T.agent(own,'none',scene);a.mws[0]=T.mws_tracks(mws,yaw);T.CLOCK['t']=t;functions[0](a,[dict(base_r)])
                n['changed_reaches_output']+=T.output(a,name)!=outs[0]
            n['cases']+=1
    assert n['changed']>0 and n['changed_reaches_output']==n['changed'],n
    return n


def main():
    l2_adapter,names=load_l2()
    try:
        flags_l2={x.targets[0].id:ast.literal_eval(x.value) for x in ast.parse((PKG/'s1_arm.py').read_text()).body if isinstance(x,ast.Assign)}
        assert flags_l2==L2_FLAGS,flags_l2
        evl=zipfile.ZipFile(HERE/'EVL_candidate.zip')
        flags_evl={x.targets[0].id:ast.literal_eval(x.value) for x in ast.parse(evl.read('s1_arm.py').decode()).body if isinstance(x,ast.Assign)}
        assert flags_evl==dict(L2_FLAGS,EVASION_TOWARD_NOSE=True),flags_evl
        assert evl.read('s1_adapter.py')==(HERE/'helpers'/'s1_adapter.py').read_bytes()
        # adapter が読む E1 以降の旗の既定値は off（getattr の既定）
        tree=ast.parse((HERE/'helpers'/'s1_adapter.py').read_text())
        defaults={x.targets[0].id:ast.literal_eval(x.value.args[2]) for x in tree.body if isinstance(x,ast.Assign) and isinstance(x.value,ast.Call)
                  and getattr(x.value.func,'id',None)=='getattr' and len(x.value.args)==3}
        assert {k:defaults[k] for k in LATER_OFF}==LATER_OFF and defaults['EVASION_TOWARD_NOSE'] is False,defaults
        off=sweep(l2_adapter,False);on=sweep(l2_adapter,True)
        assert on['applied']>0 and on['changed']>0 and off['guard_rows']>0 and on['guard_rows']==off['guard_rows'],(on,off)
        source=zipfile.ZipFile(T.BASE).read('R8ContestPyAgentSample01.py').decode();patched=T.transform(source)
        assert evl.read('R8ContestPyAgentSample01.py').decode()==patched
        def deploy(tree):return next(x for c in tree.body if isinstance(c,ast.ClassDef) for x in c.body if isinstance(x,ast.FunctionDef) and x.name=='deploy')
        ns=dict(np=types.SimpleNamespace(zeros=lambda shape,**kw:T.Vec([0]*shape[0]),array=lambda a:T.Vec(a),float32=float,inf=float('inf'),
                linalg=types.SimpleNamespace(norm=lambda v:math.sqrt(sum(x*x for x in v)))),
                atan2=math.atan2,cos=math.cos,sin=math.sin,Track3D=lambda:T.Track((0.,0.,0.),(0.,0.,0.)),calcRNorm=T.fake_rnorm,_s1_apply_turn=T.adapter.apply_turn)
        functions=[]
        for tr in (ast.parse(source),ast.parse(patched)):
            local=dict(ns);exec(compile(ast.Module(body=[deploy(tr)],type_ignores=[]),'<actual-R0-EVL-deploy>','exec'),local);functions.append(local['deploy'])
        dep=deploy_check(l2_adapter,functions)
        out=dict(status='passed',flag_off_equal_L2=off,flag_on=on,deploy=dep,L2_flags=flags_l2,EVL_flags=flags_evl,later_flag_defaults=defaults,
                 L2_zip_sha256=sha(L2_ZIP),EVL_zip_sha256=sha(HERE/'EVL_candidate.zip'),L2_modules_read=sorted(names),
                 native_compatibility_claimed=False,performance_claimed=False,files_sha256={n:sha(HERE/n) for n in ('test_l2_base.py','test_agent.py','helpers/s1_adapter.py','helpers/ev1_reference.py')})
        save(HERE/'l2_base_checks.json',out)
        print(json.dumps(dict(off=off,on=on,deploy=dep),ensure_ascii=False))
    finally:
        for p in PKG.iterdir():p.unlink()
        PKG.rmdir()


if __name__=='__main__':main()
