"""実R0 ZIPへ、S1と同じ可逆な2hookと判断モジュールを追加してS2a〜S2dの4候補を作る。
agent本体（R8ContestPyAgentSample01.py）と s1_reference.py はS1aと同一bytes。変わるのは s1_adapter.py・s1_arm.py と新しい s2_reference.py だけ。"""
import ast,hashlib,zipfile
from common import HERE,ROOT,sha,save,read
BASE=ROOT/'submissions/learnerr0_v120_20261112_ready.zip'
BASE_SHA='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
S1_MANIFEST=ROOT/'experiments/2026-11-14_s1-source/candidate_manifest.json'
IMPORT='from .s1_adapter import apply_turn as _s1_apply_turn, reset_agent as _s1_reset_agent\n'
HOOK='\t\t\tmyAction=_s1_apply_turn(self,pIdx,parentFullName,myMotion,myObs,myMWS,myAction)\n'
RESET='\t\t_s1_reset_agent(self)\n'
ARMS={'S2a':dict(ALTITUDE_HOLD=True,HOLD_ALTITUDE_M=12000.0,FORCE_ESCORT_SHOT=False),
      'S2b':dict(ALTITUDE_HOLD=True,HOLD_ALTITUDE_M=12000.0,FORCE_ESCORT_SHOT=True),
      'S2c':dict(ALTITUDE_HOLD=True,HOLD_ALTITUDE_M=9000.0,FORCE_ESCORT_SHOT=True),
      'S2d':dict(ALTITUDE_HOLD=False,HOLD_ALTITUDE_M=None,FORCE_ESCORT_SHOT=True)}
HELPERS=('s1_reference.py','s2_reference.py','s1_adapter.py')
def arm_source(flags):
    return '"""S2 arm constants: one striker, altitude hold and its altitude, forced escort shot."""\nSTRIKERS = 1\nALTITUDE_HOLD = %s\nHOLD_ALTITUDE_M = %r\nFORCE_ESCORT_SHOT = %s\n'%(flags['ALTITUDE_HOLD'],flags['HOLD_ALTITUDE_M'],flags['FORCE_ESCORT_SHOT'])

def transform(source):
    assert source.count('myAction=action[pIdx]\n') == 1 and source.count('def validate(self):\n') == 1
    result=IMPORT+source.replace('myAction=action[pIdx]\n','myAction=action[pIdx]\n'+HOOK).replace('def validate(self):\n','def validate(self):\n'+RESET)
    ast.parse(result,feature_version=(3,10))
    assert restore(result)==source
    return result

def restore(source):
    assert source.startswith(IMPORT) and source.count(HOOK)==1 and source.count(RESET)==1
    return source.removeprefix(IMPORT).replace(HOOK,'').replace(RESET,'')

def build():
    assert sha(BASE)==BASE_SHA
    s1a=read(S1_MANIFEST)['arms']['S1a']['members_sha256']
    with zipfile.ZipFile(BASE) as z: base={n:z.read(n) for n in z.namelist()}
    before={n:hashlib.sha256(b).hexdigest() for n,b in base.items()}
    out={}
    for arm,flags in ARMS.items():
        data=dict(base)
        data['R8ContestPyAgentSample01.py']=transform(base['R8ContestPyAgentSample01.py'].decode()).encode()
        for name in HELPERS:data[name]=(HERE/'helpers'/name).read_bytes()
        data['s1_arm.py']=arm_source(flags).encode()
        members={n:hashlib.sha256(b).hexdigest() for n,b in sorted(data.items())}
        # S1aと違ってよいのは adapter・arm・新モジュールだけ
        differs=sorted(n for n in members if members[n]!=s1a.get(n))
        assert differs==['s1_adapter.py','s1_arm.py','s2_reference.py'],differs
        dest=HERE/f'{arm}_candidate.zip'
        assert not dest.exists(),'candidate bytes immutable; delete only before any POST'
        with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
            for name,b in sorted(data.items()):
                zi=zipfile.ZipInfo(name,date_time=(2026,11,16,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
        out[arm]=dict(flags=flags,sha256=sha(dest),bytes=dest.stat().st_size,members_sha256=members,differs_from_S1a=differs)
    save(HERE/'candidate_manifest.json',dict(status='implemented_unqualified',base_zip_sha256=BASE_SHA,base_members_sha256=before,arms=out,
         agent_file_bytes_equal_S1a=True,s1_reference_bytes_equal_S1a=True,added_members=['s1_reference.py','s2_reference.py','s1_adapter.py','s1_arm.py'],
         checkpoint_bytes_unchanged=True,native_verified=False,performance_verified=False,submission_ready=False))

if __name__=='__main__':build()
