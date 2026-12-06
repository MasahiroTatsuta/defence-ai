"""PD2 の候補ZIP（腕の名前は PD と同じ PDL）を作る。設計は experiments/2026-12-06_pd2-design/design.md（PD の設計 experiments/2026-12-06_pd-design/design.md の写し＋直し）。
PD2 の PDL：PD探索で凍結した候補ZIP（experiments/2026-12-06_pd-source/PDL_candidate.zip、SHA dde77467…、先頭jobの関門で不合格）と、
s1_adapter.py だけが違う。違いは _own_missiles の読み順（先に isAlive を読み、生きていない弾は発射済みに数えて飛ばす）の数行だけ。
ほかの member（Agent本体・重み・設定・s1_arm・pd_reference ほかの判断モジュール）は PD の候補ZIPと同一bytes、
したがって L2 の提出ZIP（実ZIP7合格、SHA 42157d50…、公開の①）との違いも PD の候補と同じ（s1_adapter・s1_arm と reference 8つ）。"""
import ast,difflib,hashlib,zipfile
from common import HERE,ROOT,sha,save,read
L2_ZIP=ROOT/'submissions/learnerr0_l2_v120_20261128_experimental.zip'
L2_ZIP7=ROOT/'experiments/2026-11-28_l2-zip7'
PD_SOURCE=ROOT/'experiments/2026-12-06_pd-source'
PD_ZIP=PD_SOURCE/'PDL_candidate.zip'
PD_SHA='dde77467'   # 頭8桁（pd-source の candidate_manifest.json で全桁を照合する）
R0_ZIP=ROOT/'submissions/learnerr0_v120_20261112_ready.zip'
GONE=["        if not bool(m.at('isAlive')()):",'            continue']
ADDED_CODE=["if not bool(m.at('isAlive')()):",'launched += 1','continue']


def members_of(path):
    with zipfile.ZipFile(path) as z:return {n:z.read(n) for n in z.namelist()}


def flags_of(text):
    return {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(text).body if isinstance(n,ast.Assign)}


def fix_diff(old_text,new_text):
    """PD の adapter と PD2 の adapter の違い：消えた行と足した行（注記を除く）が _own_missiles の読み順の直しだけであること。"""
    old=old_text.splitlines();new=new_text.splitlines()
    ops=[(op,old[i1:i2],new[j1:j2]) for op,i1,i2,j1,j2 in difflib.SequenceMatcher(a=old,b=new,autojunk=False).get_opcodes() if op!='equal']
    gone=[l for op,a,b in ops for l in a];added=[l for op,a,b in ops for l in b]
    assert gone==GONE,gone
    assert [l.strip() for l in added if not l.strip().startswith('#')]==ADDED_CODE,added
    # 直しは _own_missiles の中だけ（消えた行は元の関数の中、足した行は新しい関数の中）
    def span(text):
        fn=next(n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='_own_missiles');return fn.lineno,fn.end_lineno
    (oa,ob),(na,nb)=span(old_text),span(new_text)
    for op,i1,i2,j1,j2 in difflib.SequenceMatcher(a=old,b=new,autojunk=False).get_opcodes():
        if op!='equal':assert (i1==i2 or (oa<=i1+1 and i2<=ob)) and (j1==j2 or (na<=j1+1 and j2<=nb)),(op,i1,i2,j1,j2,(oa,ob),(na,nb))
    return dict(removed=gone,added=added,function='_own_missiles')


def write_zip(dest,data):
    assert not dest.exists(),'candidate bytes immutable; delete only before any POST'
    with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(data.items()):
            zi=zipfile.ZipInfo(name,date_time=(2026,12,6,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)


def build():
    b=read(L2_ZIP7/'actual_zip.json');l7=read(L2_ZIP7/'analysis.json')
    assert l7['verdict']=='actual_ZIP7_passed' and l7['actual_zip']['sha256']==b['zip_sha256']  # L2実ZIP7の合格
    assert sha(L2_ZIP)==b['zip_sha256']=='42157d50946da9f0e9930f3e623acd6e4e9945fbaf7070bcc317e772bdd97bc4'
    l2=members_of(L2_ZIP)
    pdm=read(PD_SOURCE/'candidate_manifest.json')['arms']['PDL']
    assert sha(PD_ZIP)==pdm['sha256'] and pdm['sha256'].startswith(PD_SHA)
    pdz=members_of(PD_ZIP);assert {n:hashlib.sha256(x).hexdigest() for n,x in sorted(pdz.items())}==pdm['members_sha256']
    # PD探索の先頭jobの関門の不合格（欠陥の記録）
    gate=read(ROOT/'experiments/2026-12-06_pd-exploration/first_job_gate.json')
    assert gate['status']=='first_job_gate_failed_implementation_defect' and gate['reasons'].get("invalid: 'hasLaunched'",0)>0 and gate['scores_read'] is False
    # PD2 の adapter の手元検査（test_agent）の合格。候補ZIPを使う検査（test_l2_base）はこの後に行う
    assert read(HERE/'local_checks.json')['status']=='passed'
    adapter=(HERE/'helpers'/'s1_adapter.py').read_bytes()
    diff=fix_diff(pdz['s1_adapter.py'].decode(),adapter.decode())
    # helpers のほかの判断モジュールは PD の helpers と同一bytes（s1_arm 以外は PD の候補ZIPの同名memberとも同一bytes。
    # helpers の s1_arm.py は手元検査の既定で、候補ZIPの s1_arm.py は PD の package.py が候補の旗で書いたもの〈下で PD の候補ZIPの member をそのまま使う〉）
    for p in (HERE/'helpers').glob('*.py'):
        if p.name!='s1_adapter.py':
            assert p.read_bytes()==(PD_SOURCE/'helpers'/p.name).read_bytes(),p.name
            if p.name in pdz and p.name!='s1_arm.py':assert p.read_bytes()==pdz[p.name],p.name
    data=dict(pdz);data['s1_adapter.py']=adapter
    members={n:hashlib.sha256(x).hexdigest() for n,x in sorted(data.items())}
    assert sorted(n for n in members if members[n]!=pdm['members_sha256'][n])==['s1_adapter.py']
    ref_members={n:hashlib.sha256(x).hexdigest() for n,x in l2.items()}
    differs=sorted(n for n in members if members[n]!=ref_members.get(n))
    assert differs==pdm['differs_from_reference'],differs
    flags=flags_of(data['s1_arm.py'].decode());assert flags==pdm['flags'] and flags['POST_LAUNCH_DRAG'] is True and flags['GUARD_AFTER_S']==630.0
    assert data['model.pth']==l2['model.pth'] and data['R8ContestPyAgentSample01.py']==l2['R8ContestPyAgentSample01.py']
    dest=HERE/'PDL_candidate.zip';write_zip(dest,data)
    arms=dict(PDL=dict(base='L2',flags=flags,sha256=sha(dest),bytes=dest.stat().st_size,members_sha256=members,reference_zip_sha256=b['zip_sha256'],
                       differs_from_reference=differs,added_members=pdm['added_members'],fix_of=dict(zip='experiments/2026-12-06_pd-source/PDL_candidate.zip',sha256=pdm['sha256']),
                       differs_from_PD_candidate=['s1_adapter.py'],adapter_fix=diff))
    save(HERE/'candidate_manifest.json',dict(status='implemented_unqualified',L2_submission_zip_sha256=b['zip_sha256'],PD_candidate_zip_sha256=pdm['sha256'],
         R0_ready_zip_sha256=sha(R0_ZIP),arms=arms,agent_file_sha256=hashlib.sha256(data['R8ContestPyAgentSample01.py']).hexdigest(),checkpoint_bytes_unchanged=True,
         native_verified=False,performance_verified=False,submission_ready=False,
         reason='PD exploration first job: the PD adapter read hasLaunched on killed missiles (observables keep only fullName, isAlive=false and spec); PD2 reads isAlive first'))
    print({k:(v['sha256'][:12],v['bytes'],v['differs_from_reference']) for k,v in arms.items()})


if __name__=='__main__':build()
