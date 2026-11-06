"""16GiBの全将来予約を保持。重複/失敗/稼働中上界を共有128MiBへ拘束。"""
from common import HERE,ROOT,read,save,sha,stamp
from build import DESIGN

MIB=1024**2
def bytes_under(path):return sum(p.stat().st_size for p in path.rglob('*') if p.is_file())
def snapshot(extra=None):
 b=read(DESIGN/'full_pipeline_budget.json');assert read(HERE/'budget_activation.json')['design_budget_sha256']==sha(DESIGN/'full_pipeline_budget.json')
 attempts=[p for p in (HERE/'runs').glob('*') if (p/'job01/post_once.lock').exists()]
 selected={};pool=0;details=[]
 for p in sorted(attempts):
  j=read(p/'job.json');key=j['id'];failure=(p/'failure.json').exists();closed=(p/'job01/recovered/inventory.json').exists()
  entitlement=key not in selected and not failure
  if entitlement:selected[key]=p
  # 初回の失敗も成功用の将来枠へ振り替えず、共有失敗枠から保守計上。
  charged=0 if entitlement and closed else 16*MIB if entitlement else bytes_under(p) if closed else j['all_raw_cap_bytes']+16*MIB
  pool+=charged;details.append(dict(attempt=p.name,base_entitlement=entitlement,closed=closed,pool_bytes=charged))
 if extra:
  key=extra['id'];charge=16*MIB if key not in selected else extra['all_raw_cap_bytes']+16*MIB
  pool+=charge;details.append(dict(attempt='proposed',pool_bytes=charge))
 assert pool<=b['new_components']['shared_failure_and_nonresponse_retry'],'retry/failure reserve exhausted'
 metadata=sum(p.stat().st_size for p in HERE.rglob('*') if p.is_file() and 'runs' not in p.relative_to(HERE).parts and p.name!='v120_native_source.zip')
 source_copies=sum(p.stat().st_size for p in HERE.rglob('v120_native_source.zip') if 'runs' not in p.relative_to(HERE).parts)
 source_artifact_cap=read(HERE/'source_artifact_budget.json')['bytes'] if (HERE/'source_artifact_budget.json').exists() else 128*1024
 assert source_copies<=source_artifact_cap,'Source artifact copies exceed their part of16MiB'
 assert metadata<=b['new_components']['new_protocol_metadata'],'metadata reservation exhausted'
 assert b['total_reserved_bytes']<=b['cap_bytes']
 result=dict(status='within_full_future_reservations',at=stamp(),reserved=b['total_reserved_bytes'],cap=b['cap_bytes'],retry_pool_bytes=pool,retry_cap=b['new_components']['shared_failure_and_nonresponse_retry'],metadata_bytes=metadata,source_local_binary_bytes=source_copies,details=details,new_GPU_seconds=0)
 save(HERE/'retention_state.json',result);return result
