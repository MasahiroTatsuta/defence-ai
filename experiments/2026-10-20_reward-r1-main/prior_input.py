"""回収合格済み291のKaggle Inputをstdlibで全SHA確認する。"""
import hashlib
import json
from pathlib import Path


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def verify(root, gate):
    root = Path(root)
    inventory = root / 'evidence_inventory.json'
    if digest(inventory) != gate['native_inventory_sha256'] or digest(root / 'completion.json') != gate['native_completion_sha256']:
        raise ValueError('prior 291 Input inventory/completion differs')
    entries = json.loads(inventory.read_bytes())
    for name, pin in entries.items():
        path = (root / name).resolve()
        if not path.is_relative_to(root.resolve()) or path.stat().st_size != pin['bytes'] or digest(path) != pin['sha256']:
            raise ValueError('prior 291 Input missing/changed: ' + name)
    summary = json.loads((root / 'summary.json').read_bytes())
    result = json.loads((root / 'native_verification.json').read_bytes())
    if summary['status'] != 'passed_pending_api_recovery' or result['status'] != 'passed' or result['main_started'] is not False:
        raise ValueError('prior Input was not successful smoke')
    for arm in ('R0', 'R1'):
        report = result['arms'][arm]
        if report['completed_matches'] != 4 or report['optimizer_updates'] != 32 or report['strict_cpu_load'] is not True:
            raise ValueError('prior native smoke gate changed')
    return dict(status='passed', files_checked=len(entries), prior_kernel=gate['kernel_ref'],
                native_inventory_sha256=digest(inventory), all_input_bytes_verified=True)
