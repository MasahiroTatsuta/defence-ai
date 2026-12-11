"""LCR（LC＋HG＋HR）の候補ZIPを作る。設計は experiments/2026-12-11_lcr-design/design.md。新しい対戦0、POST0。
LCR：LCH の候補ZIP（LC＋HG、SHA b43004a4…。LCH探索660戦で Kaggle 上の全行の再計算に合格）に HR を足したもの。LCH の候補ZIPと違うのは次だけ。
- s1_adapter.py：LCH の adapter に HR の行（hr_reference の import、旗2つ、RAID_STRIKER のときだけ HG の引き金を E1 の前で進める段、E2 の上限の HR(b)、
  HR(a) の段と関数）を足したもの。旗 off なら LCH と同じ行動・判断（test_agent.py の (2)）。
- s1_arm.py：LCH の arm に、HR の説明1文と旗の行 RAID_STRIKER = True・RAID_STRIKER_DEADLINE_S = 240.0 を足しただけ。
- hr_reference.py（新規。verify/ の写しと同一bytes）。
Agent本体・重み・設定・ほかの判断モジュールは LCH の候補ZIP（＝LC の提出ZIP＋hg_reference）と同一bytes。"""
import ast,hashlib,zipfile
from common import HERE,ROOT,sha,save,read
LCH_SOURCE=ROOT/'experiments/2026-12-10_lch-source';LCH_ZIP=LCH_SOURCE/'LCH_candidate.zip'
LCH_EXPLORATION=ROOT/'experiments/2026-12-11_lch-exploration'
LC_ZIP=ROOT/'submissions/learnerr0_lc_v120_20261210_experimental.zip'
LCH_SHA='b43004a409a2c366d2da85627cc18c26f968ee8d34068f64e4b2702b0dec0bae'
DOC_ADD=(' HR: once the raid trigger of this fighter has fired by 240 s, the intervening striker holds 12,000 m (the S3(a) rule) and every fighter at'
         ' 10,000 m or above may target the enemy escort track up to 60 km (else the E2 30 km).')
FLAG_LINES='RAID_STRIKER = True\nRAID_STRIKER_DEADLINE_S = 240.0\n'
ADDED=('hr_reference.py',)
CHANGED=('s1_adapter.py','s1_arm.py')


def members_of(path):
    with zipfile.ZipFile(path) as z:return {n:z.read(n) for n in z.namelist()}


def flags_of(text):
    return {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(text).body if isinstance(n,ast.Assign)}


def arm_source(base_arm):
    text=base_arm.decode()
    assert 'RAID_STRIKER' not in text and 'RAID_GUARD = True' in text and text.count('"""')==2
    end=text.index('"""',text.index('"""')+3)
    out=text[:end]+DOC_ADD+text[end:]+FLAG_LINES
    assert flags_of(out)==dict(flags_of(text),RAID_STRIKER=True,RAID_STRIKER_DEADLINE_S=240.0)
    return out.encode()


def write_zip(dest,data):
    assert not dest.exists(),'candidate bytes immutable; delete only before any POST'
    with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(data.items()):
            zi=zipfile.ZipInfo(name,date_time=(2026,12,11,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)


def build():
    assert sha(LCH_ZIP)==LCH_SHA==read(LCH_SOURCE/'candidate_manifest.json')['arms']['LCH']['sha256']
    for n in ('local_checks.json','verify_checks.json'):assert read(LCH_SOURCE/n)['status']=='passed',n
    ex=read(LCH_EXPLORATION/'analysis.json');assert ex['verdict']=='stop_LCH'   # 性能は stop だが、660戦すべてが全回収・Host独立検査に合格（行動の実装の根拠）
    lch=members_of(LCH_ZIP)
    adapter=(HERE/'helpers/s1_adapter.py').read_bytes();reference=(HERE/'helpers/hr_reference.py').read_bytes()
    assert reference==(HERE/'verify/hr_reference.py').read_bytes()
    for p in (HERE/'helpers').glob('*.py'):
        if p.name not in CHANGED+ADDED:assert p.name in lch and p.read_bytes()==lch[p.name],p.name
    data=dict(lch);data['s1_adapter.py']=adapter;data['s1_arm.py']=arm_source(lch['s1_arm.py']);data['hr_reference.py']=reference
    members={n:hashlib.sha256(x).hexdigest() for n,x in sorted(data.items())}
    ref={n:hashlib.sha256(x).hexdigest() for n,x in lch.items()}
    differs=sorted(n for n in members if members[n]!=ref.get(n))
    assert differs==sorted(CHANGED+ADDED),differs
    assert set(members)==set(ref)|set(ADDED)
    (HERE/'helpers/s1_arm.py').write_bytes(data['s1_arm.py'])
    dest=HERE/'LCR_candidate.zip';write_zip(dest,data)
    flags=flags_of(data['s1_arm.py'].decode())
    assert flags==dict(flags_of(lch['s1_arm.py'].decode()),RAID_STRIKER=True,RAID_STRIKER_DEADLINE_S=240.0)
    assert flags['RAID_GUARD'] is True and flags['GUARD_AFTER_S']==630.0 and flags['ESCORT_RANGE_M']==30000.0
    for k in ('SHOT_RANGE_CAP','POST_LAUNCH_DRAG','EVASION_FAST','ESCORT_RANGE_HOLD','GUARD_STATION'):assert flags[k] is True,k
    for k in ('GUARD_HOLD_ALTITUDE_M','STRIKER_HOLD_ALTITUDE_M','ESCORT_RANGE_BY_ALTITUDE','STRIKER_CLOSING_DISCIPLINE'):assert k not in flags,k
    lc=members_of(LC_ZIP)
    assert data['model.pth']==lc['model.pth']==lch['model.pth'] and data['R8ContestPyAgentSample01.py']==lc['R8ContestPyAgentSample01.py']
    arms=dict(LCR=dict(base='LC',flags=flags,sha256=sha(dest),bytes=dest.stat().st_size,members_sha256=members,reference_zip_sha256=LCH_SHA,
                       differs_from_reference=differs,added_members=list(ADDED)))
    save(HERE/'candidate_manifest.json',dict(status='implemented_unqualified',LCH_candidate_zip_sha256=LCH_SHA,LC_submission_zip_sha256=sha(LC_ZIP),arms=arms,
         agent_file_sha256=members['R8ContestPyAgentSample01.py'],checkpoint_bytes_unchanged=True,native_verified=False,performance_verified=False,submission_ready=False))
    print({k:(v['sha256'][:12],v['bytes'],v['differs_from_reference']) for k,v in arms.items()})


if __name__=='__main__':build()
