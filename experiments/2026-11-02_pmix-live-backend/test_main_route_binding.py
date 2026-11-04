"""本学習前に4群Input原票と独立gate SHAを照合し改変を拒否する。"""
import base64,hashlib,json,tempfile
from pathlib import Path
import main_route_binding as m
def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v))
with tempfile.TemporaryDirectory() as d:
 root=Path(d);roles={};gate={'status':'all_routes_independently_verified','source_archive_sha256':'source','inventory_sha256':{},'selected_kernel_ref_by_role':{}}
 for i,role in enumerate(m.ROLES):
  folder=root/role;ref='owner/'+role;inv='inventory'+str(i);gate['inventory_sha256'][role]=inv;gate['selected_kernel_ref_by_role'][role]=ref
  native={'status':'passed','mode':'smoke','arms':{role:{'status':'passed','completed_matches':4,'optimizer_updates':32,'strict_cpu_load':True}}};receipt={'schema':'shared-source-input-v1','status':'all_members_verified','source_output_copies':0,'reference':{'archive':{'sha256':'source'}}}
  save(folder/'native_verification.json',native);save(folder/'source_receipt.json',receipt);roles[role]={'kernel_ref':ref,'inventory_sha256':inv,'native_verification_sha256':m.sha(folder/'native_verification.json'),'source_receipt_sha256':m.sha(folder/'source_receipt.json')}
 raw=json.dumps(gate).encode();binding={'schema':'pmix-main-input-binding-v1','source_archive_sha256':'source','all_routes_gate_sha256':hashlib.sha256(raw).hexdigest(),'all_routes_gate_base64':base64.b64encode(raw).decode(),'roles':roles}
 assert m.verify(root,binding,'source')['status']=='all_route_inputs_bound'
 (root/'Pmix-route4/source_receipt.json').write_text('{}')
 try:m.verify(root,binding,'source');raise AssertionError('changed Source receipt accepted')
 except ValueError:pass
print('main input binding: all four synthetic reports and gate verified; altered receipt rejected')
