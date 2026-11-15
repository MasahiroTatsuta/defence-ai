"""S1a候補（探索・追試で使った16ファイル）を、R0提出ZIPと同じ形式（無圧縮・固定時刻・flat）の提出用ZIPにする。
同じ手順をKaggle側でも実行し、同一SHAになったZIPから展開したAgentで実ZIP7を行う。"""
import ast,hashlib,io,zipfile
from common import HERE,ROOT,read,save,sha
SRC=ROOT/'experiments/2026-11-14_s1-source'
NAME='learnerr0_s1a_v120_20261115_candidate.zip'
DATE=(2026,11,15,0,0,0)
REQUIRED={'getUserAgentClass','getUserAgentModelConfig','isUserAgentSingleAsset','getUserPolicy'}

def make(members,date):
    output=io.BytesIO()
    with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_STORED,allowZip64=False) as z:
        for name,data in sorted(members.items()):
            assert name and '/' not in name and name not in ('.','..')
            info=zipfile.ZipInfo(name,date_time=tuple(date));info.create_system=3
            info.external_attr=0o100644<<16;info.compress_type=zipfile.ZIP_STORED;z.writestr(info,data)
    return output.getvalue()

def build():
    cand=read(SRC/'candidate_manifest.json');arm=cand['arms']['S1a'];source=SRC/'S1a_candidate.zip';assert sha(source)==arm['sha256']
    with zipfile.ZipFile(source) as z:members={n:z.read(n) for n in z.namelist()}
    assert {n:hashlib.sha256(b).hexdigest() for n,b in members.items()}==arm['members_sha256'] and len(members)==16
    # 同じ形式でR0の提出ZIPが1bitも違わず再現できることを先に確認する（形式の取り違え防止）
    r0=ROOT/'submissions/learnerr0_v120_20261112_ready.zip';assert sha(r0)==cand['base_zip_sha256']
    with zipfile.ZipFile(r0) as z:base={n:z.read(n) for n in z.namelist()};r0_date=z.infolist()[0].date_time
    assert hashlib.sha256(make(base,r0_date)).hexdigest()==cand['base_zip_sha256']
    assert all(members[n]==base[n] for n in base if n!='R8ContestPyAgentSample01.py') and set(members)-set(base)=={'s1_reference.py','s1_adapter.py','s1_arm.py'}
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
        recipe='stored, sorted names, fixed date_time, create_system 3, mode 0644 (same recipe reproduces the R0 ready ZIP bit-exactly)',
        from_candidate_zip_sha256=arm['sha256'],base_zip_sha256=cand['base_zip_sha256'],strikers=arm['strikers'],flat_members=16,required_functions=sorted(REQUIRED),
        under_64MiB=True,native_actual_ZIP7_passed=False,selected_for_submission=False))

if __name__=='__main__':build();print(read(HERE/'actual_zip.json'))
