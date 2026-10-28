"""再試行原票に、検査Datasetのlocal/remote転送原本を重複参照せず加算。"""
import hashlib,json
from pathlib import Path
from kaggle_nb.o1_retry_storage import retry_reservation

def reservation(attempt_paths,ledger,next_kind,roots):
    result=retry_reservation(attempt_paths,ledger,next_kind)
    remotes={};locals_={}
    for root in roots:
        p=Path(root)/'transfer_reference.json'
        if not p.exists():continue
        v=json.loads(p.read_bytes());ref=v['dataset_ref'];pin=(v['bytes'],v['sha256'])
        if ref in remotes and remotes[ref]!=pin:raise ValueError('conflicting retained Dataset version')
        remotes[ref]=pin
        local=Path(root)/'transfer'/v['file_name']
        if local.exists():
            if local.stat().st_size!=v['bytes'] or hashlib.sha256(local.read_bytes()).hexdigest()!=v['sha256']:
                raise ValueError('retained transfer original SHA changed')
            locals_[str(local.resolve())]=v['bytes']
    extra=sum(pin[0] for pin in remotes.values())+sum(locals_.values())
    result.update(transfer_local_files=locals_,transfer_remote_datasets={k:v[0] for k,v in remotes.items()},transfer_retained_bytes=extra)
    result['total_reserved_bytes']+=extra;result['fits']=result['total_reserved_bytes']<=result['cap_bytes']
    return result
