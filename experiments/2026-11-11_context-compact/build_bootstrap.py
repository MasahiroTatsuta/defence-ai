"""CPU-only initial adapter contract and immutable Zero ZIP; no POST here."""
import ast
import base64
import gzip
import hashlib
import json
from pathlib import Path
from common import HERE, ROOT, read, save, sha

PARENT = ROOT/'experiments/2026-11-06_v120-native-source'


def template(name):
    tree = ast.parse((PARENT/'build.py').read_text())
    return next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == name for t in node.targets))


THIRD = '''assert state['status']=='ready'
run([PY,'-B',str(HELPERS/'native_contract.py'),'SubmissionAgent',str(HELPERS/'model_fixture.json.gz'),str(OUT/'contract')],OUT/'contract.log',timeout=1200,deadline=DEADLINE,cwd=REPO,env=env)
contract=read(OUT/'contract/model_contract.json');assert contract['status']=='passed'
assert contract['initial_checkpoint_saved_before_artificial_update']
members={n:(REPO/'SubmissionAgent'/n).read_bytes() for n in SPEC['bindings']['weights']['R0']['members_sha256']}
for n,pin in SPEC['bindings']['weights']['R0']['members_sha256'].items():assert hashlib.sha256(members[n]).hexdigest()==pin
entry=members['__init__.py'].decode()
old='from .R8ContestTorchNNSampleForHandyRL import R8ContestTorchNNSampleForHandyRL'
assert entry.count(old)==1
entry=entry.replace(old,'from .residual_model import SwitchResidualModel as R8ContestTorchNNSampleForHandyRL')
members['__init__.py']=(entry+'\\nRESIDUAL_MODEL = True\\n').encode()
members['residual_model.py']=(HELPERS/'residual_model.py').read_bytes()
members['model.pth']=(OUT/'contract/initial_model.pth').read_bytes()
checkpoint=json.loads(members['checkpoint.json'])
checkpoint.update(sha256=contract['initial_checkpoint_sha256'],base_model_sha256=SPEC['bindings']['weights']['R0']['model_sha256'],kind='zero_residual_initialization_not_trained',native_contract_sha256=sha(OUT/'contract/model_contract.json'))
members['checkpoint.json']=(json.dumps(checkpoint,ensure_ascii=False,indent=2)+'\\n').encode()
dest=OUT/'SwitchResidual_zero.zip'
with zipfile.ZipFile(dest,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as archive:
 for n,b in sorted(members.items()):
  info=zipfile.ZipInfo(n,date_time=(2026,11,11,0,0,0));info.external_attr=0o100644<<16;info.compress_type=zipfile.ZIP_DEFLATED;archive.writestr(info,b)
save(OUT/'zero_manifest.json',dict(status='initial_package_native_sampling_pending',zip_sha256=sha(dest),bytes=dest.stat().st_size,members_sha256={n:hashlib.sha256(b).hexdigest() for n,b in members.items()},model_contract_sha256=sha(OUT/'contract/model_contract.json'),base_R0_SHA_unchanged=True,performance_samples_added=0))
state.update(status='native_checked',completed=[contract]);save(OUT/'summary.json',state)
'''


def build(dest):
    assert read(HERE/'seed_binding.json')['status'] == 'audited_reserved'
    assert read(HERE/'live/seed_completion.json')['status'] == 'all_seed_audits_passed'
    assert read(HERE/'budget.json')['total_reserved_bytes'] <= 16*1024**3
    source = read(PARENT/'source_manifest.json')
    assert source['source_sha256'] == '2b3278da759ffcf47918ff19b2ced589b446e33d5fa7789408df89c457cd69f2'
    extensions = {name:base64.b64encode((HERE/name).read_bytes()).decode()
                  for name in ('residual_model.py','native_contract.py','model_fixture.json.gz')}
    extension_sha = {name:sha(HERE/name) for name in extensions}
    job = dict(id='context_bootstrap', phase='bootstrap', cards=[dict(variant='R0')],
               session_seconds=3600, output_cap_bytes=14*1024**2, all_raw_cap_bytes=16*1024**2)
    first = template('FIRST').replace("'v120n_'", "'context_'")
    first = first.replace("assert SPEC==SOURCE['spec']", """assert SPEC==SOURCE['spec']
for n,b in EXTENSIONS.items():
 assert Path(n).name==n and not (HELPERS/n).exists()
 (HELPERS/n).write_bytes(base64.b64decode(b));assert sha(HELPERS/n)==EXTENSION_SHA[n]
save(OUT/'extension_binding.json',dict(files=EXTENSION_SHA,protocol_sha256=PROTOCOL_SHA,seed_binding_sha256=SEED_SHA))
""")
    first = first.replace("project(JOB['cards'][0]['variant'])", "project('R0')\nshutil.copy2(HELPERS/'residual_model.py',REPO/'SubmissionAgent/residual_model.py')")
    start = first.index("op=SPEC['bindings']['opponents']['B26'];")
    end = first.index("state['status']='inputs_checked'", start)
    first = first[:start] + first[end:]
    payload = dict(SOURCE=source, JOB=job, CLOCK=read(HERE/'clock.json'), EXTENSIONS=extensions,
                   EXTENSION_SHA=extension_sha, PROTOCOL_SHA=sha(HERE/'protocol.json'), SEED_SHA=sha(HERE/'seed_binding.json'))
    packed = base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
    cells = ["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+first,
             template('SECOND'), THIRD, template('FOURTH')]
    for cell in cells: ast.parse(cell, feature_version=(3,10))
    dest=Path(dest)
    dest.mkdir(parents=True,exist_ok=False)
    spec=dict(source['spec'])
    spec.update(kernel_inputs=source['spec']['kernel_inputs']+['masahirotatsuta/defence-ai531'],
                extension_sha256=extension_sha, protocol_sha256=sha(HERE/'protocol.json'),
                seed_binding_sha256=sha(HERE/'seed_binding.json'), new_scope='CPU_initial_adapter_contract_only')
    save(dest/'spec.json',spec)
    save(dest/'job.json',job)
    save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,
         metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),
         cells=[dict(cell_type='code',metadata={},id='context-'+str(i),execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
    return dict(status='built_not_posted',notebook_sha256=sha(dest/'notebook.ipynb'))


if __name__=='__main__':
    import sys
    print(json.dumps(build(sys.argv[1])))
