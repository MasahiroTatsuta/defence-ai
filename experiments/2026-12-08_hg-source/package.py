"""HG（速攻型の相手を見たら守り役を早めに高く置く）の1因子を足した候補ZIP HGL を作る。設計は experiments/2026-12-08_hg-design/design.md。
HGL：L2の提出ZIP（実ZIP7合格、SHA 42157d50…、公開の①）＋HG。L2の提出ZIPと違うのは
s1_adapter.py（RC の adapter〈RCLの候補ZIPと同一bytes〉に HG の関数と段を足しただけ）・s1_arm.py（旗 RAID_GUARD=True の1行と説明1文）・
adapterのimportに要る reference 9つ（e1・q2・s3・g2・t1・ev1・evf・pd・rc。RCLの候補ZIPと同一bytes）・hg_reference.py（新規）。
R8ContestPyAgentSample01.py（hookは deploy と validate の2つだけ）・重み・設定・ほかの判断モジュールは L2 と同一bytes。
RC・PD・EVF・E1/E2 は off（SHOT_RANGE_CAP などは L2 の s1_arm に無い）。GUARD_HOLD_ALTITUDE_M も置かない。"""
import ast,difflib,hashlib,zipfile
from common import HERE,ROOT,sha,save,read
L2_ZIP=ROOT/'submissions/learnerr0_l2_v120_20261128_experimental.zip'
L2_ZIP7=ROOT/'experiments/2026-11-28_l2-zip7'
RC_SOURCE=ROOT/'experiments/2026-12-06_rc-source'
RC_ZIP=RC_SOURCE/'RCL_candidate.zip'
R0_ZIP=ROOT/'submissions/learnerr0_v120_20261112_ready.zip'
FLAG_LINES='RAID_GUARD = True\n'
DOC_ADD=' HG: when a fast high non-escort track and two low tracks have both been seen by 300 s, the guard station runs before 630 s and the guard holds 12,000 m.'
LATER=['e1_reference.py','ev1_reference.py','evf_reference.py','g2_reference.py','pd_reference.py','q2_reference.py','rc_reference.py','s3_reference.py','t1_reference.py']


def members_of(path):
    with zipfile.ZipFile(path) as z:return {n:z.read(n) for n in z.namelist()}


def flags_of(text):
    return {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(text).body if isinstance(n,ast.Assign)}


def arm_source(base_arm):
    text=base_arm.decode()
    assert 'RAID_GUARD' not in text and 'GUARD_HOLD_ALTITUDE_M' not in text and 'SHOT_RANGE_CAP' not in text and text.count('"""')==2
    end=text.index('"""',text.index('"""')+3)
    out=text[:end]+DOC_ADD+text[end:]+FLAG_LINES
    assert flags_of(out)==dict(flags_of(text),RAID_GUARD=True)
    return out.encode()


def write_zip(dest,data):
    assert not dest.exists(),'candidate bytes immutable; delete only before any POST'
    with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(data.items()):
            zi=zipfile.ZipInfo(name,date_time=(2026,12,9,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)


def build():
    b=read(L2_ZIP7/'actual_zip.json');l7=read(L2_ZIP7/'analysis.json')
    assert l7['verdict']=='actual_ZIP7_passed' and l7['actual_zip']['sha256']==b['zip_sha256']  # L2実ZIP7の合格
    assert sha(L2_ZIP)==b['zip_sha256']=='42157d50946da9f0e9930f3e623acd6e4e9945fbaf7070bcc317e772bdd97bc4'
    l2=members_of(L2_ZIP)
    assert {n:hashlib.sha256(x).hexdigest() for n,x in l2.items()}==b['members_sha256']
    rcm=read(RC_SOURCE/'candidate_manifest.json')['arms']['RCL']
    assert sha(RC_ZIP)==rcm['sha256']=='aea4151811fd3a76760ed8e0d2bd6052ca20ff3f78645c5a7153ad4cfc7c2d9d'
    for n in ('local_checks.json','l2_base_checks.json','verify_checks.json'):
        assert read(RC_SOURCE/n)['status']=='passed',n
    rcz=members_of(RC_ZIP)
    adapter=(HERE/'helpers'/'s1_adapter.py').read_bytes();reference=(HERE/'helpers'/'hg_reference.py').read_bytes()
    # adapter は RC の adapter（RCLの候補ZIPと同一bytes）へ行を足しただけ（消えた行は docstring の閉じ1行と、守り役の評価の条件の1行だけ）
    old=rcz['s1_adapter.py'].decode().splitlines();new=adapter.decode().splitlines()
    removed=[l for l in old if l not in new]
    assert removed==['false（またはs1_armに定数が無い）なら PD の adapter（旗の値ごと）と同じ行動・判断を返す。"""',
                     '    got = l2.keep() if GUARD_AFTER_S is not None and l2.before_switch(t, GUARD_AFTER_S) else l1.decide(*args)'],removed
    ops=[op for op in difflib.SequenceMatcher(a=old,b=new,autojunk=False).get_opcodes() if op[0]!='equal']
    assert all(op[0] in ('insert','replace') for op in ops),ops
    # helpers の判断モジュール（adapter・arm・hg_reference 以外）は、RCLの候補ZIPの同名memberと同一bytes
    for p in (HERE/'helpers').glob('*.py'):
        if p.name not in ('s1_adapter.py','s1_arm.py','hg_reference.py'):assert p.name in rcz and p.read_bytes()==rcz[p.name],p.name
    # Agent本体は L2 と同一bytes（deploy と validate の hook だけ）
    assert b'_s1_control_evasion' not in l2['R8ContestPyAgentSample01.py'] and b'_s1_apply_turn' in l2['R8ContestPyAgentSample01.py']
    added=LATER+['hg_reference.py']
    data=dict(l2);data['s1_adapter.py']=adapter;data['s1_arm.py']=arm_source(l2['s1_arm.py'])
    for n in added:data[n]=reference if n=='hg_reference.py' else rcz[n]
    members={n:hashlib.sha256(x).hexdigest() for n,x in sorted(data.items())}
    ref_members={n:hashlib.sha256(x).hexdigest() for n,x in l2.items()}
    differs=sorted(n for n in members if members[n]!=ref_members.get(n))
    assert differs==sorted(['s1_adapter.py','s1_arm.py']+added),differs
    assert set(members)==set(ref_members)|set(added)
    dest=HERE/'HGL_candidate.zip';write_zip(dest,data)
    flags=flags_of(data['s1_arm.py'].decode())
    assert flags==dict(flags_of(l2['s1_arm.py'].decode()),RAID_GUARD=True) and flags['GUARD_AFTER_S']==630.0 and flags['GUARD_STATION'] is True
    for k in ('SHOT_RANGE_CAP','POST_LAUNCH_DRAG','EVASION_FAST','EVASION_TOWARD_NOSE','ESCORT_RANGE_HOLD','ESCORT_RANGE_M','ESCORT_RANGE_BY_ALTITUDE','GUARD_HOLD_ALTITUDE_M','STRIKER_HOLD_ALTITUDE_M'):assert k not in flags,k
    assert data['model.pth']==l2['model.pth'] and data['R8ContestPyAgentSample01.py']==l2['R8ContestPyAgentSample01.py']
    arms=dict(HGL=dict(base='L2',flags=flags,sha256=sha(dest),bytes=dest.stat().st_size,members_sha256=members,reference_zip_sha256=b['zip_sha256'],
                       differs_from_reference=differs,added_members=sorted(added)))
    save(HERE/'candidate_manifest.json',dict(status='implemented_unqualified',L2_submission_zip_sha256=b['zip_sha256'],RCL_candidate_zip_sha256=rcm['sha256'],
         R0_ready_zip_sha256=sha(R0_ZIP),arms=arms,agent_file_sha256=hashlib.sha256(data['R8ContestPyAgentSample01.py']).hexdigest(),checkpoint_bytes_unchanged=True,
         native_verified=False,performance_verified=False,submission_ready=False))
    print({k:(v['sha256'][:12],v['bytes'],v['differs_from_reference']) for k,v in arms.items()})


if __name__=='__main__':build()
