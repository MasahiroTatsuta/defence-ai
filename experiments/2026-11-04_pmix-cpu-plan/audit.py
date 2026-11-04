"""全API原本・保存4セル・実ZIP・gzip解凍後SHA・独立CPU検査。"""
from pathlib import Path
import subprocess
import sys
import time
from common import HERE,ROOT,read,save,sha
from recover import codes


def inventory(archive):
    archive=Path(archive);inv=read(archive/'inventory.json')
    assert set(inv)=={str(p.relative_to(archive)) for p in archive.rglob('*') if p.is_file() and p!=archive/'inventory.json'}
    for name,pin in inv.items():
        p=(archive/name).resolve();assert p.is_relative_to(archive.resolve()) and not p.is_symlink() and p.stat().st_size==pin['bytes'] and sha(p)==pin['sha256'],name
    return inv


def verify(attempt):
    import launch
    attempt=Path(attempt);arc=attempt/'job01/recovered';spec=read(attempt/'spec.json');job=read(attempt/'job.json');release=read(attempt/'release.json')
    meta=read(arc/'metadata.json');launch.metadata_matches(meta,spec,release)
    assert read(arc/'status.json')['status']=='complete' and codes(read(arc/'notebook.ipynb'))==codes(read(attempt/'notebook.ipynb'))
    inv=inventory(arc)
    assert {'files/'+(r.get('fileName') or r['fileNameNullable']) for r in read(arc/'output-list.json')}=={n for n in inv if n.startswith('files/')}
    root,=(arc/'files').iterdir();assert root.name.startswith(job['run_prefix'])
    assert read(root/'campaign.json')==spec and read(root/'job.json')==job and read(root/'allocation.json')==release['allocation']
    assert read(root/'environment.json')==spec['bundle_environment']
    for name,pin in spec['implementation_files'].items():assert sha(root/'implementation'/name)==pin,name
    for name,pin in spec['helpers_sha256'].items():assert sha(root/'helpers'/name)==pin,name
    receipt=read(root/'native_receipt.json');assert receipt['job_id']==job['id'] and receipt['verified_matches']==len(job['cards']) and receipt['verified_pairs']==len(job['cards'])//3 and receipt['performance_samples_added']==0
    assert receipt['candidate_zip_sha256']==spec['candidate']['zip_sha256'] and receipt['inventory_sha256']==sha(root/'evidence_inventory.json')
    for name,pin in read(root/'evidence_inventory.json').items():
        path=(root/name).resolve();assert path.is_relative_to(root.resolve()) and path.stat().st_size==pin['bytes'] and sha(path)==pin['sha256']
    raw=root/'run';state=read(raw/'state.json');assert state['status']=='native_complete_pending_api_recovery' and state['native_completed_matches']==len(job['cards']) and state['failure'] is None
    assert {p.name for p in raw.iterdir() if p.is_dir()}=={c['card_id'] for c in job['cards']}
    # pinned archived sourceから独立に再計算。初回票を上書きせず再検査も保存する。
    canonical=attempt/'independent_checks.json';report=canonical if not canonical.exists() else attempt/('independent_recheck_'+str(time.time_ns())+'.json')
    command=[sys.executable,'-B',str(root/'implementation/checks.py'),'--run-root',str(raw),'--job',str(root/'job.json'),'--out',str(report)]
    done=subprocess.run(command,cwd=ROOT,capture_output=True,text=True);save(report.with_suffix('.process.json'),dict(returncode=done.returncode,stdout=done.stdout,stderr=done.stderr))
    if done.returncode:raise ValueError('independent native evidence audit failed: '+done.stderr[-4000:])
    checked=read(report);assert checked==read(raw/'native_checks.json')==read(raw/'native_checks_before_compression.json') and checked['status']=='passed'
    if report!=canonical:assert checked==read(canonical)
    # 圧縮証明はhostの標準ライブラリで全file SHA/全解凍byteを別途検査。
    program="""import sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from compress_records import verify
r=verify(Path(sys.argv[2]));assert r['status']=='passed'
assert not any(m.split('.')[0] in ('torch','numpy','ray','ASRCAISim1') for m in sys.modules)
"""
    done=subprocess.run([sys.executable,'-B','-c',program,str(root/'implementation'),str(raw)],cwd=ROOT,capture_output=True,text=True)
    assert done.returncode==0,done.stderr
    assert read(root/'inherited_api_gates.json')==release['gates']
    rows=[]
    for card in job['cards']:
        result=read(raw/card['card_id']/'0/validation_results.json');detail,=result['details'].values()
        rows.append(dict(card,score=detail['scores'][card['color']],verified=True,error=None,score_contract='official-raw-terminal-score-v1',raw_result_sha256=sha(raw/card['card_id']/'0/validation_results.json')))
    row_file=attempt/'verified_rows.json';save(row_file,rows)
    return dict(status='api_and_all_files_verified',role='pmix_fixed_three_arm_recovery',job_id=job['id'],kernel_ref=meta['ref'],version=1,
        verified_matches=len(job['cards']),verified_pairs=len(job['cards'])//3,performance_samples_added=0 if spec['phase']=='resource' else len(job['cards']),candidate_zip_sha256=spec['candidate']['zip_sha256'],
        receipt_sha256=sha(root/'native_receipt.json'),archive_inventory_sha256=sha(arc/'inventory.json'),run_root=str(raw.resolve()),
        independent_audit_file=str(canonical.resolve()),independent_audit_sha256=sha(canonical),raw_files=len(inv),raw_bytes=sum(v['bytes'] for v in inv.values()),
        verified_rows_file=str(row_file.resolve()),verified_rows_sha256=sha(row_file),compression_sha256=sha(raw/'compression_receipt.json'),all_uncompressed_streams_exact=True,
        same_cpu_comparison_verified=True,observer_neutral=False,nn_behavior_tolerance=None)
