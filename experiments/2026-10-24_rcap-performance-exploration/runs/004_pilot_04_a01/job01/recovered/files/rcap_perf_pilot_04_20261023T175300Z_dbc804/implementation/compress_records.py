"""新規対戦が終了した後だけgzip9へ無損失変換。既存回収原本は拒否。"""
import gzip
import hashlib
from pathlib import Path
import time
from contract import read,save,sha


def content(path):
    digest=hashlib.sha256();size=lines=0
    with gzip.open(path,'rb') as source:
        for chunk in iter(lambda:source.read(1024**2),b''):
            digest.update(chunk);size+=len(chunk);lines+=chunk.count(b'\n')
    return dict(sha256=digest.hexdigest(),bytes=size,rows=lines)


def finish(root,token):
    root=Path(root).resolve()
    if not (root/'recording_open.json').is_file() or read(root/'recording_open.json')!={'token':token,'new_recording':True}:raise ValueError('new recording generation marker required')
    if any((root/name).exists() for name in ('inventory.json','evidence_inventory.json','compression_receipt.json','native_receipt.json')):raise ValueError('immutable or already archived recording')
    state=read(root/'state.json')
    if state.get('status')!='matches_complete_pending_compression':raise ValueError('all matches must finish before compression')
    ledger=dict(status='compressing',algorithm='gzip9_after_all_matches',rows=[],started_monotonic=time.monotonic(),uncompressed_tolerance=0)
    save(root/'compression_progress.json',ledger)
    try:
        for path in sorted(root.glob('*/**/*.jsonl.gz')):
            if path.is_symlink():raise ValueError('recording symlink forbidden')
            before=content(path);old_bytes=path.stat().st_size;old_hash=sha(path)
            pending=path.with_name(path.name+'.gzip9.pending')
            with gzip.open(path,'rb') as source,pending.open('xb') as raw:
                with gzip.GzipFile(filename='',mode='wb',fileobj=raw,compresslevel=9,mtime=0) as target:
                    for chunk in iter(lambda:source.read(1024**2),b''):target.write(chunk)
            if content(pending)!=before or sha(path)!=old_hash:raise ValueError('lossless recompression verification failed')
            pending.replace(path)
            ledger['rows'].append(dict(file=str(path.relative_to(root)),original_gzip1_sha256=old_hash,original_bytes=old_bytes,
                gzip9_sha256=sha(path),gzip9_bytes=path.stat().st_size,uncompressed=before))
            save(root/'compression_progress.json',ledger)
        if not ledger['rows']:raise ValueError('no evidence streams')
        ledger.update(status='passed',elapsed_seconds=time.monotonic()-ledger.pop('started_monotonic'),
            before_bytes=sum(r['original_bytes'] for r in ledger['rows']),after_bytes=sum(r['gzip9_bytes'] for r in ledger['rows']),episodes_already_finished=True)
        save(root/'compression_receipt.json',ledger)
        save(root/'compression_progress.json',ledger)
        return ledger
    except BaseException as exc:
        ledger.update(status='failed',reason=type(exc).__name__+': '+str(exc));save(root/'compression_progress.json',ledger);raise


def verify(root):
    root=Path(root);receipt=read(root/'compression_receipt.json')
    if receipt['status']!='passed' or receipt['uncompressed_tolerance']!=0 or receipt['algorithm']!='gzip9_after_all_matches' or not receipt['episodes_already_finished']:raise ValueError('compression receipt incomplete')
    if {r['file'] for r in receipt['rows']}!={str(p.relative_to(root)) for p in root.glob('*/**/*.jsonl.gz')}:raise ValueError('compression coverage differs')
    for row in receipt['rows']:
        path=(root/row['file']).resolve()
        if not path.is_relative_to(root.resolve()) or path.is_symlink() or sha(path)!=row['gzip9_sha256'] or path.stat().st_size!=row['gzip9_bytes'] or content(path)!=row['uncompressed']:raise ValueError('compressed raw changed')
    return receipt
