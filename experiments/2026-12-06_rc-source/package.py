"""RC（低い相手戦闘機への遠い射撃の禁止）の1因子を足した候補ZIP RCL を作る。設計は experiments/2026-12-06_rc-design/design.md。
RCL：L2の提出ZIP（実ZIP7合格、SHA 42157d50…、公開の①）＋RC。L2の提出ZIPと違うのは
s1_adapter.py（PDの adapter〈PDLの候補ZIPと同一bytes〉に RC の関数と段を足しただけ）・s1_arm.py（旗 SHOT_RANGE_CAP=True の1行と説明1文）・
adapterのimportに要る reference 8つ（e1・q2・s3・g2・t1・ev1・evf・pd。PDLの候補ZIPと同一bytes）・rc_reference.py（新規）。
R8ContestPyAgentSample01.py（hookは deploy と validate の2つだけ）・重み・設定・ほかの判断モジュールは L2 と同一bytes。
PD・EVF は off（POST_LAUNCH_DRAG・EVASION_FAST は L2 の s1_arm に無い）。"""
import ast,difflib,hashlib,zipfile
from common import HERE,ROOT,sha,save,read
L2_ZIP=ROOT/'submissions/learnerr0_l2_v120_20261128_experimental.zip'
L2_ZIP7=ROOT/'experiments/2026-11-28_l2-zip7'
PD_SOURCE=ROOT/'experiments/2026-12-06_pd-source'
PD_ZIP=PD_SOURCE/'PDL_candidate.zip'
R0_ZIP=ROOT/'submissions/learnerr0_v120_20261112_ready.zip'
FLAG_LINES='SHOT_RANGE_CAP = True\n'
DOC_ADD=' RC: every fighter caps its shot threshold (the RNorm limit) at 0.3 while its final target is a track below 8,000 m that is not identified as the enemy escort.'
LATER=['e1_reference.py','ev1_reference.py','evf_reference.py','g2_reference.py','pd_reference.py','q2_reference.py','s3_reference.py','t1_reference.py']


def members_of(path):
    with zipfile.ZipFile(path) as z:return {n:z.read(n) for n in z.namelist()}


def flags_of(text):
    return {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(text).body if isinstance(n,ast.Assign)}


def arm_source(base_arm):
    text=base_arm.decode()
    assert 'SHOT_RANGE_CAP' not in text and 'POST_LAUNCH_DRAG' not in text and text.count('"""')==2
    end=text.index('"""',text.index('"""')+3)
    out=text[:end]+DOC_ADD+text[end:]+FLAG_LINES
    assert flags_of(out)==dict(flags_of(text),SHOT_RANGE_CAP=True)
    return out.encode()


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
    assert {n:hashlib.sha256(x).hexdigest() for n,x in l2.items()}==b['members_sha256']
    pdm=read(PD_SOURCE/'candidate_manifest.json')['arms']['PDL']
    assert sha(PD_ZIP)==pdm['sha256']=='dde774677856bf243e54bf26d854cb457f9ce7b2392d4915d359002a40f1a361'
    for n in ('local_checks.json','l2_base_checks.json','verify_checks.json','ammo_checks.json'):
        assert read(PD_SOURCE/n)['status']=='passed',n
    pdz=members_of(PD_ZIP)
    adapter=(HERE/'helpers'/'s1_adapter.py').read_bytes();reference=(HERE/'helpers'/'rc_reference.py').read_bytes()
    # adapter はPDの adapter（PDLの候補ZIPと同一bytes）へ行を足しただけ（消えた行は docstring の閉じ1行だけ）
    old=pdz['s1_adapter.py'].decode().splitlines();new=adapter.decode().splitlines()
    removed=[l for l in old if l not in new];assert removed==['applied なら decision[\'applied_turn\'] も更新する。false（またはs1_armに定数が無い）なら EVF の adapter（旗の値ごと）と同じ行動・判断を返す。"""'],removed
    ops=[op for op in difflib.SequenceMatcher(a=old,b=new,autojunk=False).get_opcodes() if op[0]!='equal']
    assert all(op[0] in ('insert','replace') for op in ops),ops
    # helpers の判断モジュール（adapter・arm・rc_reference 以外）は、PDLの候補ZIPの同名memberと同一bytes
    for p in (HERE/'helpers').glob('*.py'):
        if p.name not in ('s1_adapter.py','s1_arm.py','rc_reference.py'):assert p.name in pdz and p.read_bytes()==pdz[p.name],p.name
    # Agent本体は L2 と同一bytes（deploy と validate の hook だけ。EVF の control の hook は入れない）
    assert b'_s1_control_evasion' not in l2['R8ContestPyAgentSample01.py'] and b'_s1_apply_turn' in l2['R8ContestPyAgentSample01.py']
    added=LATER+['rc_reference.py']
    data=dict(l2);data['s1_adapter.py']=adapter;data['s1_arm.py']=arm_source(l2['s1_arm.py'])
    for n in added:data[n]=reference if n=='rc_reference.py' else pdz[n]
    members={n:hashlib.sha256(x).hexdigest() for n,x in sorted(data.items())}
    ref_members={n:hashlib.sha256(x).hexdigest() for n,x in l2.items()}
    differs=sorted(n for n in members if members[n]!=ref_members.get(n))
    assert differs==sorted(['s1_adapter.py','s1_arm.py']+added),differs
    assert set(members)==set(ref_members)|set(added)
    dest=HERE/'RCL_candidate.zip';write_zip(dest,data)
    flags=flags_of(data['s1_arm.py'].decode())
    assert flags==dict(flags_of(l2['s1_arm.py'].decode()),SHOT_RANGE_CAP=True) and flags['GUARD_AFTER_S']==630.0
    for k in ('POST_LAUNCH_DRAG','EVASION_FAST','EVASION_TOWARD_NOSE','ESCORT_RANGE_HOLD','ESCORT_RANGE_M','ESCORT_RANGE_BY_ALTITUDE'):assert k not in flags,k
    assert data['model.pth']==l2['model.pth'] and data['R8ContestPyAgentSample01.py']==l2['R8ContestPyAgentSample01.py']
    arms=dict(RCL=dict(base='L2',flags=flags,sha256=sha(dest),bytes=dest.stat().st_size,members_sha256=members,reference_zip_sha256=b['zip_sha256'],
                       differs_from_reference=differs,added_members=sorted(added)))
    save(HERE/'candidate_manifest.json',dict(status='implemented_unqualified',L2_submission_zip_sha256=b['zip_sha256'],PDL_candidate_zip_sha256=pdm['sha256'],
         R0_ready_zip_sha256=sha(R0_ZIP),arms=arms,agent_file_sha256=hashlib.sha256(data['R8ContestPyAgentSample01.py']).hexdigest(),checkpoint_bytes_unchanged=True,
         native_verified=False,performance_verified=False,submission_ready=False))
    print({k:(v['sha256'][:12],v['bytes'],v['differs_from_reference']) for k,v in arms.items()})


if __name__=='__main__':build()
