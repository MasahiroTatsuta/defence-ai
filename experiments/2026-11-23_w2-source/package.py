"""実R0 ZIPへ、S1と同じ可逆な2hookと判断モジュールを追加してW2の候補を作る（土台N1またはD2＋支援機の弾温存）。
土台はN1の最終判定で決まる（設計3章）ので、2つの腕を作る：W2N（土台N1、SUPPORT_ALTITUDE_HOLD=True）と W2D（土台D2、同False）。
agent本体・s1/p1/w1/d2/n1_reference.py はN1候補と同一bytes。N1候補と違うのは s1_adapter.py・s1_arm.py と新しい w2_reference.py だけ（W2Dはさらに旗の値）。"""
import ast,hashlib,zipfile
from common import HERE,ROOT,sha,save,read
BASE=ROOT/'submissions/learnerr0_v120_20261112_ready.zip'
BASE_SHA='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
N1_MANIFEST=ROOT/'experiments/2026-11-22_n1-source/candidate_manifest.json'
D2_ACTUAL=ROOT/'experiments/2026-11-22_d2-zip7/actual_zip.json'
IMPORT='from .s1_adapter import apply_turn as _s1_apply_turn, reset_agent as _s1_reset_agent\n'
HOOK='\t\t\tmyAction=_s1_apply_turn(self,pIdx,parentFullName,myMotion,myObs,myMWS,myAction)\n'
RESET='\t\t_s1_reset_agent(self)\n'
ARMS={'W2N':dict(INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=True,SUPPORT_AMMO_RESERVE=True),
      'W2D':dict(INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True)}
HELPERS=('s1_reference.py','p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','w2_reference.py','s1_adapter.py')


def arm_source(flags):
    return ('"""W2 arm constants: one striker (S1a), incoming-track retargeting (P1) with two assignees per track (D2), the striker ammunition reserve (W1), the support altitude hold (N1, on or off by base) and the support ammunition reserve (W2)."""\n'
            'STRIKERS = 1\nINCOMING_RETARGET = %s\nAMMO_RESERVE = %s\nDUAL_ENGAGE = %s\nSUPPORT_ALTITUDE_HOLD = %s\nSUPPORT_AMMO_RESERVE = %s\n'%(flags['INCOMING_RETARGET'],flags['AMMO_RESERVE'],flags['DUAL_ENGAGE'],flags['SUPPORT_ALTITUDE_HOLD'],flags['SUPPORT_AMMO_RESERVE']))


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
    n1m=read(N1_MANIFEST)['arms']['N1']['members_sha256'];d2m=read(D2_ACTUAL)['members_sha256']
    with zipfile.ZipFile(BASE) as z: base={n:z.read(n) for n in z.namelist()}
    before={n:hashlib.sha256(b).hexdigest() for n,b in base.items()}
    out={}
    for arm,flags in ARMS.items():
        data=dict(base)
        data['R8ContestPyAgentSample01.py']=transform(base['R8ContestPyAgentSample01.py'].decode()).encode()
        for name in HELPERS:data[name]=(HERE/'helpers'/name).read_bytes()
        data['s1_arm.py']=arm_source(flags).encode()
        members={n:hashlib.sha256(b).hexdigest() for n,b in sorted(data.items())}
        # N1候補と違ってよいのは adapter・arm・新モジュールだけ（agent本体・s1/p1/w1/d2/n1_reference・重み・設定は同一bytes）
        differs=sorted(n for n in members if members[n]!=n1m.get(n))
        assert differs==['s1_adapter.py','s1_arm.py','w2_reference.py'],differs
        assert set(members)==set(n1m)|{'w2_reference.py'}
        differs_d2=sorted(n for n in members if members[n]!=d2m.get(n))
        assert differs_d2==['n1_reference.py','s1_adapter.py','s1_arm.py','w2_reference.py'],differs_d2
        dest=HERE/f'{arm}_candidate.zip'
        assert not dest.exists(),'candidate bytes immutable; delete only before any POST'
        with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
            for name,b in sorted(data.items()):
                zi=zipfile.ZipInfo(name,date_time=(2026,11,23,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
        out[arm]=dict(flags=flags,sha256=sha(dest),bytes=dest.stat().st_size,members_sha256=members,differs_from_N1=differs,differs_from_D2=differs_d2)
    save(HERE/'candidate_manifest.json',dict(status='implemented_unqualified',base_zip_sha256=BASE_SHA,base_members_sha256=before,arms=out,
         N1_members_sha256=n1m,D2_members_sha256=d2m,agent_file_bytes_equal_D2=True,s1_p1_w1_d2_n1_reference_bytes_equal_N1=True,added_members=['s1_reference.py','p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','w2_reference.py','s1_adapter.py','s1_arm.py'],
         checkpoint_bytes_unchanged=True,native_verified=False,performance_verified=False,submission_ready=False))


if __name__=='__main__':build()
