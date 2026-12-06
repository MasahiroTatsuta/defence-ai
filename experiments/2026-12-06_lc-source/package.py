"""LC（L2＋探索を通った因子の組み合わせ、experiments/2026-12-06_lc-design）の候補ZIPを作る。新しい対戦0、POST0。
LC：L2の提出ZIP（実ZIP7合格、SHA 42157d50…、公開の①）＋選んだ因子（E2・EVF・PD・RC の部分集合、2つ以上）。L2の提出ZIPと違うのは次だけ。
- s1_adapter.py：RCL の候補ZIPの adapter（E2〈E1の段〉・PD・RC・EVF の段をすべて含み、どれも旗で切り替える）に、PD2 の直し
  （_own_missiles で先に isAlive を読み、生きていない弾は発射済みに数える。experiments/2026-12-06_pd2-design）を入れたもの。RCL の adapter との違いはその数行だけ。
- s1_arm.py：L2 の arm に、選んだ因子の説明1文と旗の行を、因子の順（E2・EVF・PD・RC）に足しただけ（文と行は各因子の候補ZIPの package.py と同じ）。
- adapter の import に要る reference 9つ（e1・ev1・evf・g2・pd・q2・rc・s3・t1。RCL の候補ZIPと同一bytes）。
- EVF を選んだときだけ、Agent本体（R8ContestPyAgentSample01.py）を LF の候補ZIPのもの（control の hook を足したもの）にする。
  LF の Agent本体は L2 のものと、import の1行（control_evasion を足す）と control の中の1行（_s1_control_evasion(self)）だけが違う。
重み・設定・ほかの判断モジュールは L2 と同一bytes。
使い方：
  python3 -B package.py arm E2,EVF,PD,RC      helpers/s1_arm.py を、その因子の組の arm にする（手元検査の前）。
  python3 -B package.py trial E2,PD <dest.zip> 試しのZIPを dest に作る（手元検査用、manifest は書かない）。
  python3 -B package.py build                  ../2026-12-06_lc-design/selection.json の chosen で LC_candidate.zip と candidate_manifest.json を作る。"""
import ast,difflib,hashlib,importlib.util,sys,zipfile
from pathlib import Path
from common import HERE,ROOT,sha,save,read
# PD2 の直しの照合（fix_diff）を、PD2 の package.py と同じ関数で使う（PD2 の common を一時的に読み込む）
_pspec=importlib.util.spec_from_file_location('pd2_package',ROOT/'experiments/2026-12-06_pd2-source/package.py')
PD2=importlib.util.module_from_spec(_pspec);sys.modules['pd2_package']=PD2
_saved=sys.path[:];sys.path.insert(0,str(ROOT/'experiments/2026-12-06_pd2-source'));_common=sys.modules.pop('common')
try:_pspec.loader.exec_module(PD2)
finally:sys.modules['common']=_common;sys.path[:]=_saved
FACTORS=('E2','EVF','PD','RC')
L2_ZIP=ROOT/'submissions/learnerr0_l2_v120_20261128_experimental.zip'
L2_ZIP7=ROOT/'experiments/2026-11-28_l2-zip7'
RC_SOURCE=ROOT/'experiments/2026-12-06_rc-source';RC_ZIP=RC_SOURCE/'RCL_candidate.zip'
EVF_SOURCE=ROOT/'experiments/2026-12-05_evf-source';LF_ZIP=EVF_SOURCE/'LF_candidate.zip'
SELECTION=ROOT/'experiments/2026-12-06_lc-design/selection.json'
R0_ZIP=ROOT/'submissions/learnerr0_v120_20261112_ready.zip'
# 各因子の候補ZIPの package.py と同じ旗の行と説明の文（E2：e2-source、EVF：evf-source、PD：pd-source、RC：rc-source）
FLAG_LINES=dict(E2='ESCORT_RANGE_HOLD = True\nESCORT_RANGE_M = 30000.0\n',EVF='EVASION_FAST = True\n',PD='POST_LAUNCH_DRAG = True\n',RC='SHOT_RANGE_CAP = True\n')
FLAGS=dict(E2=dict(ESCORT_RANGE_HOLD=True,ESCORT_RANGE_M=30000.0),EVF=dict(EVASION_FAST=True),PD=dict(POST_LAUNCH_DRAG=True),RC=dict(SHOT_RANGE_CAP=True))
DOC_ADD=dict(
  E2=' E2: target 0 on an escort track farther than 30 km (3D), at any altitude (the E1 step with a 30 km limit).',
  EVF=' EVF: while the own MWS is active, recompute the evasion direction every control call (1 s) from the current own MWS tracks.',
  PD=' PD: a support fighter turns directly away from the estimated target of its latest own missile for 15 s after the launch, unless another rule set the turn or the own MWS is active.',
  RC=' RC: every fighter caps its shot threshold (the RNorm limit) at 0.3 while its final target is a track below 8,000 m that is not identified as the enemy escort.')
SOURCES=dict(E2=('experiments/2026-12-05_e2-source','E2L'),EVF=('experiments/2026-12-05_evf-source','LF'),PD=('experiments/2026-12-06_pd2-source','PDL'),RC=('experiments/2026-12-06_rc-source','RCL'))
REFS=['e1_reference.py','ev1_reference.py','evf_reference.py','g2_reference.py','pd_reference.py','q2_reference.py','rc_reference.py','s3_reference.py','t1_reference.py']
AGENT='R8ContestPyAgentSample01.py'
L2_SHA='42157d50946da9f0e9930f3e623acd6e4e9945fbaf7070bcc317e772bdd97bc4'
RC_SHA='aea4151811fd3a76760ed8e0d2bd6052ca20ff3f78645c5a7153ad4cfc7c2d9d'
LF_SHA='15c10a950f7c'   # 頭12桁（evf-source の candidate_manifest.json で全桁を照合する）


def members_of(path):
    with zipfile.ZipFile(path) as z:return {n:z.read(n) for n in z.namelist()}


def flags_of(text):
    return {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(text).body if isinstance(n,ast.Assign)}


def parse(spec):
    chosen=tuple(f for f in FACTORS if f in set(spec.split(',')))
    assert len(chosen)==len(spec.split(',')) and chosen,spec
    return chosen


def arm_text(l2_arm,chosen):
    text=l2_arm.decode()
    assert all(k not in text for f in FACTORS for k in FLAGS[f]) and text.count('"""')==2
    end=text.index('"""',text.index('"""')+3)
    out=text[:end]+''.join(DOC_ADD[f] for f in chosen)+text[end:]+''.join(FLAG_LINES[f] for f in chosen)
    want=dict(flags_of(text))
    for f in chosen:want.update(FLAGS[f])
    assert flags_of(out)==want
    return out.encode()


def sources():
    """土台と部品の bytes を照合して返す：L2 の提出ZIP（実ZIP7合格）、RCL・LF の候補ZIP（各因子の手元検査の合格）。"""
    b=read(L2_ZIP7/'actual_zip.json');l7=read(L2_ZIP7/'analysis.json')
    assert l7['verdict']=='actual_ZIP7_passed' and l7['actual_zip']['sha256']==b['zip_sha256']==sha(L2_ZIP)==L2_SHA
    l2=members_of(L2_ZIP);assert {n:hashlib.sha256(x).hexdigest() for n,x in l2.items()}==b['members_sha256']
    for f,(d,arm) in SOURCES.items():
        m=read(ROOT/d/'candidate_manifest.json')['arms'][arm]
        assert sha(ROOT/d/(arm+'_candidate.zip'))==m['sha256'] and m['flags']==dict(flags_of(l2['s1_arm.py'].decode()),**FLAGS[f]),(f,arm)
        for n in ('local_checks.json','l2_base_checks.json','verify_checks.json'):assert read(ROOT/d/n)['status']=='passed',(f,n)
    assert sha(RC_ZIP)==RC_SHA and sha(LF_ZIP).startswith(LF_SHA)
    rcz=members_of(RC_ZIP);lfz=members_of(LF_ZIP)
    # LC の reference は RCL の候補ZIPと同一bytes（helpers の判断モジュールも、s1_arm・s1_adapter 以外は RCL の同名memberと同一bytes）
    for p in (HERE/'helpers').glob('*.py'):
        if p.name not in ('s1_arm.py','s1_adapter.py'):assert p.name in rcz and p.read_bytes()==rcz[p.name],p.name
    # LC の adapter は RCL の adapter に PD2 の直しを入れたもの：違いは、PD2 の package.py が PD の adapter に対して照合したのと同じ数行だけ
    fix=PD2.fix_diff(rcz['s1_adapter.py'].decode(),(HERE/'helpers'/'s1_adapter.py').read_text())
    assert fix==read(ROOT/'experiments/2026-12-06_pd2-source/candidate_manifest.json')['arms']['PDL']['adapter_fix'],fix
    # LF の Agent本体は、L2 の Agent本体と import の1行・control の中の1行だけが違う（EVF の control の hook）
    a,b2=l2[AGENT].decode().splitlines(),lfz[AGENT].decode().splitlines()
    removed=[l for l in a if l not in b2];added=[l for l in b2 if l not in a]
    assert removed==['from .s1_adapter import apply_turn as _s1_apply_turn, reset_agent as _s1_reset_agent'],removed
    assert added==['from .s1_adapter import apply_turn as _s1_apply_turn, reset_agent as _s1_reset_agent, control_evasion as _s1_control_evasion','\t\t_s1_control_evasion(self)'],added
    assert b'_s1_control_evasion' not in l2[AGENT] and rcz[AGENT]==l2[AGENT]
    # RCL・LF の adapter はどちらも control_evasion を持つ（LF の adapter は RC の段の無い前の版）
    assert b'def control_evasion' in rcz['s1_adapter.py']
    return l2,rcz,lfz


def members_for(chosen,l2,rcz,lfz):
    data=dict(l2);data['s1_adapter.py']=(HERE/'helpers'/'s1_adapter.py').read_bytes();data['s1_arm.py']=arm_text(l2['s1_arm.py'],chosen)
    for n in REFS:data[n]=rcz[n]
    if 'EVF' in chosen:data[AGENT]=lfz[AGENT]
    differs=sorted(n for n in data if data[n]!=l2.get(n))
    want=sorted(['s1_adapter.py','s1_arm.py']+REFS+([AGENT] if 'EVF' in chosen else []))
    assert differs==want,(differs,want)
    assert data['model.pth']==l2['model.pth'] and set(data)==set(l2)|set(REFS)
    return data,differs


def write_zip(dest,data):
    assert not dest.exists(),'candidate bytes immutable; delete only before any POST'
    with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(data.items()):
            zi=zipfile.ZipInfo(name,date_time=(2026,12,6,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)


def write_arm(chosen):
    l2=members_of(L2_ZIP)
    (HERE/'helpers'/'s1_arm.py').write_bytes(arm_text(l2['s1_arm.py'],chosen))
    print('helpers/s1_arm.py =',chosen)


def trial(chosen,dest):
    l2,rcz,lfz=sources();data,differs=members_for(chosen,l2,rcz,lfz);write_zip(Path(dest),data)
    return dict(chosen=list(chosen),sha256=sha(dest),bytes=Path(dest).stat().st_size,differs_from_reference=differs)


def build():
    sel=read(SELECTION);chosen=tuple(sel['chosen'])
    assert sel['status']=='selected' and len(chosen)>=2 and chosen==tuple(f for f in FACTORS if f in chosen),sel['chosen']
    l2,rcz,lfz=sources();data,differs=members_for(chosen,l2,rcz,lfz)
    assert (HERE/'helpers'/'s1_arm.py').read_bytes()==data['s1_arm.py'],'run "package.py arm" for the chosen factors first'
    flags=flags_of(data['s1_arm.py'].decode())
    assert flags==sel['lc_flags'],(flags,sel['lc_flags'])
    dest=HERE/'LC_candidate.zip';write_zip(dest,data)
    members={n:hashlib.sha256(x).hexdigest() for n,x in sorted(data.items())}
    arms=dict(LC=dict(base='L2',chosen=list(chosen),flags=flags,sha256=sha(dest),bytes=dest.stat().st_size,members_sha256=members,reference_zip_sha256=L2_SHA,
                      differs_from_reference=differs,agent_file='LF (control hook)' if 'EVF' in chosen else 'L2'))
    save(HERE/'candidate_manifest.json',dict(status='implemented_unqualified',selection_SHA256=sha(SELECTION),L2_submission_zip_sha256=L2_SHA,RCL_candidate_zip_sha256=RC_SHA,
         LF_candidate_zip_sha256=sha(LF_ZIP),R0_ready_zip_sha256=sha(R0_ZIP),arms=arms,checkpoint_bytes_unchanged=True,native_verified=False,performance_verified=False,submission_ready=False))
    print({k:(v['sha256'][:12],v['bytes'],v['chosen'],v['differs_from_reference']) for k,v in arms.items()})


if __name__=='__main__':
    cmd=sys.argv[1] if len(sys.argv)>1 else 'build'
    if cmd=='arm':write_arm(parse(sys.argv[2]))
    elif cmd=='trial':print(trial(parse(sys.argv[2]),sys.argv[3]))
    elif cmd=='build':build()
    else:raise SystemExit(__doc__)
