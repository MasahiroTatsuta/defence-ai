"""GPU環境検査の入力を検証済みRUNTIMEへ、出力を別OUTへ束縛する。ML依存なし。"""
import hashlib
import json
from pathlib import Path


def load_checked_inputs(runtime, out, receipt_path):
    runtime, out, receipt_path = map(lambda p:Path(p).resolve(), (runtime,out,receipt_path))
    if runtime == out or runtime in out.parents or out in runtime.parents:
        raise ValueError('RUNTIME and OUT must be disjoint')
    if not runtime.is_dir() or not out.is_dir(): raise ValueError('existing runtime/output directories required')
    if receipt_path.parent != out: raise ValueError('source receipt must belong to OUT')
    receipt = json.loads(receipt_path.read_bytes())
    if (receipt.get('schema') != 'shared-source-input-v1' or receipt.get('status') != 'all_members_verified'
            or receipt.get('source_output_copies') != 0 or Path(receipt['installed_directory']).resolve() != runtime):
        raise ValueError('verified installed source receipt required')
    loaded, pins = {}, {}
    for name in ('binding.json','distribution.json'):
        path = runtime/name
        if path.is_symlink() or not path.is_file(): raise ValueError('missing/unsafe runtime manifest: '+name)
        data = path.read_bytes(); actual = dict(bytes=len(data),sha256=hashlib.sha256(data).hexdigest())
        if actual != receipt['reference']['files'][name]: raise ValueError('runtime manifest SHA differs: '+name)
        value = json.loads(data)
        if not isinstance(value,dict): raise ValueError('manifest object required: '+name)
        loaded[name] = value; pins[name] = actual
    return loaded['binding.json'], loaded['distribution.json'], dict(
        status='runtime_inputs_verified',runtime=str(runtime),output=str(out),
        source_receipt_sha256=hashlib.sha256(receipt_path.read_bytes()).hexdigest(),
        manifests=pins,source_manifest_output_copies=0)
