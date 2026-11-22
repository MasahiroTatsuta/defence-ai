"""実R0 ZIPへ、S1と同じ可逆な2hookと判断モジュールを追加してN1の候補を作る（土台D2＋支援機の高度保持）。
agent本体・s1_reference.py・p1_reference.py・w1_reference.py・d2_reference.py はD2（実ZIP7の提出用ZIP）と同一bytes。変わるのは s1_adapter.py・s1_arm.py と新しい n1_reference.py だけ。"""
import ast,hashlib,zipfile
from common import HERE,ROOT,sha,save,read
BASE=ROOT/'submissions/learnerr0_v120_20261112_ready.zip'
BASE_SHA='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
D2_MANIFEST=ROOT/'experiments/2026-11-21_d2-source/candidate_manifest.json'
D2_ACTUAL=ROOT/'experiments/2026-11-22_d2-zip7/actual_zip.json'
IMPORT='from .s1_adapter import apply_turn as _s1_apply_turn, reset_agent as _s1_reset_agent\n'
HOOK='\t\t\tmyAction=_s1_apply_turn(self,pIdx,parentFullName,myMotion,myObs,myMWS,myAction)\n'
RESET='\t\t_s1_reset_agent(self)\n'
ARMS={'N1':dict(INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=True)}
HELPERS=('s1_reference.py','p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','s1_adapter.py')


def arm_source(flags):
    return ('"""N1 arm constants: one striker (S1a), incoming-track retargeting (P1) with two assignees per track (D2), the striker ammunition reserve (W1) and the support altitude hold (N1)."""\n'
            'STRIKERS = 1\nINCOMING_RETARGET = %s\nAMMO_RESERVE = %s\nDUAL_ENGAGE = %s\nSUPPORT_ALTITUDE_HOLD = %s\n'%(flags['INCOMING_RETARGET'],flags['AMMO_RESERVE'],flags['DUAL_ENGAGE'],flags['SUPPORT_ALTITUDE_HOLD']))


def transform(source):
    assert source.count('myAction=action[pIdx]\n') == 1 and source.count('def validate(self):\n') == 1
    result=IMPORT+source.replace('myAction=action[pIdx]\n','myAction=action[pIdx]\n'+HOOK).replace('def validate(self):\n','def validate(self):\n'+RESET)
    ast.parse(result,feature_version=(3,10))
    assert restore(result)==source
    return result


def restore(source):
    assert source.startswith(IMPORT) and source.count(HOOK)==1 and source.count(RESET)==1
    return source.removeprefix(IMPORT).replace(HOOK,'').replace(RESET,'')


def build():
    assert sha(BASE)==BASE_SHA
    p1m=read(D2_MANIFEST)['arms']['D2']['members_sha256'];assert read(D2_ACTUAL)['members_sha256']==p1m
    with zipfile.ZipFile(BASE) as z: base={n:z.read(n) for n in z.namelist()}
    before={n:hashlib.sha256(b).hexdigest() for n,b in base.items()}
    out={}
    for arm,flags in ARMS.items():
        data=dict(base)
        data['R8ContestPyAgentSample01.py']=transform(base['R8ContestPyAgentSample01.py'].decode()).encode()
        for name in HELPERS:data[name]=(HERE/'helpers'/name).read_bytes()
        data['s1_arm.py']=arm_source(flags).encode()
        members={n:hashlib.sha256(b).hexdigest() for n,b in sorted(data.items())}
        # D2と違ってよいのは adapter・arm・新モジュールだけ（agent本体・s1/p1/w1/d2_reference・重み・設定は同一bytes）
        differs=sorted(n for n in members if members[n]!=p1m.get(n))
        assert differs==['n1_reference.py','s1_adapter.py','s1_arm.py'],differs
        assert set(members)==set(p1m)|{'n1_reference.py'}
        dest=HERE/f'{arm}_candidate.zip'
        assert not dest.exists(),'candidate bytes immutable; delete only before any POST'
        with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
            for name,b in sorted(data.items()):
                zi=zipfile.ZipInfo(name,date_time=(2026,11,22,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
        out[arm]=dict(flags=flags,sha256=sha(dest),bytes=dest.stat().st_size,members_sha256=members,differs_from_D2=differs)
    save(HERE/'candidate_manifest.json',dict(status='implemented_unqualified',base_zip_sha256=BASE_SHA,base_members_sha256=before,arms=out,
         D2_members_sha256=p1m,agent_file_bytes_equal_D2=True,s1_p1_w1_d2_reference_bytes_equal_D2=True,added_members=['s1_reference.py','p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','s1_adapter.py','s1_arm.py'],
         checkpoint_bytes_unchanged=True,native_verified=False,performance_verified=False,submission_ready=False))


if __name__=='__main__':build()
