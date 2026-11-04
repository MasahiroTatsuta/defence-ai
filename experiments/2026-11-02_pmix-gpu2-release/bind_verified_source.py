"""実回収Source 497を4群テンプレートに固定し、起動拒否は維持する。"""
import ast,hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];LIVE=ROOT/'experiments/2026-11-02_pmix-live-backend'
def sha(b):return hashlib.sha256(b).hexdigest()
old=json.loads((H/'source_reference.json').read_text());new=json.loads((H/'source_input_reference.json').read_text())
gate=json.loads((LIVE/'runs/source_input_defence-ai497/source_gate.json').read_text())
assert gate['status']=='all_source_api_outputs_verified' and gate['kernel_ref']=='masahirotatsuta/defence-ai497' and gate['source_archive_sha256']==new['archive']['sha256']
result={'status':'source_bound_templates_not_launch_authorized','source_gate_sha256':sha((LIVE/'runs/source_input_defence-ai497/source_gate.json').read_bytes()),'source_ref':gate['kernel_ref'],'source_version':1,'source_archive_sha256':new['archive']['sha256'],'notebook_sha256_by_role':{},'launch_ready':False}
for role in ('Ctrain','Pmix','Pmix-route0','Pmix-route4'):
 doc=json.loads((LIVE/f'notebook_{role}_v2.ipynb').read_text());cell=doc['cells'][0]['source'];before='REFERENCE='+repr(old);after='REFERENCE='+repr(new)
 assert cell.count(before)==1 and 'UNBOUND TEMPLATE' in cell
 assert cell.count("rglob('pmix_preview_v4.zip')")==1
 doc['cells'][0]['source']=cell.replace(before,after).replace("rglob('pmix_preview_v4.zip')","rglob('pmix_sources.zip')")
 verifier=doc['cells'][3]['source']
 path_pattern="verify_path=Path('/tmp')/(SPEC['run_name']+'_native_verify.py');clock_path=Path('/tmp')/(SPEC['run_name']+'_offset_clock.py')"
 corrected="verify_dir=Path('/tmp')/(SPEC['run_name']+'_verify');verify_dir.mkdir(exist_ok=False)\n    verify_path=verify_dir/'native_verify.py';clock_path=verify_dir/'offset_clock.py'"
 if verifier.count(path_pattern)!=1:raise ValueError('native verifier import contract changed')
 doc['cells'][3]['source']=verifier.replace(path_pattern,corrected)
 for c in doc['cells']:ast.parse(c['source'],feature_version=(3,10))
 path=H/f'notebook_{role}_source497_v4.ipynb'
 if path.exists():raise FileExistsError(path)
 path.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n');result['notebook_sha256_by_role'][role]=sha(path.read_bytes())
path=H/'source497_template_binding_v4.json'
if path.exists():raise FileExistsError(path)
path.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result))
