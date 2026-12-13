"""LCD候補（探索660・独立追試880で使った35ファイル、experiments/2026-12-13_lcd-source/LCD_candidate.zip）を、R0〜LCの提出ZIPと同じ形式（無圧縮・名前順・固定時刻・flat）の提出用ZIPにする。
同じ手順をKaggle側でも実行し、同一SHAになったZIPから展開したAgentで実ZIP7を行う（experiments/2026-12-10_lc-zip7/package_actual.py と同じ手順）。"""
import ast,hashlib,io,zipfile
from common import HERE,ROOT,read,save,sha
SRC=ROOT/'experiments/2026-12-13_lcd-source'
NAME='learnerr0_lcd_v120_20261213_candidate.zip'
DATE=(2026,12,13,0,0,0)
REQUIRED={'getUserAgentClass','getUserAgentModelConfig','isUserAgentSingleAsset','getUserPolicy'}
PREVIOUS_ZIP7={'learnerr0_s1a_v120_20261115_experimental.zip':'2026-11-15_s1a-zip7','learnerr0_p1_v120_20261120_experimental.zip':'2026-11-20_p1-zip7',
    'learnerr0_w1_v120_20261121_experimental.zip':'2026-11-20_w1-zip7','learnerr0_d2_v120_20261122_experimental.zip':'2026-11-22_d2-zip7',
    'learnerr0_w2_v120_20261124_experimental.zip':'2026-11-24_w2-zip7','learnerr0_q1_v120_20261125_experimental.zip':'2026-11-25_q1-zip7',
    'learnerr0_l2_v120_20261128_experimental.zip':'2026-11-28_l2-zip7','learnerr0_e1_v120_20261129_experimental.zip':'2026-11-29_e1-zip7',
    'learnerr0_q2_v120_20261130_experimental.zip':'2026-11-30_q2-zip7','learnerr0_s3_v120_20261202_experimental.zip':'2026-12-02_s3-zip7',
    'learnerr0_g2h_v120_20261204_experimental.zip':'2026-12-04_g2h-zip7','learnerr0_lc_v120_20261210_experimental.zip':'2026-12-10_lc-zip7',
    'learnerr0_lcr_v120_20261212_experimental.zip':'2026-12-12_lcr-zip7'}
LC_SUBMISSION='learnerr0_lc_v120_20261210_experimental.zip'
# LC の提出ZIPとの違い（LCD = LC＋HG＋HR＋上昇の遅れ：LCR と同じ4ファイル。上昇の遅れは hr_reference.py・s1_adapter.py・s1_arm.py の中）
DIFFERS=['hg_reference.py','hr_reference.py','s1_adapter.py','s1_arm.py']
LCR_SUBMISSION='learnerr0_lcr_v120_20261212_experimental.zip'
# LCR の提出ZIPとの違い（LCD = LCR＋上昇の遅れ：lcd-source の candidate_manifest の differs_from_reference と同じ3ファイル）
DIFFERS_FROM_LCR=['hr_reference.py','s1_adapter.py','s1_arm.py']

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
    cand=read(SRC/'candidate_manifest.json');arm=cand['arms']['LCD'];source=SRC/'LCD_candidate.zip';assert sha(source)==arm['sha256']
    assert read(SRC/'local_checks.json')['status']=='passed' and read(SRC/'verify_checks.json')['status']=='passed' and arm['base']=='LC'
    assert arm['flags']['RAID_GUARD'] is True and arm['flags']['RAID_STRIKER'] is True and arm['flags']['RAID_STRIKER_DEADLINE_S']==240.0 and arm['flags']['RAID_STRIKER_CLIMB_DELAY_S']==60.0
    members,_=members_of(source)
    assert {n:hashlib.sha256(b).hexdigest() for n,b in members.items()}==arm['members_sha256'] and len(members)==35
    # 探索・追試で組んだ候補（lcd_source.zip から BaseR0＋追加・変更ファイル）と同じmember
    for d in ('2026-12-13_lcd-exploration','2026-12-13_lcd-confirmation'):
        assert arm['members_sha256']==read(ROOT/'experiments'/d/'source_manifest.json')['LCD']['arms']['LCD']['members_sha256'],d
    # 同じ形式でR0と過去の提出ZIP（S1a〜LC）が1bitも違わず再現できることを先に確認する（形式の取り違え防止）
    checks=[(ROOT/'submissions/learnerr0_v120_20261112_ready.zip',read(ROOT/'experiments/2026-12-06_lc-source/candidate_manifest.json')['R0_ready_zip_sha256'])]
    assert cand['LC_submission_zip_sha256']==read(ROOT/'experiments/2026-12-10_lc-zip7/actual_zip.json')['zip_sha256']
    checks+=[(ROOT/'submissions'/n,read(ROOT/'experiments'/d/'actual_zip.json')['zip_sha256']) for n,d in PREVIOUS_ZIP7.items()]
    for path,want in checks:
        assert sha(path)==want;m,d=members_of(path);assert hashlib.sha256(make(m,d)).hexdigest()==want,path
    lc,_=members_of(ROOT/'submissions'/LC_SUBMISSION)
    assert set(lc)<=set(members) and sorted(n for n in members if lc.get(n)!=members[n])==DIFFERS
    lcr,_=members_of(ROOT/'submissions'/LCR_SUBMISSION)
    assert set(lcr)==set(members) and sorted(n for n in members if lcr[n]!=members[n])==DIFFERS_FROM_LCR==arm['differs_from_reference']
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
        recipe='stored, sorted names, fixed date_time, create_system 3, mode 0644 (same recipe reproduces the S1a, P1, W1, D2, W2, Q1, L2, E1, Q2, S3, G2H, LC and LCR submission ZIPs bit-exactly)',
        from_candidate_zip_sha256=arm['sha256'],LC_submission_zip_sha256=cand['LC_submission_zip_sha256'],flags=arm['flags'],strikers=1,flat_members=35,required_functions=sorted(REQUIRED),
        differs_from_LC_submission=DIFFERS,differs_from_LCR_submission=DIFFERS_FROM_LCR,under_64MiB=True,native_actual_ZIP7_passed=False,selected_for_submission=False))

if __name__=='__main__':build();print({k:v for k,v in read(HERE/'actual_zip.json').items() if k!='members_sha256'})
