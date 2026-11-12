"""Immutable private CPU Source contract, then native matches from that saved ZIP."""
import ast,json
from pathlib import Path
from common import HERE,read,save,sha
import build_comparison as base

CONTRACT='''assert state['status']=='ready'
project('SwitchResidual')
settings=OUT/'candidate_binding.json';save(settings,CANDIDATE)
run([PY,'-B',str(HELPERS/'half_contract.py'),str(HELPERS/'model_fixture.json.gz'),str(settings),str(OUT/'half_contract.json')],OUT/'half_contract.log',timeout=1200,deadline=DEADLINE,cwd=REPO,env=env)
assert read(OUT/'half_contract.json')['status']=='passed'
from canonical_package import make
data=make({p.name:p.read_bytes() for p in (REPO/'SubmissionAgent').iterdir() if p.is_file()})
assert hashlib.sha256(data).hexdigest()==CANDIDATE['zip_sha256']
(OUT/'SwitchResidual_half_candidate.zip').write_bytes(data)
save(OUT/'source_manifest_half.json',dict(status='CPU_contract_passed_native_pending',zip_sha256=CANDIDATE['zip_sha256'],members_sha256=CANDIDATE['members_sha256'],model_sha256=CANDIDATE['model_sha256'],bound=.25))
state.update(status='native_checked',completed=[]);save(OUT/'summary.json',state)
'''

NATIVE_PROJECT='''
shutil.copytree(REPO/'SubmissionAgent',REPO/'BaseR0')
hits=[p for p in find_inputs('/kaggle/input','SwitchResidual_half_candidate.zip') if sha(p)==CANDIDATE['zip_sha256']];assert len(hits)==1
extract_zip(hits[0],REPO/'BaseTrained',CANDIDATE['members_sha256'],CANDIDATE['zip_sha256'])
def project(arm):
 target=REPO/'SubmissionAgent'
 if target.exists():shutil.rmtree(target)
 shutil.copytree(REPO/('BaseR0' if arm=='R0' else 'BaseTrained'),target)
'''

def notebook(job,dest):
 assert read(HERE/'seed_binding.json')['status']=='audited_reserved'
 original_project,original_third=base.PROJECT,base.THIRD
 if job['phase']=='contract':
  project=original_project.replace("(REPO/'BaseTrained/model_config.json').write_text(CANDIDATE['model_config_bytes'])", """(REPO/'BaseTrained/model_config.json').write_text(CANDIDATE['model_config_bytes'])
shutil.copytree(REPO/'BaseTrained',REPO/'OriginalTrained')
(REPO/'BaseTrained/residual_model.py').write_text(HALF_MODEL)
""")
  base.PROJECT,base.THIRD=project,CONTRACT
 else:
  gate=read(HERE/'source_binding.json');assert gate['status']=='CPU_source_all_recovered_verified'
  base.PROJECT=NATIVE_PROJECT
  base.THIRD=original_third.replace('<=4*1024**2','<=3*1024**2')
 try:spec=base.notebook(job,dest)
 finally:base.PROJECT,base.THIRD=original_project,original_third
 dest=Path(dest);nb=read(dest/'notebook.ipynb')
 if job['phase']=='contract':
  # Binary fixture stays in /tmp helpers, never in the submitted Agent package.
  import base64
  nb['cells'][0]['source']='HALF_MODEL='+repr((HERE/'half_model.py').read_text())+'\n'+nb['cells'][0]['source']
  nb['cells'][0]['source']+="(HELPERS/'model_fixture.json.gz').write_bytes(base64.b64decode("+repr(base64.b64encode((HERE/'model_fixture.json.gz').read_bytes()).decode())+"))\n"
 else:spec['kernel_inputs']=read(base.PARENT/'source_manifest.json')['spec']['kernel_inputs']+['masahirotatsuta/defence-ai531',gate['kernel_ref']]
 spec['half_protocol_sha256']=sha(HERE/'protocol.json');spec['seed_binding_sha256']=sha(HERE/'seed_binding.json')
 for c in nb['cells']:ast.parse(c['source'],feature_version=(3,10))
 save(dest/'notebook.ipynb',nb);save(dest/'spec.json',spec);return spec
