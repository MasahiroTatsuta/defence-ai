"""G2Hの提出ZIP（実ZIP7合格、SHA a5a5dace…）へ、T1（高い相手機が近い間だけ突破役を降ろす）の1因子を足した候補ZIPを作る。
- T1：G2Hの提出ZIPと違うのは s1_adapter.py（T1の手順を足しただけ）・s1_arm.py（旗 STRIKER_THREAT_DESCENT=True を足しただけ）と、新しい t1_reference.py だけ。
agent本体・ほかの判断モジュール・重み・設定はG2Hの提出ZIPと同一bytes。設計は experiments/2026-12-05_v3-design/design.md 1章。"""
import ast,hashlib,zipfile
from common import HERE,ROOT,sha,save,read
G2H_ZIP=ROOT/'submissions/learnerr0_g2h_v120_20261204_experimental.zip'
G2H_ZIP7=ROOT/'experiments/2026-12-04_g2h-zip7'
FLAG_LINE='STRIKER_THREAT_DESCENT = True\n'
DOC_OLD='and that guard holding 12,000 m while its own MWS is silent (G2H).'
DOC_NEW=DOC_OLD+' T1: the intervening striker that S3a holds at 12,000 m instead holds 6,000 m (descending at -30 deg) while an unidentified-as-escort track within 80 km and above 6,000 m is visible.'
EXPECTED_DIFF=['s1_adapter.py','s1_arm.py','t1_reference.py']


def members_of(path):
    with zipfile.ZipFile(path) as z:return {n:z.read(n) for n in z.namelist()}


def arm_source(g2h_arm):
    text=g2h_arm.decode()
    assert text.count(DOC_OLD)==1 and 'STRIKER_THREAT_DESCENT' not in text and text.endswith('GUARD_HOLD_ALTITUDE_M = 12000.0\n')
    out=text.replace(DOC_OLD,DOC_NEW)+FLAG_LINE
    t=ast.parse(out)
    flags={n.targets[0].id:ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign)}
    base={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(text).body if isinstance(n,ast.Assign)}
    assert flags==dict(base,STRIKER_THREAT_DESCENT=True)
    return out.encode()


def build():
    a=read(G2H_ZIP7/'actual_zip.json');z7=read(G2H_ZIP7/'analysis.json')
    assert z7['verdict']=='actual_ZIP7_passed' and z7['actual_zip']['sha256']==a['zip_sha256']  # G2H実ZIP7の合格
    assert sha(G2H_ZIP)==a['zip_sha256']
    base=members_of(G2H_ZIP)
    assert {n:hashlib.sha256(b).hexdigest() for n,b in base.items()}==a['members_sha256']
    adapter=(HERE/'helpers'/'s1_adapter.py').read_bytes();ref=(HERE/'helpers'/'t1_reference.py').read_bytes()
    # adapter はG2Hのものへ行を足しただけ（消えた行はdocstringの閉じ1行）
    old=base['s1_adapter.py'].decode().splitlines();new=adapter.decode().splitlines()
    removed=[l for l in old if l not in new];assert removed==['None（またはs1_armに定数が無い）ならS3のadapterと同じ行動・判断を返す。"""'],removed
    # helpers の判断モジュール（adapter・arm・t1以外）は、G2Hの提出ZIPの同名memberと同一bytes
    for p in (HERE/'helpers').glob('*.py'):
        if p.name not in ('s1_adapter.py','s1_arm.py','t1_reference.py'):assert p.name in base and p.read_bytes()==base[p.name],p.name
    data=dict(base);data['s1_adapter.py']=adapter;data['t1_reference.py']=ref;data['s1_arm.py']=arm_source(base['s1_arm.py'])
    members={n:hashlib.sha256(b).hexdigest() for n,b in sorted(data.items())}
    ref_members={n:hashlib.sha256(b).hexdigest() for n,b in base.items()}
    differs=sorted(n for n in members if members[n]!=ref_members.get(n))
    assert differs==EXPECTED_DIFF,differs
    assert set(members)==set(ref_members)|{'t1_reference.py'}
    dest=HERE/'T1_candidate.zip'
    assert not dest.exists(),'candidate bytes immutable; delete only before any POST'
    with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(data.items()):
            zi=zipfile.ZipInfo(name,date_time=(2026,12,5,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
    flags={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(data['s1_arm.py'].decode()).body if isinstance(n,ast.Assign)}
    save(HERE/'candidate_manifest.json',dict(status='implemented_unqualified',G2H_submission_zip_sha256=a['zip_sha256'],
         arms=dict(T1=dict(flags=flags,sha256=sha(dest),bytes=dest.stat().st_size,members_sha256=members,reference_zip=str(G2H_ZIP.relative_to(ROOT)),
                   reference_zip_sha256=a['zip_sha256'],differs_from_reference=differs,added_members=['t1_reference.py'])),
         agent_file_bytes_equal_G2H=True,checkpoint_bytes_unchanged=True,native_verified=False,performance_verified=False,submission_ready=False))


if __name__=='__main__':build()
