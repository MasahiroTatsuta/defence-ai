"""S3候補（探索540・独立追試720で使った27ファイル、experiments/2026-12-01_s3-source/S3_candidate.zip）を、R0・S1a・P1・W1・D2・W2・Q1・L2・E1・Q2の提出ZIPと同じ形式（無圧縮・名前順・固定時刻・flat）の提出用ZIPにする。
同じ手順をKaggle側でも実行し、同一SHAになったZIPから展開したAgentで実ZIP7を行う。"""
import ast,hashlib,io,zipfile
from common import HERE,ROOT,read,save,sha
SRC=ROOT/'experiments/2026-12-01_s3-source'
NAME='learnerr0_s3_v120_20261202_candidate.zip'
DATE=(2026,12,2,0,0,0)
REQUIRED={'getUserAgentClass','getUserAgentModelConfig','isUserAgentSingleAsset','getUserPolicy'}

def make(members,date):
    output=io.BytesIO()
    with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_STORED,allowZip64=False) as z:
        for name,data in sorted(members.items()):
            assert name and '/' not in name and name not in ('.','..')
            info=zipfile.ZipInfo(name,date_time=tuple(date));info.create_system=3
            info.external_attr=0o100644<<16;info.compress_type=zipfile.ZIP_STORED;z.writestr(info,data)
    return output.getvalue()

def members_of(path):
    with zipfile.ZipFile(path) as z:return {n:z.read(n) for n in z.namelist()},z.infolist()[0].date_time

def build():
    cand=read(SRC/'candidate_manifest.json');arm=cand['arms']['S3'];source=SRC/'S3_candidate.zip';assert sha(source)==arm['sha256']
    assert read(SRC/'local_checks.json')['status']=='passed'
    members,_=members_of(source)
    assert {n:hashlib.sha256(b).hexdigest() for n,b in members.items()}==arm['members_sha256'] and len(members)==27
    # 同じ形式でR0・S1a・P1・W1・D2・W2・Q1・L2・E1・Q2の提出ZIPが1bitも違わず再現できることを先に確認する（形式の取り違え防止）
    for path,want in ((ROOT/'submissions/learnerr0_v120_20261112_ready.zip',cand['base_zip_sha256']),
                      (ROOT/'submissions/learnerr0_s1a_v120_20261115_experimental.zip',read(ROOT/'experiments/2026-11-15_s1a-zip7/actual_zip.json')['zip_sha256']),
                      (ROOT/'submissions/learnerr0_p1_v120_20261120_experimental.zip',read(ROOT/'experiments/2026-11-20_p1-zip7/actual_zip.json')['zip_sha256']),
                      (ROOT/'submissions/learnerr0_w1_v120_20261121_experimental.zip',read(ROOT/'experiments/2026-11-20_w1-zip7/actual_zip.json')['zip_sha256']),
                      (ROOT/'submissions/learnerr0_d2_v120_20261122_experimental.zip',read(ROOT/'experiments/2026-11-22_d2-zip7/actual_zip.json')['zip_sha256']),
                      (ROOT/'submissions/learnerr0_w2_v120_20261124_experimental.zip',read(ROOT/'experiments/2026-11-24_w2-zip7/actual_zip.json')['zip_sha256']),
                      (ROOT/'submissions/learnerr0_q1_v120_20261125_experimental.zip',read(ROOT/'experiments/2026-11-25_q1-zip7/actual_zip.json')['zip_sha256']),
                      (ROOT/'submissions/learnerr0_l2_v120_20261128_experimental.zip',read(ROOT/'experiments/2026-11-28_l2-zip7/actual_zip.json')['zip_sha256']),
                      (ROOT/'submissions/learnerr0_e1_v120_20261129_experimental.zip',read(ROOT/'experiments/2026-11-29_e1-zip7/actual_zip.json')['zip_sha256']),
                      (ROOT/'submissions/learnerr0_q2_v120_20261130_experimental.zip',read(ROOT/'experiments/2026-11-30_q2-zip7/actual_zip.json')['zip_sha256'])):
        assert sha(path)==want;m,d=members_of(path);assert hashlib.sha256(make(m,d)).hexdigest()==want,path
    q2,_=members_of(ROOT/'submissions/learnerr0_q2_v120_20261130_experimental.zip')
    # Q2の提出ZIPとの差は、S3の参照（s3_reference.py）の追加と、adapter・armだけ
    assert set(members)-set(q2)=={'s3_reference.py'} and set(q2)<=set(members)
    assert sorted(n for n in q2 if q2[n]!=members[n])==['s1_adapter.py','s1_arm.py']
    tree=ast.parse(members['__init__.py'].decode(),feature_version=(3,10))
    assert REQUIRED<={n.name for n in tree.body if isinstance(n,ast.FunctionDef)}
    for n in ('args.json','config.json'):assert n in members
    data=make(members,DATE);assert len(data)<64*1024**2
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        assert z.testzip() is None and sorted(z.namelist())==sorted(members) and all(i.compress_type==zipfile.ZIP_STORED for i in z.infolist())
        assert all(z.read(n)==members[n] for n in members)
    dest=HERE/NAME;assert not dest.exists(),'actual ZIP bytes are immutable once created'
    dest.write_bytes(data)
    save(HERE/'actual_zip.json',dict(status='actual_ZIP_created_unqualified',name=NAME,zip_sha256=sha(dest),bytes=len(data),date_time=list(DATE),members_sha256=arm['members_sha256'],
        recipe='stored, sorted names, fixed date_time, create_system 3, mode 0644 (same recipe reproduces the R0, S1a, P1, W1, D2, W2, Q1, L2, E1 and Q2 submission ZIPs bit-exactly)',
        from_candidate_zip_sha256=arm['sha256'],base_zip_sha256=cand['base_zip_sha256'],flags=arm['flags'],strikers=1,flat_members=27,required_functions=sorted(REQUIRED),
        under_64MiB=True,native_actual_ZIP7_passed=False,selected_for_submission=False))

if __name__=='__main__':build();print(read(HERE/'actual_zip.json'))
