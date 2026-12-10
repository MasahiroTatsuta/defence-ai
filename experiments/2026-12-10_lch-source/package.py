"""LCH（LC＋HG）の候補ZIPを作る。設計は experiments/2026-12-10_lch-design/design.md。新しい対戦0、POST0。
LCH：LC の提出ZIP（実ZIP7合格、SHA 27f0919d…、learnerr0_lc_v120_20261210_experimental.zip）＋HG。LC の提出ZIPと違うのは次だけ。
- s1_adapter.py：LC の adapter に、HG の候補ZIP（HGL）の adapter が RC の adapter へ足した行（HG の関数と段）をそのまま足したもの。
  「LCH と LC の差」＝「HGL の adapter と RC の adapter の差」、「LCH と HGL の adapter の差」＝「LC と RC の adapter の差（PD2 の直し）」を、どちらも行の単位で確かめる。
- s1_arm.py：LC の arm に、HG の説明1文と旗の行 RAID_GUARD = True を足しただけ（文と行は HG の package.py と同じ）。
- hg_reference.py（HGL の候補ZIPと同一bytes）。
Agent本体・重み・設定・ほかの判断モジュールは LC の提出ZIPと同一bytes。"""
import ast,difflib,hashlib,importlib.util,sys,zipfile
from common import HERE,ROOT,sha,save,read
LC_ZIP=ROOT/'submissions/learnerr0_lc_v120_20261210_experimental.zip'
LC_ZIP7=ROOT/'experiments/2026-12-10_lc-zip7'
HG_SOURCE=ROOT/'experiments/2026-12-08_hg-source';HG_ZIP=HG_SOURCE/'HGL_candidate.zip'
RC_SOURCE=ROOT/'experiments/2026-12-06_rc-source';RC_ZIP=RC_SOURCE/'RCL_candidate.zip'
LC_SOURCE=ROOT/'experiments/2026-12-06_lc-source'
_s=importlib.util.spec_from_file_location('hg_package',HG_SOURCE/'package.py');HGP=importlib.util.module_from_spec(_s)
_saved=sys.path[:];sys.path.insert(0,str(HG_SOURCE));_c=sys.modules.pop('common')
try:_s.loader.exec_module(HGP)
finally:sys.modules['common']=_c;sys.path[:]=_saved
FLAG_LINES=HGP.FLAG_LINES;DOC_ADD=HGP.DOC_ADD


def members_of(path):
    with zipfile.ZipFile(path) as z:return {n:z.read(n) for n in z.namelist()}


def flags_of(text):
    return {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(text).body if isinstance(n,ast.Assign)}


def changes(a,b):
    a=a.decode().splitlines(True);b=b.decode().splitlines(True)
    return [(o,''.join(a[i1:i2]),''.join(b[j1:j2])) for o,i1,i2,j1,j2 in difflib.SequenceMatcher(a=a,b=b,autojunk=False).get_opcodes() if o!='equal']


def arm_source(base_arm):
    text=base_arm.decode()
    assert 'RAID_GUARD' not in text and 'GUARD_HOLD_ALTITUDE_M' not in text and text.count('"""')==2
    end=text.index('"""',text.index('"""')+3)
    out=text[:end]+DOC_ADD+text[end:]+FLAG_LINES
    assert flags_of(out)==dict(flags_of(text),RAID_GUARD=True)
    return out.encode()


def write_zip(dest,data):
    assert not dest.exists(),'candidate bytes immutable; delete only before any POST'
    with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(data.items()):
            zi=zipfile.ZipInfo(name,date_time=(2026,12,10,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)


def build():
    z7=read(LC_ZIP7/'analysis.json');az=read(LC_ZIP7/'actual_zip.json')
    assert z7['verdict']=='actual_ZIP7_passed' and z7['actual_zip']['sha256']==sha(LC_ZIP)=='27f0919d95baf153a5022017bd161145de480430a912ccce386c4b05c12fc525'
    lc=members_of(LC_ZIP);hgz=members_of(HG_ZIP);rcz=members_of(RC_ZIP)
    assert sha(HG_ZIP)==read(HG_SOURCE/'candidate_manifest.json')['arms']['HGL']['sha256']=='afa2fc6a60a6d519bca0cb2feebd1e0ca4ada20c479137c01b0d5c877d135ecf'
    for n in ('local_checks.json','verify_checks.json'):assert read(HG_SOURCE/n)['status']=='passed',n
    adapter=(HERE/'helpers/s1_adapter.py').read_bytes();reference=(HERE/'helpers/hg_reference.py').read_bytes()
    assert reference==hgz['hg_reference.py']==(HERE/'verify/hg_reference.py').read_bytes()
    assert changes(lc['s1_adapter.py'],adapter)==changes(rcz['s1_adapter.py'],hgz['s1_adapter.py'])   # LCH−LC ＝ HGL−RC（HG の行だけ）
    assert changes(hgz['s1_adapter.py'],adapter)==changes(rcz['s1_adapter.py'],lc['s1_adapter.py'])   # LCH−HGL ＝ LC−RC（PD2 の直しだけ）
    for p in (HERE/'helpers').glob('*.py'):
        if p.name not in ('s1_adapter.py','s1_arm.py','hg_reference.py'):assert p.name in lc and p.read_bytes()==lc[p.name],p.name
    data=dict(lc);data['s1_adapter.py']=adapter;data['s1_arm.py']=arm_source(lc['s1_arm.py']);data['hg_reference.py']=reference
    members={n:hashlib.sha256(x).hexdigest() for n,x in sorted(data.items())}
    ref={n:hashlib.sha256(x).hexdigest() for n,x in lc.items()}
    differs=sorted(n for n in members if members[n]!=ref.get(n))
    assert differs==['hg_reference.py','s1_adapter.py','s1_arm.py'],differs
    assert set(members)==set(ref)|{'hg_reference.py'}
    (HERE/'helpers/s1_arm.py').write_bytes(data['s1_arm.py'])
    dest=HERE/'LCH_candidate.zip';write_zip(dest,data)
    flags=flags_of(data['s1_arm.py'].decode())
    assert flags==dict(flags_of(lc['s1_arm.py'].decode()),RAID_GUARD=True) and flags['GUARD_AFTER_S']==630.0 and flags['GUARD_STATION'] is True
    for k in ('SHOT_RANGE_CAP','POST_LAUNCH_DRAG','EVASION_FAST','ESCORT_RANGE_HOLD'):assert flags[k] is True,k
    assert 'GUARD_HOLD_ALTITUDE_M' not in flags and 'STRIKER_HOLD_ALTITUDE_M' not in flags
    assert data['model.pth']==lc['model.pth'] and data['R8ContestPyAgentSample01.py']==lc['R8ContestPyAgentSample01.py']
    arms=dict(LCH=dict(base='LC',flags=flags,sha256=sha(dest),bytes=dest.stat().st_size,members_sha256=members,reference_zip_sha256=sha(LC_ZIP),
                       differs_from_reference=differs,added_members=['hg_reference.py']))
    save(HERE/'candidate_manifest.json',dict(status='implemented_unqualified',LC_submission_zip_sha256=sha(LC_ZIP),HGL_candidate_zip_sha256=sha(HG_ZIP),
         RCL_candidate_zip_sha256=sha(RC_ZIP),arms=arms,agent_file_sha256=members['R8ContestPyAgentSample01.py'],checkpoint_bytes_unchanged=True,
         native_verified=False,performance_verified=False,submission_ready=False))
    print({k:(v['sha256'][:12],v['bytes'],v['differs_from_reference']) for k,v in arms.items()})


if __name__=='__main__':build()
