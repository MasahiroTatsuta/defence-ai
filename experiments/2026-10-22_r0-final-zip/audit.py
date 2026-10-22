"""API全原本と実ZIP7戦を標準ライブラリで検算。"""
import json,sys
from pathlib import Path
from common import HERE,read,sha
from recover import codes


def inventory(archive):
    archive=Path(archive);inv=read(archive/'inventory.json')
    assert set(inv)=={str(f.relative_to(archive)) for f in archive.rglob('*') if f.is_file() and f!=archive/'inventory.json'}
    for name,pin in inv.items():
        f=(archive/name).resolve();assert f.is_relative_to(archive.resolve()) and f.stat().st_size==pin['bytes'] and sha(f)==pin['sha256']
    return inv


def verify(attempt):
    import launch
    attempt=Path(attempt);spec=read(attempt/'spec.json');job=read(attempt/'job.json');archive=attempt/'job01/recovered'
    meta=read(archive/'metadata.json');launch.metadata_matches(meta,spec,read(attempt/'release.json'))
    assert read(archive/'status.json')['status']=='complete'
    assert codes(read(archive/'notebook.ipynb'))==codes(read(attempt/'notebook.ipynb'))
    inv=inventory(archive)
    listed=read(archive/'output-list.json');assert {'files/'+(r.get('fileName') or r['fileNameNullable']) for r in listed}=={n for n in inv if n.startswith('files/')}
    root,=(archive/'files').iterdir();assert root.name.startswith(job['run_prefix'])
    sys.path.insert(0,str(HERE/'runtime'));from check_output import verify as native_verify
    report=native_verify(root,spec,job);receipt=read(root/'pool_receipt.json')
    assert receipt['status']=='native_complete_pending_api_recovery' and receipt['verified_matches']==len(job['schedule'])
    assert receipt['inventory_sha256']==sha(root/'evidence_inventory.json')
    report.update(status='api_and_all_files_verified',kernel_ref=meta['ref'],version=1,receipt_sha256=sha(root/'pool_receipt.json'),archive_inventory_sha256=sha(archive/'inventory.json'))
    return report
