"""E2（相手護衛への射撃の上限を、E1の40kmから30kmへ縮める）の1因子を足した候補ZIPを2つ作る。根拠は experiments/2026-12-04_random-trial-mining/result.md 結果2。
- E2L：L2の提出ZIP（実ZIP7合格、SHA 42157d50…、公開の①）＋E2。L2の提出ZIPと違うのは s1_adapter.py（EVLのadapterにE2の分岐を足しただけ）・
  s1_arm.py（旗 ESCORT_RANGE_HOLD=True と定数 ESCORT_RANGE_M=30000.0 を足しただけ。ほかの E1 以降の旗は無い＝off）と、
  adapterのimportに要る reference 6つ（e1・q2・s3・g2・t1・ev1。EVLの候補ZIPと同一bytes）だけ。
- E2V：EVLの候補ZIP（L2＋EV1、SHA 9ec34534…）＋E2。EVLの候補ZIPと違うのは s1_adapter.py・s1_arm.py（同じ2行を足しただけ）だけ。
  EVLが探索・追試を通ったときに、EV1とE2を重ねた候補として使う（この準備の時点では使わない）。
agent本体・ほかの判断モジュール・重み・設定は土台と同一bytes。"""
import ast,hashlib,zipfile
from common import HERE,ROOT,sha,save,read
L2_ZIP=ROOT/'submissions/learnerr0_l2_v120_20261128_experimental.zip'
L2_ZIP7=ROOT/'experiments/2026-11-28_l2-zip7'
EV1_SOURCE=ROOT/'experiments/2026-12-05_ev1-source'
EVL_ZIP=EV1_SOURCE/'EVL_candidate.zip'
FLAG_LINES='ESCORT_RANGE_HOLD = True\nESCORT_RANGE_M = 30000.0\n'
DOC_ADD=' E2: target 0 on an escort track farther than 30 km (3D), at any altitude (the E1 step with a 30 km limit).'
REMOVED=['false（またはs1_armに定数が無い）ならT1のadapter（旗の値ごと）と同じ行動・判断を返す。"""']


def members_of(path):
    with zipfile.ZipFile(path) as z:return {n:z.read(n) for n in z.namelist()}


def flags_of(text):
    return {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(text).body if isinstance(n,ast.Assign)}


def arm_source(base_arm):
    text=base_arm.decode()
    assert 'ESCORT_RANGE_M' not in text and 'ESCORT_RANGE_HOLD' not in text and text.count('"""')==2
    first=text.index('"""');end=text.index('"""',first+3)
    out=text[:end]+DOC_ADD+text[end:]+FLAG_LINES
    assert flags_of(out)==dict(flags_of(text),ESCORT_RANGE_HOLD=True,ESCORT_RANGE_M=30000.0)
    return out.encode()


def write_zip(dest,data):
    assert not dest.exists(),'candidate bytes immutable; delete only before any POST'
    with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(data.items()):
            zi=zipfile.ZipInfo(name,date_time=(2026,12,5,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)


def build():
    b=read(L2_ZIP7/'actual_zip.json');l7=read(L2_ZIP7/'analysis.json')
    assert l7['verdict']=='actual_ZIP7_passed' and l7['actual_zip']['sha256']==b['zip_sha256']  # L2実ZIP7の合格
    assert sha(L2_ZIP)==b['zip_sha256']=='42157d50946da9f0e9930f3e623acd6e4e9945fbaf7070bcc317e772bdd97bc4'
    l2=members_of(L2_ZIP)
    assert {n:hashlib.sha256(x).hexdigest() for n,x in l2.items()}==b['members_sha256']
    evm=read(EV1_SOURCE/'candidate_manifest.json')['arms']['EVL']
    assert sha(EVL_ZIP)==evm['sha256']=='9ec34534f3cae56dac837a57726a91162d5313b7a330a99774aef47aeb8426d8'
    for n in ('local_checks.json','l2_base_checks.json','verify_checks.json'):assert read(EV1_SOURCE/n)['status']=='passed',n
    evl=members_of(EVL_ZIP)
    adapter=(HERE/'helpers'/'s1_adapter.py').read_bytes()
    # adapter はEVLのものへ行を足しただけ（消えた行はdocstringの閉じ1行）
    old=evl['s1_adapter.py'].decode().splitlines();new=adapter.decode().splitlines()
    removed=[l for l in old if l not in new];assert removed==REMOVED,removed
    # helpers の判断モジュール（adapter・arm以外）は、EVLの候補ZIPの同名memberと同一bytes
    for p in (HERE/'helpers').glob('*.py'):
        if p.name not in ('s1_adapter.py','s1_arm.py'):assert p.name in evl and p.read_bytes()==evl[p.name],p.name
    later=['e1_reference.py','ev1_reference.py','g2_reference.py','q2_reference.py','s3_reference.py','t1_reference.py']
    arms={}
    for arm,base,base_name,base_sha,added in (('E2L',l2,'L2',b['zip_sha256'],later),('E2V',evl,'EVL',evm['sha256'],[])):
        data=dict(base);data['s1_adapter.py']=adapter;data['s1_arm.py']=arm_source(base['s1_arm.py'])
        for n in added:data[n]=evl[n]
        members={n:hashlib.sha256(x).hexdigest() for n,x in sorted(data.items())}
        ref_members={n:hashlib.sha256(x).hexdigest() for n,x in base.items()}
        differs=sorted(n for n in members if members[n]!=ref_members.get(n))
        assert differs==sorted(['s1_adapter.py','s1_arm.py']+added),differs
        assert set(members)==set(ref_members)|set(added)
        dest=HERE/f'{arm}_candidate.zip';write_zip(dest,data)
        flags=flags_of(data['s1_arm.py'].decode())
        assert flags['ESCORT_RANGE_HOLD'] is True and flags['ESCORT_RANGE_M']==30000.0 and 'ESCORT_RANGE_BY_ALTITUDE' not in flags
        if arm=='E2L':assert flags==dict(flags_of(l2['s1_arm.py'].decode()),ESCORT_RANGE_HOLD=True,ESCORT_RANGE_M=30000.0) and flags['GUARD_AFTER_S']==630.0
        else:assert flags==dict(flags_of(evl['s1_arm.py'].decode()),ESCORT_RANGE_HOLD=True,ESCORT_RANGE_M=30000.0) and flags['EVASION_TOWARD_NOSE'] is True
        assert data['R8ContestPyAgentSample01.py']==l2['R8ContestPyAgentSample01.py'] and data['model.pth']==l2['model.pth']
        arms[arm]=dict(base=base_name,flags=flags,sha256=sha(dest),bytes=dest.stat().st_size,members_sha256=members,reference_zip_sha256=base_sha,
                       differs_from_reference=differs,added_members=sorted(added))
    save(HERE/'candidate_manifest.json',dict(status='implemented_unqualified',L2_submission_zip_sha256=b['zip_sha256'],EVL_candidate_zip_sha256=evm['sha256'],
         arms=arms,agent_file_bytes_equal_base=True,checkpoint_bytes_unchanged=True,native_verified=False,performance_verified=False,submission_ready=False))
    print({k:(v['sha256'][:12],v['bytes'],v['differs_from_reference']) for k,v in arms.items()})


if __name__=='__main__':build()
