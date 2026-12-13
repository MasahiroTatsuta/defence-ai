"""SPR（LCD＋最初から高く速い突破役2機・高く速い相手を避ける進路）の候補ZIPを作る。設計は experiments/2026-12-13_spr-design/design.md。新しい対戦0、POST0。
LCD の候補ZIP（experiments/2026-12-13_lcd-source/LCD_candidate.zip、SHA c9afabed…。LCD 探索660戦 superior）と違うのは次だけ。
- s1_adapter.py：LCD の adapter に、旗 SPRINT と SPR の段（HR(a) の後、spr_reference）を足したもの。旗が無ければ LCD と同じ行動・判断。
- s1_arm.py：LCD の arm に、SPR の説明1文と旗の行 SPRINT = True を足しただけ。
- spr_reference.py：追加（verify/ の写しと同一bytes）。
Agent本体・重み・設定・ほかの判断モジュールは LCD の候補ZIPと同一bytes。"""
import ast,hashlib,zipfile
from common import HERE,ROOT,sha,save,read
LCD_SOURCE=ROOT/'experiments/2026-12-13_lcd-source';LCD_ZIP=LCD_SOURCE/'LCD_candidate.zip'
LCD_SHA='c9afabed'
DOC_ADD=(' SPR: two sprint strikers (the top two of the S1 ranking) fly the S1 intercept bearing plus an avoidance offset away from fast high tracks and hold 12,000 m,'
         ' on rows before 200 s or once gated by HR (the HR climb delay still keeps a striker below 10,000 m from climbing).')
FLAG_LINES='SPRINT = True\n'
CHANGED=('s1_adapter.py','s1_arm.py','spr_reference.py')


def members_of(path):
    with zipfile.ZipFile(path) as z:return {n:z.read(n) for n in z.namelist()}


def flags_of(text):
    return {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(text).body if isinstance(n,ast.Assign)}


def arm_source(base_arm):
    text=base_arm.decode()
    assert 'SPRINT' not in text and 'RAID_STRIKER_CLIMB_DELAY_S = 60.0' in text and text.count('"""')==2
    end=text.index('"""',text.index('"""')+3)
    out=text[:end]+DOC_ADD+text[end:]+FLAG_LINES
    assert flags_of(out)==dict(flags_of(text),SPRINT=True)
    return out.encode()


def write_zip(dest,data):
    assert not dest.exists(),'candidate bytes immutable; delete only before any POST'
    with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(data.items()):
            zi=zipfile.ZipInfo(name,date_time=(2026,12,13,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)


def build():
    manifest=read(LCD_SOURCE/'candidate_manifest.json')
    assert sha(LCD_ZIP)==manifest['arms']['LCD']['sha256'] and sha(LCD_ZIP).startswith(LCD_SHA)
    for n in ('local_checks.json','verify_checks.json'):assert read(LCD_SOURCE/n)['status']=='passed',n
    assert read(ROOT/'experiments/2026-12-13_lcd-exploration/analysis.json')['verdict']=='superior'
    lcd=members_of(LCD_ZIP)
    adapter=(HERE/'helpers/s1_adapter.py').read_bytes();reference=(HERE/'helpers/spr_reference.py').read_bytes()
    assert reference==(HERE/'verify/spr_reference.py').read_bytes()
    for p in (HERE/'helpers').glob('*.py'):
        if p.name not in CHANGED:assert p.name in lcd and p.read_bytes()==lcd[p.name],p.name
    data=dict(lcd);data['s1_adapter.py']=adapter;data['s1_arm.py']=arm_source(lcd['s1_arm.py']);data['spr_reference.py']=reference
    members={n:hashlib.sha256(x).hexdigest() for n,x in sorted(data.items())}
    ref={n:hashlib.sha256(x).hexdigest() for n,x in lcd.items()}
    differs=sorted(n for n in members if members[n]!=ref.get(n))
    assert differs==sorted(CHANGED),differs
    assert set(members)==set(ref)|{'spr_reference.py'}
    (HERE/'helpers/s1_arm.py').write_bytes(data['s1_arm.py'])
    dest=HERE/'SPR_candidate.zip';write_zip(dest,data)
    flags=flags_of(data['s1_arm.py'].decode())
    assert flags==dict(flags_of(lcd['s1_arm.py'].decode()),SPRINT=True)
    assert flags['RAID_GUARD'] is True and flags['RAID_STRIKER'] is True and flags['RAID_STRIKER_CLIMB_DELAY_S']==60.0 and flags['STRIKERS']==1
    assert data['model.pth']==lcd['model.pth'] and data['R8ContestPyAgentSample01.py']==lcd['R8ContestPyAgentSample01.py']
    arms=dict(SPR=dict(base='LCD',flags=flags,sha256=sha(dest),bytes=dest.stat().st_size,members_sha256=members,reference_zip_sha256=sha(LCD_ZIP),
                       differs_from_reference=differs,added_members=['spr_reference.py']))
    save(HERE/'candidate_manifest.json',dict(status='implemented_unqualified',LCD_candidate_zip_sha256=sha(LCD_ZIP),arms=arms,
         agent_file_sha256=members['R8ContestPyAgentSample01.py'],checkpoint_bytes_unchanged=True,native_verified=False,performance_verified=False,submission_ready=False))
    print({k:(v['sha256'][:12],v['bytes'],v['differs_from_reference']) for k,v in arms.items()})


if __name__=='__main__':build()
