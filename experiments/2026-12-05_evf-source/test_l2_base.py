"""LF（L2の提出ZIP＋EVF）・EVF（EVL＋EVF）の deploy を、L2の提出ZIPの adapter（実ZIP7合格・公開の①、bytesはZIPから読む）に対して照合する。native互換性は別途Kaggle。
- EVF の adapter に LF の旗（L2 の旗＋EVASION_FAST=True）を置くと、deploy（apply_turn）の行動・判断が L2 adapter と完全一致する（ev1・e1 の記録も付かない）。
  試合の時刻は L2 の守りの切り替え（630秒）の前後、自機の高度は既定と2,000m、自機MWSは無し・前・横。EVF の記憶（_evf_memory）は deploy の値どおりに残る。
- 実R0の deploy（L2 の Agent と LF の Agent、どちらも bytes は候補ZIP・提出ZIPから読み、ast で deploy を取り出す）を stub の上で動かして、出力が一致する。
- LF・EVF の候補ZIP：s1_arm の旗（LF＝L2の旗＋EVASION_FAST、EVF＝L2の旗＋EVASION_TOWARD_NOSE＋EVASION_FAST）、adapter・evf_reference の bytes が helpers と同じ、
  Agent 本体は R0 に deploy と control の hook を足したもの（package.transform）で、LF と EVF の Agent は同じ bytes、L2 の Agent からは control の hook の分だけ違う。
出力 l2_base_checks.json。"""
import ast,importlib.util,itertools,json,math,sys,types,zipfile
from pathlib import Path
HERE0=Path(__file__).resolve().parent
# EVF の検査（test_agent.py）を別名で読む（その中で EV1 の検査の stub を test_agent として読むため、名前が重ならないようにする）。common より先に読む
_spec=importlib.util.spec_from_file_location('evf_test_agent',HERE0/'test_agent.py');E=importlib.util.module_from_spec(_spec);sys.modules['evf_test_agent']=E;_spec.loader.exec_module(E)
T=E.T;P=E.P
from common import HERE,ROOT,save,sha
assert HERE==HERE0 and Path(E.adapter.__file__).parent==HERE/'helpers'
L2_ZIP=ROOT/'submissions/learnerr0_l2_v120_20261128_experimental.zip'
PKG=HERE/'_l2_orig_pkg'   # L2のZIPの判断モジュールだけを取り出す一時dir（Git対象外、終わったら消す）
L2_FLAGS=dict(STRIKERS=1,INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,
  SUPPORT_CLOSING_DISCIPLINE=True,GUARD_STATION=True,GUARD_AFTER_S=630.0)
TIMES=(0.,629.,630.,700.)
SCENES=(0,3,8,11,12,13,17,22,25)
MWS=('none','ahead_left10','right90')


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


def set_lf(l2_adapter):
    for k,v in L2_FLAGS.items():setattr(l2_adapter,k,v)
    E.set_flags(E.adapter,E.BASE_SETS['L2'],True)   # LF の旗：L2 の旗（E1 以降は off）＋EVASION_FAST
    assert E.adapter.EVASION_FAST is True and E.adapter.EVASION_TOWARD_NOSE is False


def sweep(l2_adapter):
    set_lf(l2_adapter)
    c=dict(cases=0,mws_cases=0,guard_rows=0,memory_checked=0,low_altitude_cases=0)
    for layout,own,mws,scene,t,alt in itertools.product(('A','B','C','D','E','F'),('F1','F2','F3','F4'),MWS,SCENES,TIMES,(None,2000.)):
        T.LAYOUT['name']=layout;T.ALT['v']=alt;T.AMMO['v']=4;T.AMMO['zero']=None
        for target in range(len(T.SCENES[scene])+1):
            action=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
            base_r,base_d,_=T.run(l2_adapter,own,scene,mws,t,action,.7)
            got_r,got_d,a=T.run(E.adapter,own,scene,mws,t,action,.7)
            key=(layout,own,mws,scene,t,alt,target)
            assert got_r==base_r and got_d==base_d and 'ev1' not in got_d and 'e1' not in got_d,key
            mem=a._evf_memory;assert len(mem)==1,key
            m,=mem.values();had=bool(T.MWS_SETS[mws])
            want=dict(t=t,mws=had,nn_turn=5,nn_pitch=4,turn=got_r['turn'] if had else None,pitch=got_r['pitch'] if had else 4,early_t=None)
            assert m==want,(key,m,want);c['memory_checked']+=1
            c['guard_rows']+=bool((base_d.get('l1') or {}).get('applied'))
            c['mws_cases']+=had;c['low_altitude_cases']+=alt is not None;c['cases']+=1
    T.ALT['v']=None
    assert c['guard_rows']>0 and c['mws_cases']>0,c
    return c


def deploy_fn(source,apply_turn):
    tree=ast.parse(source)
    node=next(x for cl in tree.body if isinstance(cl,ast.ClassDef) for x in cl.body if isinstance(x,ast.FunctionDef) and x.name=='deploy')
    ns=dict(np=types.SimpleNamespace(zeros=lambda shape,**kw:T.Vec([0]*shape[0]),array=lambda a:T.Vec(a),float32=float,inf=float('inf'),
            linalg=types.SimpleNamespace(norm=lambda v:math.sqrt(sum(x*x for x in v)))),
            atan2=math.atan2,cos=math.cos,sin=math.sin,Track3D=lambda:T.Track((0.,0.,0.),(0.,0.,0.)),calcRNorm=T.fake_rnorm,_s1_apply_turn=apply_turn)
    exec(compile(ast.Module(body=[node],type_ignores=[]),'<actual-R0-deploy>','exec'),ns)
    return ns['deploy']


def deploy_check(l2_adapter,l2_source,lf_source):
    set_lf(l2_adapter)
    fns=(deploy_fn(l2_source,l2_adapter.apply_turn),deploy_fn(lf_source,E.adapter.apply_turn))
    n=dict(cases=0)
    for layout,own,mws,scene,t,alt in itertools.product(('A','D'),('F1','F4'),MWS,(3,17,22,25),(0.,700.),(None,2000.)):
        T.LAYOUT['name']=layout;T.ALT['v']=alt;T.AMMO['v']=4;T.AMMO['zero']=None
        for target in range(len(T.SCENES[scene])+1):
            incoming=dict(turn=5,pitch=4,target=target,shotInterval=3,shotThreshold=2)
            outs=[]
            for fn,mod in zip(fns,(l2_adapter,E.adapter)):
                T.YAWS['v']=.7;a,name,raw=T.agent(own,'none',scene);a.mws[0]=T.mws_tracks(mws,.7)
                T.CLOCK['t']=0.;mod.reset_agent(a) if hasattr(mod,'reset_agent') else None
                T.CLOCK['t']=t;fn(a,[dict(incoming)]);outs.append(T.output(a,name))
            assert outs[0]==outs[1],(layout,own,mws,scene,t,alt,target)
            n['cases']+=1
    T.ALT['v']=None
    return n


def main():
    l2_adapter,names=load_l2()
    try:
        flags_l2={x.targets[0].id:ast.literal_eval(x.value) for x in ast.parse((PKG/'s1_arm.py').read_text()).body if isinstance(x,ast.Assign)}
        assert flags_l2==L2_FLAGS,flags_l2
        zips={k:zipfile.ZipFile(HERE/(k+'_candidate.zip')) for k in ('LF','EVF')}
        flags={k:{x.targets[0].id:ast.literal_eval(x.value) for x in ast.parse(z.read('s1_arm.py').decode()).body if isinstance(x,ast.Assign)} for k,z in zips.items()}
        assert flags['LF']==dict(L2_FLAGS,EVASION_FAST=True),flags['LF']
        assert flags['EVF']==dict(L2_FLAGS,EVASION_TOWARD_NOSE=True,EVASION_FAST=True),flags['EVF']
        for k,z in zips.items():
            for n in ('s1_adapter.py','evf_reference.py','ev1_reference.py'):assert z.read(n)==(HERE/'helpers'/n).read_bytes(),(k,n)
        r0=zipfile.ZipFile(T.BASE).read('R8ContestPyAgentSample01.py').decode()
        lf_source=zips['LF'].read('R8ContestPyAgentSample01.py').decode()
        assert lf_source==P.transform(r0) and zips['EVF'].read('R8ContestPyAgentSample01.py').decode()==lf_source
        l2_source=zipfile.ZipFile(L2_ZIP).read('R8ContestPyAgentSample01.py').decode()
        # L2 の Agent に、control の hook とその import を足したものが LF の Agent
        assert l2_source.startswith(P.IMPORT) and lf_source==l2_source.replace(P.IMPORT,P.IMPORT_EVF,1).replace(P.CONTROL_ANCHOR,'\t\tself.extractEnemyMissileObservables()\n'+P.CONTROL_HOOK+'\n\t\t#Setup collision avoider\n')
        # adapter が読む EVF の旗の既定は off（getattr の既定）
        tree=ast.parse((HERE/'helpers'/'s1_adapter.py').read_text())
        defaults={x.targets[0].id:ast.literal_eval(x.value.args[2]) for x in tree.body if isinstance(x,ast.Assign) and isinstance(x.value,ast.Call)
                  and getattr(x.value.func,'id',None)=='getattr' and len(x.value.args)==3}
        assert defaults['EVASION_FAST'] is False and defaults['EVASION_TOWARD_NOSE'] is False,defaults
        sw=sweep(l2_adapter)
        dep=deploy_check(l2_adapter,l2_source,lf_source)
        out=dict(status='passed',LF_deploy_equal_L2=sw,actual_R0_deploy_equal=dep,L2_flags=flags_l2,candidate_flags=flags,evf_flag_defaults=dict(EVASION_FAST=False,EVASION_TOWARD_NOSE=False),
                 L2_zip_sha256=sha(L2_ZIP),LF_zip_sha256=sha(HERE/'LF_candidate.zip'),EVF_zip_sha256=sha(HERE/'EVF_candidate.zip'),L2_modules_read=sorted(names),
                 note='EVF changes only control(); the deploy of LF equals the deploy of the L2 submission ZIP. EVF vs EVL deploy equality is in local_checks.json (E2 adapter with the EVL flags).',
                 native_compatibility_claimed=False,performance_claimed=False,files_sha256={n:sha(HERE/n) for n in ('test_l2_base.py','test_agent.py','helpers/s1_adapter.py','package.py')})
        save(HERE/'l2_base_checks.json',out)
        print(json.dumps(dict(sweep=sw,deploy=dep),ensure_ascii=False))
    finally:
        for p in PKG.iterdir():p.unlink()
        PKG.rmdir()


if __name__=='__main__':main()
