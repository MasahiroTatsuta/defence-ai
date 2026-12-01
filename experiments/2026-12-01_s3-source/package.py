"""実R0 ZIPへ、S1と同じ可逆な2hookと判断モジュールを追加してS3の候補を作る（土台Q2＋(a)突破役の高度12,000m保持＋(b)高度で決める相手護衛への距離の上限）。
agent本体・s1/p1/w1/d2/n1/w2/q1/l1/l2/e1/q2_reference.py はQ2の提出用ZIP（Q2実ZIP7合格）と同一bytes。違うのは s1_adapter.py・s1_arm.py と新しい s3_reference.py だけ。"""
import ast,hashlib,zipfile
from common import HERE,ROOT,sha,save,read
BASE=ROOT/'submissions/learnerr0_v120_20261112_ready.zip'
BASE_SHA='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
Q2_ACTUAL=ROOT/'experiments/2026-11-30_q2-zip7/actual_zip.json'
Q2_ACTUAL_SHA='adb786d8095c51447e6a38a94089b8fdc7cf6661daf05c76ef89e731bd321c36'
SWITCH_TIME_S=630.0  # L2の切り替え時刻（土台、変えない）
HOLD_RANGE_M=40000.0  # E1の距離（土台、変えない）
CLOSING_MIN_MPS=300.0  # Q2の閾値（土台、変えない）
HOLD_ALTITUDE_M=12000.0  # 設計 experiments/2026-12-01_s3-design/design.md 1章 (a)（S2aと同じ値）
HIGH_ALTITUDE_M=10000.0;HIGH_RANGE_M=60000.0;LOW_RANGE_M=40000.0  # 同 (b)
IMPORT='from .s1_adapter import apply_turn as _s1_apply_turn, reset_agent as _s1_reset_agent\n'
HOOK='\t\t\tmyAction=_s1_apply_turn(self,pIdx,parentFullName,myMotion,myObs,myMWS,myAction)\n'
RESET='\t\t_s1_reset_agent(self)\n'
ARMS={'S3':dict(INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,SUPPORT_CLOSING_DISCIPLINE=True,GUARD_STATION=True,GUARD_AFTER_S=SWITCH_TIME_S,ESCORT_RANGE_HOLD=True,STRIKER_CLOSING_DISCIPLINE=True,
               ESCORT_RANGE_BY_ALTITUDE=True,STRIKER_HOLD_ALTITUDE_M=HOLD_ALTITUDE_M)}
HELPERS=('s1_reference.py','p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','w2_reference.py','q1_reference.py','l1_reference.py','l2_reference.py','e1_reference.py','q2_reference.py','s3_reference.py','s1_adapter.py')


def arm_source(flags):
    return ('"""S3 arm constants: one striker (S1a), incoming-track retargeting (P1) with two assignees per track (D2), the striker ammunition reserve (W1), the support altitude hold off (N1 stopped), the support ammunition reserve (W2), the support closing-speed fire discipline (Q1) and one armed support kept 40 km ahead of the own escort (L1) only from the elapsed time GUARD_AFTER_S seconds (L2), no shot at an escort track beyond the range limit (E1) with the limit set by the own altitude (S3b: 60 km at or above 10,000 m, else 40 km), the closing-speed fire discipline for the striker (Q2), and the intervening striker holding 12,000 m (S3a)."""\n'
            'STRIKERS = 1\nINCOMING_RETARGET = %s\nAMMO_RESERVE = %s\nDUAL_ENGAGE = %s\nSUPPORT_ALTITUDE_HOLD = %s\nSUPPORT_AMMO_RESERVE = %s\nSUPPORT_CLOSING_DISCIPLINE = %s\nGUARD_STATION = %s\nGUARD_AFTER_S = %r\nESCORT_RANGE_HOLD = %s\nSTRIKER_CLOSING_DISCIPLINE = %s\nESCORT_RANGE_BY_ALTITUDE = %s\nSTRIKER_HOLD_ALTITUDE_M = %r\n'
            %(flags['INCOMING_RETARGET'],flags['AMMO_RESERVE'],flags['DUAL_ENGAGE'],flags['SUPPORT_ALTITUDE_HOLD'],flags['SUPPORT_AMMO_RESERVE'],flags['SUPPORT_CLOSING_DISCIPLINE'],flags['GUARD_STATION'],flags['GUARD_AFTER_S'],flags['ESCORT_RANGE_HOLD'],flags['STRIKER_CLOSING_DISCIPLINE'],flags['ESCORT_RANGE_BY_ALTITUDE'],flags['STRIKER_HOLD_ALTITUDE_M']))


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
    l2a=read(Q2_ACTUAL);assert l2a['zip_sha256']==Q2_ACTUAL_SHA;l2m=l2a['members_sha256']
    z7=read(Q2_ACTUAL.parent/'analysis.json');assert z7['verdict']=='actual_ZIP7_passed' and z7['actual_zip']['sha256']==Q2_ACTUAL_SHA  # Q2実ZIP7の合格
    assert 'CLOSING_MIN_MPS = %r'%CLOSING_MIN_MPS in (HERE/'helpers'/'q2_reference.py').read_text()
    assert 'HOLD_RANGE_M = %r'%HOLD_RANGE_M in (HERE/'helpers'/'e1_reference.py').read_text()
    src=(HERE/'helpers'/'s3_reference.py').read_text()
    for k,v in (('HOLD_ALTITUDE_M',HOLD_ALTITUDE_M),('HIGH_ALTITUDE_M',HIGH_ALTITUDE_M),('HIGH_RANGE_M',HIGH_RANGE_M),('LOW_RANGE_M',LOW_RANGE_M)):assert '\n%s = %r'%(k,v) in src,k
    assert LOW_RANGE_M==HOLD_RANGE_M
    with zipfile.ZipFile(BASE) as z: base={n:z.read(n) for n in z.namelist()}
    before={n:hashlib.sha256(b).hexdigest() for n,b in base.items()}
    out={}
    for arm,flags in ARMS.items():
        data=dict(base)
        data['R8ContestPyAgentSample01.py']=transform(base['R8ContestPyAgentSample01.py'].decode()).encode()
        for name in HELPERS:data[name]=(HERE/'helpers'/name).read_bytes()
        data['s1_arm.py']=arm_source(flags).encode()
        members={n:hashlib.sha256(b).hexdigest() for n,b in sorted(data.items())}
        # Q2の提出用ZIPと違ってよいのは adapter・arm・S3のモジュールだけ（agent本体・s1/p1/w1/d2/n1/w2/q1/l1/l2/e1/q2_reference・重み・設定は同一bytes）
        differs=sorted(n for n in members if members[n]!=l2m.get(n))
        assert differs==['s1_adapter.py','s1_arm.py','s3_reference.py'],differs
        assert set(members)==set(l2m)|{'s3_reference.py'}
        dest=HERE/f'{arm}_candidate.zip'
        assert not dest.exists(),'candidate bytes immutable; delete only before any POST'
        with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
            for name,b in sorted(data.items()):
                zi=zipfile.ZipInfo(name,date_time=(2026,12,1,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
        out[arm]=dict(flags=flags,sha256=sha(dest),bytes=dest.stat().st_size,members_sha256=members,differs_from_Q2_actual=differs)
    save(HERE/'candidate_manifest.json',dict(status='implemented_unqualified',base_zip_sha256=BASE_SHA,base_members_sha256=before,arms=out,
         Q2_actual_zip_sha256=Q2_ACTUAL_SHA,Q2_actual_members_sha256=l2m,agent_file_bytes_equal_Q2=True,s1_p1_w1_d2_n1_w2_q1_l1_l2_e1_q2_reference_bytes_equal_Q2=True,
         added_members=list(HELPERS)+['s1_arm.py'],checkpoint_bytes_unchanged=True,native_verified=False,performance_verified=False,submission_ready=False))


if __name__=='__main__':build()
