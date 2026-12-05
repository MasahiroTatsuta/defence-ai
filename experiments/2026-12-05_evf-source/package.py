"""EVF（自機MWSが作動している間、回避の向きを1秒ごとの control で決め直す）の1因子を足した候補ZIPを2つ作る。設計は experiments/2026-12-05_evf-design/design.md。
- EVF：EVLの候補ZIP（L2＋EV1、SHA 9ec34534…）＋EVF。EVLの候補ZIPと違うのは
  R8ContestPyAgentSample01.py（R0の Agent に、control の観測の更新の直後の1行 `_s1_control_evasion(self)` と、その import を足しただけ）・
  s1_adapter.py（E2の adapter〈E2Lの候補ZIPと同一bytes〉に EVF の関数を足しただけ）・s1_arm.py（旗 EVASION_FAST=True の1行と説明1文）・evf_reference.py（新規）。
- LF：L2の提出ZIP（実ZIP7合格、SHA 42157d50…、公開の①）＋EVF（EV1なし）。L2の提出ZIPと違うのは、上の4つと、adapterのimportに要る reference 6つ
  （e1・q2・s3・g2・t1・ev1。EVLの候補ZIPと同一bytes）。
どちらを探索に使うかは、EVL探索の判定で決める（design.md 2章）。重み・設定・ほかの判断モジュールは土台と同一bytes。"""
import ast,hashlib,zipfile
from common import HERE,ROOT,sha,save,read
L2_ZIP=ROOT/'submissions/learnerr0_l2_v120_20261128_experimental.zip'
L2_ZIP7=ROOT/'experiments/2026-11-28_l2-zip7'
EV1_SOURCE=ROOT/'experiments/2026-12-05_ev1-source'
E2_SOURCE=ROOT/'experiments/2026-12-05_e2-source'
EVL_ZIP=EV1_SOURCE/'EVL_candidate.zip'
R0_ZIP=ROOT/'submissions/learnerr0_v120_20261112_ready.zip'
FLAG_LINES='EVASION_FAST = True\n'
DOC_ADD=' EVF: while the own MWS is active, recompute the evasion direction every control call (1 s) from the current own MWS tracks.'
IMPORT='from .s1_adapter import apply_turn as _s1_apply_turn, reset_agent as _s1_reset_agent\n'
IMPORT_EVF='from .s1_adapter import apply_turn as _s1_apply_turn, reset_agent as _s1_reset_agent, control_evasion as _s1_control_evasion\n'
HOOK='\t\t\tmyAction=_s1_apply_turn(self,pIdx,parentFullName,myMotion,myObs,myMWS,myAction)\n'
RESET='\t\t_s1_reset_agent(self)\n'
CONTROL_ANCHOR='\t\tself.extractEnemyMissileObservables()\n\n\t\t#Setup collision avoider\n'
CONTROL_HOOK='\t\t_s1_control_evasion(self)\n'
LATER=['e1_reference.py','ev1_reference.py','g2_reference.py','q2_reference.py','s3_reference.py','t1_reference.py']


def transform(source):
    """S1以降の候補と同じ2つの hook（deploy の apply_turn、validate の reset）＋ EVF の control の hook。"""
    assert source.count('myAction=action[pIdx]\n')==1 and source.count('def validate(self):\n')==1 and source.count(CONTROL_ANCHOR)==1
    assert '_s1_' not in source
    out=IMPORT_EVF+source.replace('myAction=action[pIdx]\n','myAction=action[pIdx]\n'+HOOK).replace('def validate(self):\n','def validate(self):\n'+RESET)
    out=out.replace(CONTROL_ANCHOR,'\t\tself.extractEnemyMissileObservables()\n'+CONTROL_HOOK+'\n\t\t#Setup collision avoider\n')
    assert restore(out)==source
    return out


def restore(source):
    assert source.startswith(IMPORT_EVF) and source.count(HOOK)==1 and source.count(RESET)==1 and source.count(CONTROL_HOOK)==1
    return source.removeprefix(IMPORT_EVF).replace(HOOK,'').replace(RESET,'').replace(CONTROL_HOOK,'')


def members_of(path):
    with zipfile.ZipFile(path) as z:return {n:z.read(n) for n in z.namelist()}


def flags_of(text):
    return {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(text).body if isinstance(n,ast.Assign)}


def arm_source(base_arm):
    text=base_arm.decode()
    assert 'EVASION_FAST' not in text and text.count('"""')==2
    end=text.index('"""',text.index('"""')+3)
    out=text[:end]+DOC_ADD+text[end:]+FLAG_LINES
    assert flags_of(out)==dict(flags_of(text),EVASION_FAST=True)
    return out.encode()


def write_zip(dest,data):
    assert not dest.exists(),'candidate bytes immutable; delete only before any POST'
    with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(data.items()):
            zi=zipfile.ZipInfo(name,date_time=(2026,12,5,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)


def build():
    b=read(L2_ZIP7/'actual_zip.json');l7=read(L2_ZIP7/'analysis.json')
    assert l7['verdict']=='actual_ZIP7_passed' and l7['actual_zip']['sha256']==b['zip_sha256']  # L2実ZIP7の合格
    assert sha(L2_ZIP)==b['zip_sha256']=='42157d50946da9f0e9930f3e623acd6e4e9945fbaf7070bcc317e772bdd97bc4'
    l2=members_of(L2_ZIP)
    assert {n:hashlib.sha256(x).hexdigest() for n,x in l2.items()}==b['members_sha256']
    evm=read(EV1_SOURCE/'candidate_manifest.json')['arms']['EVL']
    assert sha(EVL_ZIP)==evm['sha256']=='9ec34534f3cae56dac837a57726a91162d5313b7a330a99774aef47aeb8426d8'
    for n in ('local_checks.json','l2_base_checks.json','verify_checks.json'):
        assert read(EV1_SOURCE/n)['status']=='passed',n
        assert read(E2_SOURCE/n)['status']=='passed',n
    evl=members_of(EVL_ZIP)
    e2m=read(E2_SOURCE/'candidate_manifest.json')['arms']['E2L'];e2l=members_of(E2_SOURCE/'E2L_candidate.zip')
    assert sha(E2_SOURCE/'E2L_candidate.zip')==e2m['sha256']
    adapter=(HERE/'helpers'/'s1_adapter.py').read_bytes();reference=(HERE/'helpers'/'evf_reference.py').read_bytes()
    # adapter はE2の adapter（E2Lの候補ZIPと同一bytes）へ行を足しただけ（消えた行は docstring の閉じ1行と、apply_turn の最後の return 1行の位置だけ）
    old=e2l['s1_adapter.py'].decode().splitlines();new=adapter.decode().splitlines()
    removed=[l for l in old if l not in new];assert removed==['None（またはs1_armに定数が無い）ならEV1のadapter（旗の値ごと）と同じ行動・判断を返す。"""'],removed
    import difflib
    ops=[op for op in difflib.SequenceMatcher(a=old,b=new,autojunk=False).get_opcodes() if op[0]!='equal']
    assert all(op[0] in ('insert','replace') for op in ops),ops
    # helpers の判断モジュール（adapter・arm・evf_reference 以外）は、EVLの候補ZIPの同名memberと同一bytes
    for p in (HERE/'helpers').glob('*.py'):
        if p.name not in ('s1_adapter.py','s1_arm.py','evf_reference.py'):assert p.name in evl and p.read_bytes()==evl[p.name],p.name
    r0=members_of(R0_ZIP);source=r0['R8ContestPyAgentSample01.py'].decode()
    assert evl['R8ContestPyAgentSample01.py']==l2['R8ContestPyAgentSample01.py']
    agent=transform(source).encode()
    # EVF の Agent から control の hook を消し import を戻すと、EVL・L2の Agent と同一bytes
    assert agent.decode().replace(CONTROL_HOOK,'').replace(IMPORT_EVF,IMPORT,1).encode()==evl['R8ContestPyAgentSample01.py']
    arms={}
    for arm,base,base_name,base_sha,added in (('EVF',evl,'EVL',evm['sha256'],['evf_reference.py']),('LF',l2,'L2',b['zip_sha256'],LATER+['evf_reference.py'])):
        data=dict(base);data['s1_adapter.py']=adapter;data['s1_arm.py']=arm_source(base['s1_arm.py']);data['R8ContestPyAgentSample01.py']=agent
        for n in added:data[n]=reference if n=='evf_reference.py' else evl[n]
        members={n:hashlib.sha256(x).hexdigest() for n,x in sorted(data.items())}
        ref_members={n:hashlib.sha256(x).hexdigest() for n,x in base.items()}
        differs=sorted(n for n in members if members[n]!=ref_members.get(n))
        assert differs==sorted(['R8ContestPyAgentSample01.py','s1_adapter.py','s1_arm.py']+added),differs
        assert set(members)==set(ref_members)|set(added)
        dest=HERE/f'{arm}_candidate.zip';write_zip(dest,data)
        flags=flags_of(data['s1_arm.py'].decode())
        assert flags['EVASION_FAST'] is True and 'ESCORT_RANGE_M' not in flags and 'ESCORT_RANGE_BY_ALTITUDE' not in flags
        if arm=='EVF':assert flags==dict(flags_of(evl['s1_arm.py'].decode()),EVASION_FAST=True) and flags['EVASION_TOWARD_NOSE'] is True
        else:assert flags==dict(flags_of(l2['s1_arm.py'].decode()),EVASION_FAST=True) and 'EVASION_TOWARD_NOSE' not in flags and flags['GUARD_AFTER_S']==630.0
        assert data['model.pth']==l2['model.pth']
        arms[arm]=dict(base=base_name,flags=flags,sha256=sha(dest),bytes=dest.stat().st_size,members_sha256=members,reference_zip_sha256=base_sha,
                       differs_from_reference=differs,added_members=sorted(added))
    save(HERE/'candidate_manifest.json',dict(status='implemented_unqualified',L2_submission_zip_sha256=b['zip_sha256'],EVL_candidate_zip_sha256=evm['sha256'],
         R0_ready_zip_sha256=sha(R0_ZIP),arms=arms,agent_file_sha256=hashlib.sha256(agent).hexdigest(),checkpoint_bytes_unchanged=True,
         native_verified=False,performance_verified=False,submission_ready=False))
    print({k:(v['sha256'][:12],v['bytes'],v['differs_from_reference']) for k,v in arms.items()})


if __name__=='__main__':build()
