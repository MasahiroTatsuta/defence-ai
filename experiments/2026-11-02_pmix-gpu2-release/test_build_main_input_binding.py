"""4群gateから本学習Input票を作り、Notebook側で再照合する。"""
import json,tempfile
from pathlib import Path
import build_main_input_binding as b
from main_route_binding import ROLES,verify
def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v))
with tempfile.TemporaryDirectory() as d:
 root=Path(d);b.H=root/'release';b.H.mkdir();b.LIVE=root/'live';b.LIVE.mkdir();gate={'status':'all_routes_independently_verified','source_archive_sha256':'source','selected_attempt_by_role':{},'selected_kernel_ref_by_role':{},'inventory_sha256':{}};plan={'jobs':{}}
 for i,role in enumerate(ROLES):
  name='attempt'+str(i);attempt=b.LIVE/'runs'/name;output=attempt/'job01/recovered/files/out';ref='masahirotatsuta/defence-ai'+str(500+i)
  save(attempt/'job01/execution.json',{'role':role,'slug':'defence-ai'+str(500+i),'version':1});save(attempt/'job01/recovered/inventory.json',{'synthetic':i})
  save(output/'native_verification.json',{'status':'passed','mode':'smoke','arms':{role:{'status':'passed','completed_matches':4,'optimizer_updates':32,'strict_cpu_load':True}}});save(output/'source_receipt.json',{'schema':'shared-source-input-v1','status':'all_members_verified','source_output_copies':0,'reference':{'archive':{'sha256':'source'}}})
  gate['selected_attempt_by_role'][role]=name;gate['selected_kernel_ref_by_role'][role]=ref;gate['inventory_sha256'][role]=b.sha(attempt/'job01/recovered/inventory.json');plan['jobs'][role]={'output_relative':'files/out'}
 save(b.H/'all_routes_gate.json',gate);save(b.H/'all_gate_plan.json',plan);b.execute=lambda *a:gate
 result=b.build();binding=b.read(b.H/'main_input_binding.json');assert result['status']=='main_input_binding_frozen_not_launch_authorization' and verify(b.LIVE/'runs',binding,'source')['status']=='all_route_inputs_bound'
 assert b.build()==result
 binding['source_archive_sha256']='tampered';save(b.H/'main_input_binding.json',binding)
 try:b.build();raise AssertionError('changed binding accepted')
 except ValueError:pass
print('main Input builder: selected 4-gate originals bind to notebook-side SHA validation')
