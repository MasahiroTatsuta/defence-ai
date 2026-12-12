"""LCD（LCR＋上昇の遅れ）の候補ZIPを作る。設計は experiments/2026-12-13_lcd-design/design.md。新しい対戦0、POST0。
LCD：LCR の候補ZIP（LC＋HG＋HR、SHA 9f3a7b08…。LCR探索660戦・追試880戦で Kaggle 上の全行の再計算に合格、判定はどちらも noninferior）に、
HR(a)（突破役の高度12,000m保持）を引き金の時刻＋60秒以降の行だけに当てる遅れを足したもの。LCR の候補ZIPと違うのは次だけ。
- s1_adapter.py：LCR の adapter に、旗 RAID_STRIKER_CLIMB_DELAY_S と、HR(a) の段の中の遅れの判定（hr_reference.climb_ready）を足したもの。
  旗が無ければ LCR と同じ行動・判断（test_agent.py の (2)）。
- s1_arm.py：LCR の arm に、遅れの説明1文と旗の行 RAID_STRIKER_CLIMB_DELAY_S = 60.0 を足しただけ。
- hr_reference.py：LCR の hr_reference に CLIMB_DELAY_S と climb_ready を足したもの（verify/ の写しと同一bytes）。
Agent本体・重み・設定・ほかの判断モジュールは LCR の候補ZIP（＝LC の提出ZIP＋hg_reference・hr_reference）と同一bytes。"""
import ast,hashlib,zipfile
from common import HERE,ROOT,sha,save,read
LCR_SOURCE=ROOT/'experiments/2026-12-11_lcr-source';LCR_ZIP=LCR_SOURCE/'LCR_candidate.zip'
LCR_EXPLORATION=ROOT/'experiments/2026-12-11_lcr-exploration';LCR_CONFIRMATION=ROOT/'experiments/2026-12-12_lcr-confirmation'
LC_ZIP=ROOT/'submissions/learnerr0_lc_v120_20261210_experimental.zip'
LCR_SHA='9f3a7b08392c'
DOC_ADD=(' LCD: the HR striker altitude hold applies only from the raid trigger time + 60 s (the striker does not climb while the fast high raider passes).')
FLAG_LINES='RAID_STRIKER_CLIMB_DELAY_S = 60.0\n'
CHANGED=('hr_reference.py','s1_adapter.py','s1_arm.py')


def members_of(path):
    with zipfile.ZipFile(path) as z:return {n:z.read(n) for n in z.namelist()}


def flags_of(text):
    return {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(text).body if isinstance(n,ast.Assign)}


def arm_source(base_arm):
    text=base_arm.decode()
    assert 'RAID_STRIKER_CLIMB_DELAY_S' not in text and 'RAID_STRIKER = True' in text and text.count('"""')==2
    end=text.index('"""',text.index('"""')+3)
    out=text[:end]+DOC_ADD+text[end:]+FLAG_LINES
    assert flags_of(out)==dict(flags_of(text),RAID_STRIKER_CLIMB_DELAY_S=60.0)
    return out.encode()


def write_zip(dest,data):
    assert not dest.exists(),'candidate bytes immutable; delete only before any POST'
    with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(data.items()):
            zi=zipfile.ZipInfo(name,date_time=(2026,12,13,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)


def build():
    manifest=read(LCR_SOURCE/'candidate_manifest.json')
    assert sha(LCR_ZIP)==manifest['arms']['LCR']['sha256'] and sha(LCR_ZIP).startswith(LCR_SHA)
    for n in ('local_checks.json','verify_checks.json'):assert read(LCR_SOURCE/n)['status']=='passed',n
    assert read(LCR_EXPLORATION/'analysis.json')['verdict']=='noninferior' and read(LCR_CONFIRMATION/'analysis.json')['final_label']=='noninferior'
    lcr=members_of(LCR_ZIP)
    adapter=(HERE/'helpers/s1_adapter.py').read_bytes();reference=(HERE/'helpers/hr_reference.py').read_bytes()
    assert reference==(HERE/'verify/hr_reference.py').read_bytes()
    for p in (HERE/'helpers').glob('*.py'):
        if p.name not in CHANGED:assert p.name in lcr and p.read_bytes()==lcr[p.name],p.name
    data=dict(lcr);data['s1_adapter.py']=adapter;data['s1_arm.py']=arm_source(lcr['s1_arm.py']);data['hr_reference.py']=reference
    members={n:hashlib.sha256(x).hexdigest() for n,x in sorted(data.items())}
    ref={n:hashlib.sha256(x).hexdigest() for n,x in lcr.items()}
    differs=sorted(n for n in members if members[n]!=ref.get(n))
    assert differs==sorted(CHANGED),differs
    assert set(members)==set(ref)
    (HERE/'helpers/s1_arm.py').write_bytes(data['s1_arm.py'])
    dest=HERE/'LCD_candidate.zip';write_zip(dest,data)
    flags=flags_of(data['s1_arm.py'].decode())
    assert flags==dict(flags_of(lcr['s1_arm.py'].decode()),RAID_STRIKER_CLIMB_DELAY_S=60.0)
    assert flags['RAID_GUARD'] is True and flags['RAID_STRIKER'] is True and flags['RAID_STRIKER_DEADLINE_S']==240.0 and flags['GUARD_AFTER_S']==630.0
    assert flags['ESCORT_RANGE_M']==30000.0
    for k in ('SHOT_RANGE_CAP','POST_LAUNCH_DRAG','EVASION_FAST','ESCORT_RANGE_HOLD','GUARD_STATION'):assert flags[k] is True,k
    for k in ('GUARD_HOLD_ALTITUDE_M','STRIKER_HOLD_ALTITUDE_M','ESCORT_RANGE_BY_ALTITUDE','STRIKER_CLOSING_DISCIPLINE'):assert k not in flags,k
    lc=members_of(LC_ZIP)
    assert data['model.pth']==lc['model.pth']==lcr['model.pth'] and data['R8ContestPyAgentSample01.py']==lc['R8ContestPyAgentSample01.py']
    arms=dict(LCD=dict(base='LC',flags=flags,sha256=sha(dest),bytes=dest.stat().st_size,members_sha256=members,reference_zip_sha256=sha(LCR_ZIP),
                       differs_from_reference=differs,added_members=[]))
    save(HERE/'candidate_manifest.json',dict(status='implemented_unqualified',LCR_candidate_zip_sha256=sha(LCR_ZIP),LC_submission_zip_sha256=sha(LC_ZIP),arms=arms,
         agent_file_sha256=members['R8ContestPyAgentSample01.py'],checkpoint_bytes_unchanged=True,native_verified=False,performance_verified=False,submission_ready=False))
    print({k:(v['sha256'][:12],v['bytes'],v['differs_from_reference']) for k,v in arms.items()})


if __name__=='__main__':build()
