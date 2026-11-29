"""実R0 ZIPへ、S1と同じ可逆な2hookと判断モジュールを追加してQ2の候補を作る（土台E1＋突破役の接近速度の射撃規律）。
agent本体・s1/p1/w1/d2/n1/w2/q1/l1/l2/e1_reference.py はE1の提出用ZIP（E1実ZIP7合格）と同一bytes。違うのは s1_adapter.py・s1_arm.py と新しい q2_reference.py だけ。"""
import ast,hashlib,zipfile
from common import HERE,ROOT,sha,save,read
BASE=ROOT/'submissions/learnerr0_v120_20261112_ready.zip'
BASE_SHA='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
E1_ACTUAL=ROOT/'experiments/2026-11-29_e1-zip7/actual_zip.json'
E1_ACTUAL_SHA='e1dc7aa3b3b5c1c68e5d2521591ee7214dd9cc14208c3f7713a13e00af892c9c'
SWITCH_TIME_S=630.0  # L2の切り替え時刻（土台、変えない）
HOLD_RANGE_M=40000.0  # E1の距離（土台、変えない）
CLOSING_MIN_MPS=300.0  # 設計 experiments/2026-11-30_q2-design/design.md 1章（Q1と同じ値）
IMPORT='from .s1_adapter import apply_turn as _s1_apply_turn, reset_agent as _s1_reset_agent\n'
HOOK='\t\t\tmyAction=_s1_apply_turn(self,pIdx,parentFullName,myMotion,myObs,myMWS,myAction)\n'
RESET='\t\t_s1_reset_agent(self)\n'
ARMS={'Q2':dict(INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,SUPPORT_CLOSING_DISCIPLINE=True,GUARD_STATION=True,GUARD_AFTER_S=SWITCH_TIME_S,ESCORT_RANGE_HOLD=True,STRIKER_CLOSING_DISCIPLINE=True)}
HELPERS=('s1_reference.py','p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','w2_reference.py','q1_reference.py','l1_reference.py','l2_reference.py','e1_reference.py','q2_reference.py','s1_adapter.py')


def arm_source(flags):
    return ('"""Q2 arm constants: one striker (S1a), incoming-track retargeting (P1) with two assignees per track (D2), the striker ammunition reserve (W1), the support altitude hold off (N1 stopped), the support ammunition reserve (W2), the support closing-speed fire discipline (Q1) and one armed support kept 40 km ahead of the own escort (L1) only from the elapsed time GUARD_AFTER_S seconds (L2), no shot at an escort track beyond 40 km (E1), and the closing-speed fire discipline for the striker (Q2)."""\n'
            'STRIKERS = 1\nINCOMING_RETARGET = %s\nAMMO_RESERVE = %s\nDUAL_ENGAGE = %s\nSUPPORT_ALTITUDE_HOLD = %s\nSUPPORT_AMMO_RESERVE = %s\nSUPPORT_CLOSING_DISCIPLINE = %s\nGUARD_STATION = %s\nGUARD_AFTER_S = %r\nESCORT_RANGE_HOLD = %s\nSTRIKER_CLOSING_DISCIPLINE = %s\n'
            %(flags['INCOMING_RETARGET'],flags['AMMO_RESERVE'],flags['DUAL_ENGAGE'],flags['SUPPORT_ALTITUDE_HOLD'],flags['SUPPORT_AMMO_RESERVE'],flags['SUPPORT_CLOSING_DISCIPLINE'],flags['GUARD_STATION'],flags['GUARD_AFTER_S'],flags['ESCORT_RANGE_HOLD'],flags['STRIKER_CLOSING_DISCIPLINE']))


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
    l2a=read(E1_ACTUAL);assert l2a['zip_sha256']==E1_ACTUAL_SHA;l2m=l2a['members_sha256']
    src=(HERE/'helpers'/'q2_reference.py').read_text();assert 'CLOSING_MIN_MPS = %r'%CLOSING_MIN_MPS in src
    assert 'HOLD_RANGE_M = %r'%HOLD_RANGE_M in (HERE/'helpers'/'e1_reference.py').read_text()
    with zipfile.ZipFile(BASE) as z: base={n:z.read(n) for n in z.namelist()}
    before={n:hashlib.sha256(b).hexdigest() for n,b in base.items()}
    out={}
    for arm,flags in ARMS.items():
        data=dict(base)
        data['R8ContestPyAgentSample01.py']=transform(base['R8ContestPyAgentSample01.py'].decode()).encode()
        for name in HELPERS:data[name]=(HERE/'helpers'/name).read_bytes()
        data['s1_arm.py']=arm_source(flags).encode()
        members={n:hashlib.sha256(b).hexdigest() for n,b in sorted(data.items())}
        # E1の提出用ZIPと違ってよいのは adapter・arm・Q2のモジュールだけ（agent本体・s1/p1/w1/d2/n1/w2/q1/l1/l2/e1_reference・重み・設定は同一bytes）
        differs=sorted(n for n in members if members[n]!=l2m.get(n))
        assert differs==['q2_reference.py','s1_adapter.py','s1_arm.py'],differs
        assert set(members)==set(l2m)|{'q2_reference.py'}
        dest=HERE/f'{arm}_candidate.zip'
        assert not dest.exists(),'candidate bytes immutable; delete only before any POST'
        with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
            for name,b in sorted(data.items()):
                zi=zipfile.ZipInfo(name,date_time=(2026,11,30,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
        out[arm]=dict(flags=flags,sha256=sha(dest),bytes=dest.stat().st_size,members_sha256=members,differs_from_E1_actual=differs)
    save(HERE/'candidate_manifest.json',dict(status='implemented_unqualified',base_zip_sha256=BASE_SHA,base_members_sha256=before,arms=out,
         E1_actual_zip_sha256=E1_ACTUAL_SHA,E1_actual_members_sha256=l2m,agent_file_bytes_equal_E1=True,s1_p1_w1_d2_n1_w2_q1_l1_l2_e1_reference_bytes_equal_E1=True,
         added_members=list(HELPERS)+['s1_arm.py'],checkpoint_bytes_unchanged=True,native_verified=False,performance_verified=False,submission_ready=False))


if __name__=='__main__':build()
