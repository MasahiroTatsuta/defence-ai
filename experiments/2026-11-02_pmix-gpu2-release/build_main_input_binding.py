"""全4群gateを再監査し、本学習Notebookへ渡すInput SHAを固定。"""
import base64,hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];LIVE=H.parent/'2026-11-02_pmix-live-backend'
from run_gates import execute
from main_route_binding import ROLES
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def build():
 path=H/'main_input_binding.json'
 result=execute('all',H/'all_gate_plan.json');gate_path=H/'all_routes_gate.json';raw=gate_path.read_bytes()
 if result.get('status')!='all_routes_independently_verified' or read(gate_path)!=result or set(result.get('selected_attempt_by_role',{}))!=set(ROLES):raise ValueError('all-route independent gate incomplete')
 plan=read(H/'all_gate_plan.json');roles={}
 for role in ROLES:
  rel=Path(result['selected_attempt_by_role'][role]);output=Path(plan['jobs'][role]['output_relative'])
  if rel.is_absolute() or '..' in rel.parts or output.is_absolute() or '..' in output.parts:raise ValueError('unsafe selected attempt/output')
  attempt=(LIVE/'runs'/rel).resolve();root=(attempt/'job01/recovered'/output).resolve()
  if not attempt.is_relative_to((LIVE/'runs').resolve()) or not root.is_relative_to((attempt/'job01/recovered').resolve()):raise ValueError('selected output escapes archive')
  native=root/'native_verification.json';source=root/'source_receipt.json';execution=read(attempt/'job01/execution.json')
  if execution.get('role')!=role or 'masahirotatsuta/'+execution['slug']!=result['selected_kernel_ref_by_role'][role] or sha(attempt/'job01/recovered/inventory.json')!=result['inventory_sha256'][role] or not native.is_file() or not source.is_file():raise ValueError('selected route original differs')
  roles[role]={'kernel_ref':result['selected_kernel_ref_by_role'][role],'version':execution['version'],'inventory_sha256':result['inventory_sha256'][role],'native_verification_sha256':sha(native),'source_receipt_sha256':sha(source)}
 binding={'schema':'pmix-main-input-binding-v1','source_archive_sha256':result['source_archive_sha256'],'all_routes_gate_sha256':hashlib.sha256(raw).hexdigest(),'all_routes_gate_base64':base64.b64encode(raw).decode(),'roles':roles}
 if path.exists():
  if read(path)!=binding:raise ValueError('existing main input binding differs from reaudited originals')
 else:
  with path.open('x') as f:json.dump(binding,f,indent=2);f.write('\n')
 return {'status':'main_input_binding_frozen_not_launch_authorization','sha256':sha(path),'kernel_refs':[roles[r]['kernel_ref'] for r in ROLES]}
if __name__=='__main__':print(json.dumps(build(),ensure_ascii=False))
