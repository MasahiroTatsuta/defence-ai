"""旧nativeの全失敗/重複を引継ぎ、全将来予約と共有128MiBを維持。"""
from common import HERE,ROOT,read,save,sha,stamp
from prepare import PARENT,DESIGN
MIB=1024**2
def bytes_under(path):return sum(p.stat().st_size for p in path.rglob('*') if p.is_file()) if path.exists() else 0
def snapshot(extra=None):
 budget=read(DESIGN/'full_pipeline_budget.json');parent=read(HERE/'parent_binding.json')
 assert sha(DESIGN/'full_pipeline_budget.json')==parent['budget_sha256'] and sha(PARENT/'closure.json')==parent['native_closure_sha256']
 pool=parent['native_retry_debit_bytes'];selected={};details=[]
 attempts=sorted(p for p in (HERE/'runs').glob('*') if (p/'job01/post_once.lock').exists())
 pool+=sum(bytes_under(p) for p in (HERE/'runs').glob('*') if p.is_dir() and not (p/'job01/post_once.lock').exists())
 for p in attempts:
  j=read(p/'job.json');key=j['id'];failure=(p/'failure.json').exists();closed=(p/'job01/recovered/inventory.json').exists()
  entitled=key not in selected and not failure
  if entitled:selected[key]=p
  charge=0 if entitled and closed else 16*MIB if entitled else bytes_under(p) if closed else j['all_raw_cap_bytes']+16*MIB
  pool+=charge;details.append(dict(attempt=p.name,pool_bytes=charge,base_entitlement=entitled,closed=closed))
 if extra:pool+=16*MIB if extra['id'] not in selected else extra['all_raw_cap_bytes']+16*MIB
 assert pool<=budget['new_components']['shared_failure_and_nonresponse_retry'],'shared failed/duplicate reservation exhausted'
 metadata=bytes_under(HERE)-bytes_under(HERE/'runs')+sum(p.stat().st_size for p in PARENT.rglob('*') if p.is_file() and 'runs' not in p.relative_to(PARENT).parts and p.name!='v120_native_source.zip')
 assert metadata<=budget['new_components']['new_protocol_metadata'],'combined metadata exceeds8MiB'
 result=dict(status='within_all_future_reservations',at=stamp(),reserved_bytes=budget['total_reserved_bytes'],cap_bytes=budget['cap_bytes'],shared_retry_bytes=pool,shared_retry_cap_bytes=128*MIB,combined_metadata_bytes=metadata,details=details,new_GPU_seconds=0)
 save(HERE/'retention_state.json',result);return result
