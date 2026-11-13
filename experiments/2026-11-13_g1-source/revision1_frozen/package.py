"""実R0 ZIPから可逆な2hookと独立stdlibモジュールだけを追加する。"""
import ast,hashlib,json,zipfile
from common import HERE,ROOT,sha,save
BASE=ROOT/'submissions/learnerr0_v120_20261112_ready.zip'
BASE_SHA='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
IMPORT='from .g1_adapter import apply_turn as _g1_apply_turn, reset_agent as _g1_reset_agent\n'
HOOK='\t\t\tmyAction=_g1_apply_turn(self,pIdx,parentFullName,myMotion,myObs,myMWS,myAction)\n'
RESET='\t\t_g1_reset_agent(self)\n'


def transform(source):
    assert source.count('myAction=action[pIdx]') == 1
    assert source.count('def validate(self):') == 1
    result=IMPORT+source.replace('myAction=action[pIdx]\n','myAction=action[pIdx]\n'+HOOK).replace('def validate(self):\n','def validate(self):\n'+RESET)
    ast.parse(result,feature_version=(3,10))
    assert restore(result)==source
    return result


def restore(source):
    assert source.startswith(IMPORT) and source.count(HOOK)==1 and source.count(RESET)==1
    return source.removeprefix(IMPORT).replace(HOOK,'').replace(RESET,'')


def build():
    assert sha(BASE)==BASE_SHA
    with zipfile.ZipFile(BASE) as z: data={n:z.read(n) for n in z.namelist()}
    before={n:hashlib.sha256(b).hexdigest() for n,b in data.items()}
    data['R8ContestPyAgentSample01.py']=transform(data['R8ContestPyAgentSample01.py'].decode()).encode()
    for name in ('g1_reference.py','g1_adapter.py'):data[name]=(HERE/'helpers'/name).read_bytes()
    dest=HERE/'G1_candidate.zip'
    assert not dest.exists(),'candidate bytes immutable'
    with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED) as z:
        for name,b in sorted(data.items()):
            zi=zipfile.ZipInfo(name,date_time=(2026,11,13,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
    save(HERE/'candidate_manifest.json',dict(status='implemented_unqualified',base_zip_sha256=BASE_SHA,sha256=sha(dest),bytes=dest.stat().st_size,
         members_sha256={n:hashlib.sha256(b).hexdigest() for n,b in data.items()},base_members_sha256=before,
         changed_base_members=['R8ContestPyAgentSample01.py'],added_members=['g1_reference.py','g1_adapter.py'],
         checkpoint_bytes_unchanged=True,NN_and_Policy_source_bytes_unchanged=True,deploy_undo_byte_exact=True,validate_reset_undo_byte_exact=True,
         native_verified=False,performance_verified=False,submission_ready=False))

if __name__=='__main__':build()
