"""EV1（前から来た誘導弾には、機首側へ寄せて回避する）の1因子を足した候補ZIPを2つ作る。土台は探索の設計で1つに決める。
- EVG：G2Hの提出ZIP（実ZIP7合格、SHA a5a5dace…）＋EV1。G2Hの提出ZIPと違うのは s1_adapter.py（T1・EV1の手順を足しただけ）・
  s1_arm.py（旗 EVASION_TOWARD_NOSE=True を足しただけ。T1の旗は無い＝off）と、新しい t1_reference.py（adapterのimportに要る）・ev1_reference.py だけ。
- EVT：T1の候補ZIP（SHA 3df26da3…、V3で実動作を確認）＋EV1。T1の候補ZIPと違うのは s1_adapter.py（EV1の手順を足しただけ）・
  s1_arm.py（旗 EVASION_TOWARD_NOSE=True を足しただけ）と、新しい ev1_reference.py だけ。
- EVL：L2の提出ZIP（実ZIP7合格、SHA 42157d50…、公開の①）＋EV1。L2の提出ZIPと違うのは s1_adapter.py（L2以降の手順〈旗off〉とEV1の手順を足しただけ）・
  s1_arm.py（旗 EVASION_TOWARD_NOSE=True を足しただけ。E1以降の旗は無い＝off）と、新しい e1・q2・s3・g2・t1・ev1 の reference（adapterのimportに要る。T1の候補ZIPと同一bytes）だけ。
agent本体・ほかの判断モジュール・重み・設定は土台と同一bytes。根拠は experiments/2026-12-04_random-trial-mining/result.md 結果1。"""
import ast,hashlib,zipfile
from common import HERE,ROOT,sha,save,read
G2H_ZIP=ROOT/'submissions/learnerr0_g2h_v120_20261204_experimental.zip'
G2H_ZIP7=ROOT/'experiments/2026-12-04_g2h-zip7'
T1_SOURCE=ROOT/'experiments/2026-12-05_t1-source'
T1_ZIP=T1_SOURCE/'T1_candidate.zip'
L2_ZIP=ROOT/'submissions/learnerr0_l2_v120_20261128_experimental.zip'
L2_ZIP7=ROOT/'experiments/2026-11-28_l2-zip7'
FLAG_LINE='EVASION_TOWARD_NOSE = True\n'
DOC_ADD=' EV1: while the own MWS is active and the missile comes from within 45 deg of the nose, the evasion offset turns 45 deg toward the nose.'


def members_of(path):
    with zipfile.ZipFile(path) as z:return {n:z.read(n) for n in z.namelist()}


def flags_of(text):
    return {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(text).body if isinstance(n,ast.Assign)}


def arm_source(base_arm):
    text=base_arm.decode()
    assert 'EVASION_TOWARD_NOSE' not in text and text.count('"""')==2
    first=text.index('"""');end=text.index('"""',first+3)
    out=text[:end]+DOC_ADD+text[end:]+FLAG_LINE
    assert flags_of(out)==dict(flags_of(text),EVASION_TOWARD_NOSE=True)
    return out.encode()


def write_zip(dest,data):
    assert not dest.exists(),'candidate bytes immutable; delete only before any POST'
    with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(data.items()):
            zi=zipfile.ZipInfo(name,date_time=(2026,12,5,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)


def build():
    a=read(G2H_ZIP7/'actual_zip.json');z7=read(G2H_ZIP7/'analysis.json')
    assert z7['verdict']=='actual_ZIP7_passed' and z7['actual_zip']['sha256']==a['zip_sha256']  # G2H実ZIP7の合格
    assert sha(G2H_ZIP)==a['zip_sha256']
    g2h=members_of(G2H_ZIP)
    assert {n:hashlib.sha256(b).hexdigest() for n,b in g2h.items()}==a['members_sha256']
    t1m=read(T1_SOURCE/'candidate_manifest.json')['arms']['T1']
    assert sha(T1_ZIP)==t1m['sha256']=='3df26da3d56f7ab49adaebfcf8c956922dc4bd16f25dc6d6c2efd2cc212551b2'
    t1z=members_of(T1_ZIP)
    b=read(L2_ZIP7/'actual_zip.json');l7=read(L2_ZIP7/'analysis.json')
    assert l7['verdict']=='actual_ZIP7_passed' and l7['actual_zip']['sha256']==b['zip_sha256']  # L2実ZIP7の合格
    assert sha(L2_ZIP)==b['zip_sha256']=='42157d50946da9f0e9930f3e623acd6e4e9945fbaf7070bcc317e772bdd97bc4'
    l2=members_of(L2_ZIP)
    assert {n:hashlib.sha256(x).hexdigest() for n,x in l2.items()}==b['members_sha256']
    # L2とT1の候補ZIPで共通のmember（adapter・arm以外）は同一bytes
    for n in set(l2)&set(t1z):
        if n not in ('s1_adapter.py','s1_arm.py'):assert l2[n]==t1z[n],n
    adapter=(HERE/'helpers'/'s1_adapter.py').read_bytes();ref=(HERE/'helpers'/'ev1_reference.py').read_bytes()
    # adapter はT1のものへ行を足しただけ（消えた行はdocstringの閉じ1行）
    old=t1z['s1_adapter.py'].decode().splitlines();new=adapter.decode().splitlines()
    removed=[l for l in old if l not in new];assert removed==['false（またはs1_armに定数が無い）ならG2Hのadapterと同じ行動・判断を返す。"""'],removed
    # helpers の判断モジュール（adapter・arm・ev1以外）は、T1の候補ZIPの同名memberと同一bytes
    for p in (HERE/'helpers').glob('*.py'):
        if p.name not in ('s1_adapter.py','s1_arm.py','ev1_reference.py'):assert p.name in t1z and p.read_bytes()==t1z[p.name],p.name
    arms={}
    later=['e1_reference.py','g2_reference.py','q2_reference.py','s3_reference.py','t1_reference.py']
    for arm,base,base_name,base_sha,added in (('EVG',g2h,'G2H',a['zip_sha256'],['ev1_reference.py','t1_reference.py']),
                                              ('EVT',t1z,'T1',t1m['sha256'],['ev1_reference.py']),
                                              ('EVL',l2,'L2',b['zip_sha256'],['ev1_reference.py']+later)):
        data=dict(base);data['s1_adapter.py']=adapter;data['ev1_reference.py']=ref;data['s1_arm.py']=arm_source(base['s1_arm.py'])
        for n in added:
            if n!='ev1_reference.py':data[n]=t1z[n]
        members={n:hashlib.sha256(b).hexdigest() for n,b in sorted(data.items())}
        ref_members={n:hashlib.sha256(b).hexdigest() for n,b in base.items()}
        differs=sorted(n for n in members if members[n]!=ref_members.get(n))
        assert differs==sorted(['s1_adapter.py','s1_arm.py']+added),differs
        assert set(members)==set(ref_members)|set(added)
        dest=HERE/f'{arm}_candidate.zip';write_zip(dest,data)
        flags=flags_of(data['s1_arm.py'].decode())
        assert flags['EVASION_TOWARD_NOSE'] is True and flags.get('STRIKER_THREAT_DESCENT',False)==(arm=='EVT')
        if arm=='EVL':assert flags==dict(flags_of(l2['s1_arm.py'].decode()),EVASION_TOWARD_NOSE=True) and flags['GUARD_AFTER_S']==630.0
        arms[arm]=dict(base=base_name,flags=flags,sha256=sha(dest),bytes=dest.stat().st_size,members_sha256=members,reference_zip_sha256=base_sha,
                       differs_from_reference=differs,added_members=sorted(added))
    save(HERE/'candidate_manifest.json',dict(status='implemented_unqualified',G2H_submission_zip_sha256=a['zip_sha256'],T1_candidate_zip_sha256=t1m['sha256'],L2_submission_zip_sha256=b['zip_sha256'],
         arms=arms,agent_file_bytes_equal_base=True,checkpoint_bytes_unchanged=True,native_verified=False,performance_verified=False,submission_ready=False))


if __name__=='__main__':build()
