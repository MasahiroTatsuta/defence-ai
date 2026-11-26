"""実R0 ZIPへ、S1と同じ可逆な2hookと判断モジュールを追加してL2の候補を作る（土台Q1＋L1の守りを試合の時刻630秒以降だけ）。
agent本体・s1/p1/w1/d2/n1/w2/q1_reference.py はQ1の提出用ZIP（Q1実ZIP7合格）と同一bytes、l1_reference.py はL1の候補ZIPと同一bytes。
違うのは s1_adapter.py・s1_arm.py と l1_reference.py・新しい l2_reference.py だけ。"""
import ast,hashlib,zipfile
from common import HERE,ROOT,sha,save,read
BASE=ROOT/'submissions/learnerr0_v120_20261112_ready.zip'
BASE_SHA='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
Q1_ACTUAL=ROOT/'experiments/2026-11-25_q1-zip7/actual_zip.json'
Q1_ACTUAL_SHA='5a4cd865f78d0647f683228d3a2348d18d0d2899cdb69035c467767728bb00a1'
L1_MANIFEST=ROOT/'experiments/2026-11-26_l1-source/candidate_manifest.json'
L1_SHA='289ece1e'
SWITCH_TIME_S=630.0  # 設計 experiments/2026-11-26_l2-design/design.md 1章
IMPORT='from .s1_adapter import apply_turn as _s1_apply_turn, reset_agent as _s1_reset_agent\n'
HOOK='\t\t\tmyAction=_s1_apply_turn(self,pIdx,parentFullName,myMotion,myObs,myMWS,myAction)\n'
RESET='\t\t_s1_reset_agent(self)\n'
ARMS={'L2':dict(INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,SUPPORT_CLOSING_DISCIPLINE=True,GUARD_STATION=True,GUARD_AFTER_S=SWITCH_TIME_S)}
HELPERS=('s1_reference.py','p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','w2_reference.py','q1_reference.py','l1_reference.py','l2_reference.py','s1_adapter.py')


def arm_source(flags):
    return ('"""L2 arm constants: one striker (S1a), incoming-track retargeting (P1) with two assignees per track (D2), the striker ammunition reserve (W1), the support altitude hold off (N1 stopped), the support ammunition reserve (W2), the support closing-speed fire discipline (Q1) and one armed support kept 40 km ahead of the own escort (L1) only from the elapsed time GUARD_AFTER_S seconds (L2)."""\n'
            'STRIKERS = 1\nINCOMING_RETARGET = %s\nAMMO_RESERVE = %s\nDUAL_ENGAGE = %s\nSUPPORT_ALTITUDE_HOLD = %s\nSUPPORT_AMMO_RESERVE = %s\nSUPPORT_CLOSING_DISCIPLINE = %s\nGUARD_STATION = %s\nGUARD_AFTER_S = %r\n'
            %(flags['INCOMING_RETARGET'],flags['AMMO_RESERVE'],flags['DUAL_ENGAGE'],flags['SUPPORT_ALTITUDE_HOLD'],flags['SUPPORT_AMMO_RESERVE'],flags['SUPPORT_CLOSING_DISCIPLINE'],flags['GUARD_STATION'],flags['GUARD_AFTER_S']))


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
    q1a=read(Q1_ACTUAL);assert q1a['zip_sha256']==Q1_ACTUAL_SHA;q1m=q1a['members_sha256']
    l1m=read(L1_MANIFEST)['arms']['L1'];assert l1m['sha256'].startswith(L1_SHA)
    assert sha(HERE/'helpers'/'l1_reference.py')==l1m['members_sha256']['l1_reference.py']  # L1の規則はbytes不変
    src=(HERE/'helpers'/'l2_reference.py').read_text()
    assert 'SWITCH_TIME_S = %r'%SWITCH_TIME_S in src
    with zipfile.ZipFile(BASE) as z: base={n:z.read(n) for n in z.namelist()}
    before={n:hashlib.sha256(b).hexdigest() for n,b in base.items()}
    out={}
    for arm,flags in ARMS.items():
        data=dict(base)
        data['R8ContestPyAgentSample01.py']=transform(base['R8ContestPyAgentSample01.py'].decode()).encode()
        for name in HELPERS:data[name]=(HERE/'helpers'/name).read_bytes()
        data['s1_arm.py']=arm_source(flags).encode()
        members={n:hashlib.sha256(b).hexdigest() for n,b in sorted(data.items())}
        # Q1の提出用ZIPと違ってよいのは adapter・arm・L1/L2のモジュールだけ（agent本体・s1/p1/w1/d2/n1/w2/q1_reference・重み・設定は同一bytes）
        differs=sorted(n for n in members if members[n]!=q1m.get(n))
        assert differs==['l1_reference.py','l2_reference.py','s1_adapter.py','s1_arm.py'],differs
        assert set(members)==set(q1m)|{'l1_reference.py','l2_reference.py'}
        assert members['l1_reference.py']==l1m['members_sha256']['l1_reference.py']
        dest=HERE/f'{arm}_candidate.zip'
        assert not dest.exists(),'candidate bytes immutable; delete only before any POST'
        with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
            for name,b in sorted(data.items()):
                zi=zipfile.ZipInfo(name,date_time=(2026,11,27,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
        out[arm]=dict(flags=flags,sha256=sha(dest),bytes=dest.stat().st_size,members_sha256=members,differs_from_Q1_actual=differs,l1_reference_bytes_equal_L1_candidate=True)
    save(HERE/'candidate_manifest.json',dict(status='implemented_unqualified',base_zip_sha256=BASE_SHA,base_members_sha256=before,arms=out,
         Q1_actual_zip_sha256=Q1_ACTUAL_SHA,Q1_actual_members_sha256=q1m,agent_file_bytes_equal_Q1=True,s1_p1_w1_d2_n1_w2_q1_reference_bytes_equal_Q1=True,
         added_members=['s1_reference.py','p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','w2_reference.py','q1_reference.py','l1_reference.py','l2_reference.py','s1_adapter.py','s1_arm.py'],
         checkpoint_bytes_unchanged=True,native_verified=False,performance_verified=False,submission_ready=False))


if __name__=='__main__':build()
