"""実R0 ZIPへ、S1と同じ可逆な2hookと判断モジュールを追加してG2Hの候補を作る（守り役の高度12,000m保持）。
- G2H：土台S3G（S3の提出ZIPの s1_arm.py の GUARD_AFTER_S だけを0.0にしたもの＝V2の腕S3G）＋守り役の高度保持。S3の提出ZIPと違うのは s1_adapter.py・s1_arm.py と新しい g2_reference.py だけ。
- L1H：土台L1（L1の候補ZIP＝V2の腕L1、Q1＋開始から守り役）＋守り役の高度保持。L1の候補ZIPと違うのは s1_adapter.py・s1_arm.py と、S3系統のadapterが読む
  l2/e1/q2/s3_reference.py（S3の提出ZIPと同一bytes、旗はoffで使わない）と新しい g2_reference.py。
agent本体・s1/p1/w1/d2/n1/w2/q1/l1/l2/e1/q2/s3_reference.py・重み・設定は、それぞれの土台と同一bytes。どちらを次の案にするかはV2の判定（B1・B2・B3）で決める。"""
import ast,hashlib,zipfile
from common import HERE,ROOT,sha,save,read
BASE=ROOT/'submissions/learnerr0_v120_20261112_ready.zip'
BASE_SHA='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
S3_ZIP=ROOT/'submissions/learnerr0_s3_v120_20261202_experimental.zip'
S3_ZIP7=ROOT/'experiments/2026-12-02_s3-zip7'
L1_ZIP=ROOT/'experiments/2026-11-26_l1-source/L1_candidate.zip'
HOLD_ALTITUDE_M=12000.0  # 設計 experiments/2026-12-03_g2-design/design.md 1章（S3(a)の突破役と同じ値）
IMPORT='from .s1_adapter import apply_turn as _s1_apply_turn, reset_agent as _s1_reset_agent\n'
HOOK='\t\t\tmyAction=_s1_apply_turn(self,pIdx,parentFullName,myMotion,myObs,myMWS,myAction)\n'
RESET='\t\t_s1_reset_agent(self)\n'
S3_FLAGS=dict(INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,SUPPORT_CLOSING_DISCIPLINE=True,GUARD_STATION=True,GUARD_AFTER_S=630.0,
              ESCORT_RANGE_HOLD=True,STRIKER_CLOSING_DISCIPLINE=True,ESCORT_RANGE_BY_ALTITUDE=True,STRIKER_HOLD_ALTITUDE_M=12000.0)
L1_FLAGS=dict(INCOMING_RETARGET=True,AMMO_RESERVE=True,DUAL_ENGAGE=True,SUPPORT_ALTITUDE_HOLD=False,SUPPORT_AMMO_RESERVE=True,SUPPORT_CLOSING_DISCIPLINE=True,GUARD_STATION=True,GUARD_AFTER_S=None,
              ESCORT_RANGE_HOLD=False,STRIKER_CLOSING_DISCIPLINE=False,ESCORT_RANGE_BY_ALTITUDE=False,STRIKER_HOLD_ALTITUDE_M=None)
ARMS={'G2H':dict(S3_FLAGS,GUARD_AFTER_S=0.0,GUARD_HOLD_ALTITUDE_M=HOLD_ALTITUDE_M),
      'L1H':dict(L1_FLAGS,GUARD_HOLD_ALTITUDE_M=HOLD_ALTITUDE_M)}
ORDER=('INCOMING_RETARGET','AMMO_RESERVE','DUAL_ENGAGE','SUPPORT_ALTITUDE_HOLD','SUPPORT_AMMO_RESERVE','SUPPORT_CLOSING_DISCIPLINE','GUARD_STATION','GUARD_AFTER_S',
       'ESCORT_RANGE_HOLD','STRIKER_CLOSING_DISCIPLINE','ESCORT_RANGE_BY_ALTITUDE','STRIKER_HOLD_ALTITUDE_M','GUARD_HOLD_ALTITUDE_M')
DOC={'G2H':'G2H arm constants: the S3 rules (one striker S1a, P1 with D2, W1, N1 off, W2, Q1, E1 with the S3b altitude-dependent escort range, Q2 and the S3a striker altitude hold) with one armed support kept 40 km ahead of the own escort (L1) from the start (GUARD_AFTER_S 0.0, the V2 arm S3G), and that guard holding 12,000 m while its own MWS is silent (G2H).',
     'L1H':'L1H arm constants: one striker (S1a), incoming-track retargeting (P1) with two assignees per track (D2), the striker ammunition reserve (W1), the support altitude hold off (N1 stopped), the support ammunition reserve (W2), the support closing-speed fire discipline (Q1), one armed support kept 40 km ahead of the own escort (L1) from the start, and that guard holding 12,000 m while its own MWS is silent (G2H). E1, Q2 and S3 are off.'}
HELPERS=('s1_reference.py','p1_reference.py','w1_reference.py','d2_reference.py','n1_reference.py','w2_reference.py','q1_reference.py','l1_reference.py','l2_reference.py','e1_reference.py','q2_reference.py','s3_reference.py','g2_reference.py','s1_adapter.py')
EXPECTED_DIFF={'G2H':(S3_ZIP,['g2_reference.py','s1_adapter.py','s1_arm.py'],{'g2_reference.py'}),
               'L1H':(L1_ZIP,['e1_reference.py','g2_reference.py','l2_reference.py','q2_reference.py','s1_adapter.py','s1_arm.py','s3_reference.py'],
                      {'e1_reference.py','g2_reference.py','l2_reference.py','q2_reference.py','s3_reference.py'})}


def arm_source(arm):
    flags=ARMS[arm];assert tuple(flags)==ORDER or set(flags)==set(ORDER)
    return '"""%s"""\nSTRIKERS = 1\n'%DOC[arm]+''.join('%s = %r\n'%(k,flags[k]) for k in ORDER)


def transform(source):
    assert source.count('myAction=action[pIdx]\n') == 1 and source.count('def validate(self):\n') == 1
    result=IMPORT+source.replace('myAction=action[pIdx]\n','myAction=action[pIdx]\n'+HOOK).replace('def validate(self):\n','def validate(self):\n'+RESET)
    ast.parse(result,feature_version=(3,10))
    assert restore(result)==source
    return result


def restore(source):
    assert source.startswith(IMPORT) and source.count(HOOK)==1 and source.count(RESET)==1
    return source.removeprefix(IMPORT).replace(HOOK,'').replace(RESET,'')


def members_of(path):
    with zipfile.ZipFile(path) as z:return {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}


def build():
    a=read(S3_ZIP7/'actual_zip.json');z7=read(S3_ZIP7/'analysis.json')
    assert z7['verdict']=='actual_ZIP7_passed' and z7['actual_zip']['sha256']==a['zip_sha256']  # S3実ZIP7の合格
    S3_ZIP_SHA=a['zip_sha256']
    assert sha(BASE)==BASE_SHA and sha(S3_ZIP)==S3_ZIP_SHA and members_of(S3_ZIP)==a['members_sha256']
    src=(HERE/'helpers'/'g2_reference.py').read_text()
    assert '\nHOLD_ALTITUDE_M = %r'%HOLD_ALTITUDE_M in src
    with zipfile.ZipFile(BASE) as z: base={n:z.read(n) for n in z.namelist()}
    out={}
    for arm in ARMS:
        data=dict(base)
        data['R8ContestPyAgentSample01.py']=transform(base['R8ContestPyAgentSample01.py'].decode()).encode()
        for name in HELPERS:data[name]=(HERE/'helpers'/name).read_bytes()
        data['s1_arm.py']=arm_source(arm).encode()
        members={n:hashlib.sha256(b).hexdigest() for n,b in sorted(data.items())}
        ref_path,want_diff,added=EXPECTED_DIFF[arm];ref=members_of(ref_path)
        differs=sorted(n for n in members if members[n]!=ref.get(n))
        assert differs==want_diff,(arm,differs)
        assert set(members)==set(ref)|added,(arm,sorted(set(members)^set(ref)))
        # S3系統の判断モジュールは、S3の提出ZIPと同一bytes（G2H・L1Hとも。L1Hでは旗offで読むだけ）
        s3m=members_of(S3_ZIP)
        for name in ('l2_reference.py','e1_reference.py','q2_reference.py','s3_reference.py','R8ContestPyAgentSample01.py'):assert members[name]==s3m[name],(arm,name)
        dest=HERE/f'{arm}_candidate.zip'
        assert not dest.exists(),'candidate bytes immutable; delete only before any POST'
        with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
            for name,b in sorted(data.items()):
                zi=zipfile.ZipInfo(name,date_time=(2026,12,3,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
        out[arm]=dict(flags=ARMS[arm],sha256=sha(dest),bytes=dest.stat().st_size,members_sha256=members,reference_zip=str(ref_path.relative_to(ROOT)),
                      reference_zip_sha256=sha(ref_path),differs_from_reference=differs,added_members=sorted(added))
    save(HERE/'candidate_manifest.json',dict(status='implemented_unqualified',base_zip_sha256=BASE_SHA,S3_submission_zip_sha256=S3_ZIP_SHA,arms=out,
         agent_file_bytes_equal_S3=True,checkpoint_bytes_unchanged=True,native_verified=False,performance_verified=False,submission_ready=False))


if __name__=='__main__':build()
