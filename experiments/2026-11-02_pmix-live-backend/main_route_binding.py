"""本学習Notebook内で全4群gateと各Input原票のSHAを検査する候補。"""
import base64,hashlib,json
from pathlib import Path
ROLES=('Ctrain','Pmix','Pmix-route0','Pmix-route4')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verify(input_root,binding,source_sha):
 if binding.get('schema')!='pmix-main-input-binding-v1' or binding.get('source_archive_sha256')!=source_sha or set(binding.get('roles',{}))!=set(ROLES):raise ValueError('main route input binding differs')
 raw=base64.b64decode(binding['all_routes_gate_base64'],validate=True)
 if hashlib.sha256(raw).hexdigest()!=binding.get('all_routes_gate_sha256'):raise ValueError('all-route gate SHA differs')
 gate=json.loads(raw)
 if gate.get('status')!='all_routes_independently_verified' or gate.get('source_archive_sha256')!=source_sha or set(gate.get('inventory_sha256',{}))!=set(ROLES) or set(gate.get('selected_kernel_ref_by_role',{}))!=set(ROLES):raise ValueError('all-route gate incomplete')
 files=list(Path(input_root).rglob('native_verification.json'));checked={}
 for role in ROLES:
  pin=binding['roles'][role]
  if pin.get('kernel_ref')!=gate['selected_kernel_ref_by_role'][role] or pin.get('inventory_sha256')!=gate['inventory_sha256'][role]:raise ValueError('route role identity differs')
  matches=[p for p in files if sha(p)==pin['native_verification_sha256']]
  if len(matches)!=1:raise ValueError('route native report missing or ambiguous')
  path=matches[0];native=json.loads(path.read_bytes());row=native.get('arms',{}).get(role,{})
  if native.get('status')!='passed' or native.get('mode')!='smoke' or set(native.get('arms',{}))!={role} or row.get('status')!='passed' or row.get('completed_matches')!=4 or type(row.get('optimizer_updates')) is not int or row['optimizer_updates']<32 or row.get('strict_cpu_load') is not True:raise ValueError('route native report incomplete')
  receipt=path.parent/'source_receipt.json'
  if not receipt.is_file() or sha(receipt)!=pin['source_receipt_sha256']:raise ValueError('route Source receipt missing or changed')
  value=json.loads(receipt.read_bytes())
  if value.get('schema')!='shared-source-input-v1' or value.get('status')!='all_members_verified' or value.get('source_output_copies')!=0 or value.get('reference',{}).get('archive',{}).get('sha256')!=source_sha:raise ValueError('route Source receipt differs')
  checked[role]={'kernel_ref':pin['kernel_ref'],'native_verification_sha256':pin['native_verification_sha256'],'source_receipt_sha256':pin['source_receipt_sha256'],'inventory_sha256':pin['inventory_sha256']}
 return {'status':'all_route_inputs_bound','all_routes_gate_sha256':binding['all_routes_gate_sha256'],'source_archive_sha256':source_sha,'roles':checked,'performance_samples_added':0}
