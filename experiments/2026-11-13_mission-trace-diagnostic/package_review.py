#!/usr/bin/env python3
"""全派生データと同一R0をレビューZIPへ。完了済み出力を上書きしない。"""
from datetime import datetime,timezone
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile
import zlib

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NAME='mission_trace_20261113_final_review.zip'
R0=ROOT/'submissions/learnerr0_v120_20261112_ready.zip'
R0_SHA='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
EXTERNAL=['docs/HANDOFF.md','docs/AGENT_TRANSFER.md','docs/STRATEGY_BACKLOG.md','tools/handoff_status.py']
EXCLUDE={'artifact_manifest.json','completion.json','packaging_check.json','handoff_status_check.json','git_receipt.json','archive_immutability_check.json'}


def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(n,o):(HERE/n).write_text(json.dumps(o,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def check_closeout_clock(budget):
    now=datetime.now(timezone.utc)
    assert now<datetime.fromisoformat(budget['original_deadline_utc'])
    if now<datetime.fromisoformat(budget['phase_deadline_utc']):return False
    close=read(HERE/'closeout.json')
    assert close['status']=='bounded_closeout_of_predeadline_verified_outputs_only'
    assert close['original_budget_sha256']==sha(HERE/'budget.json') and close['new_analysis_allowed'] is False
    assert close['original_clock_reset'] is False and close['new_GPU_seconds']==close['new_matches']==close['new_POST']==0
    assert now<datetime.fromisoformat(close['deadline_utc'])<=datetime.fromisoformat(budget['original_deadline_utc'])
    for name,pin in close['predeadline_outputs'].items():
        assert sha(HERE/name)==pin['sha256']
        assert datetime.fromisoformat(pin['filesystem_mtime_utc'])<datetime.fromisoformat(budget['phase_deadline_utc'])
    return True


def main():
    archive=HERE/'artifacts'/NAME
    if archive.exists() or (HERE/'completion.json').exists():raise SystemExit('completed archive exists; no files changed')
    budget=read(HERE/'budget.json');allocation=read(HERE/'retention_supplement.json')
    after_deadline=check_closeout_clock(budget)
    for n in ['independent_check.json','supplemental_independent_check.json','viewer_browser_check.json','documentation_check.json']:
        assert read(HERE/n)['status']=='passed'
    for name,expected in read(HERE/'scan_receipt.json')['files'].items():assert sha(HERE/name)==expected['sha256']
    assert sha(R0)==R0_SHA and R0.stat().st_size==4538975
    with zipfile.ZipFile(R0) as z:
        assert z.testzip() is None and len(z.namelist())==13 and all('/' not in n for n in z.namelist())
    payloads={}
    for p in sorted(HERE.rglob('*')):
        if p.is_file() and p.name not in EXCLUDE and 'artifacts' not in p.relative_to(HERE).parts and '__pycache__' not in p.parts:
            payloads['diagnostic/'+str(p.relative_to(HERE))]=p
    for name in EXTERNAL:payloads['handoff/'+name]=ROOT/name
    payloads['selected_R0/'+R0.name]=R0
    receipts={n:sha(HERE/n) for n in ['independent_check.json','supplemental_independent_check.json','viewer_browser_check.json',
                                   'scan_receipt.json','budget.json','retention_supplement.json','documentation_check.json']}
    if after_deadline:receipts['closeout.json']=sha(HERE/'closeout.json')
    manifest={name:dict(bytes=p.stat().st_size,sha256=sha(p)) for name,p in payloads.items()}
    manifest_bytes=(json.dumps(dict(scope='full derived timeline and review; original large raw files referenced, not duplicated',
        selected='unchanged_R0',new_matches=0,new_GPU_seconds=0,members=manifest),ensure_ascii=False,indent=2)+'\n').encode()
    # Precompute a conservative archive bound before materializing a second large copy.
    bound=len(manifest_bytes)+20000
    secret=re.compile(rb'(?:sk-[A-Za-z0-9_-]{24,}|AKIA[A-Z0-9]{16}|-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----)')
    for name,p in payloads.items():
        b=p.read_bytes()
        if p.suffix in ('.py','.mjs','.json','.md','.html','.cpp','.dox'):assert not secret.search(b),name
        bound+=len(b) if p.suffix in ('.xz','.zip') else len(zlib.compress(b,6))+100
    current=sum(p.stat().st_size for p in HERE.rglob('*') if p.is_file())
    external_bytes=sum((ROOT/n).stat().st_size for n in EXTERNAL)
    metadata_headroom=262144
    assert current+external_bytes+bound+metadata_headroom<=allocation['phase_allocation_bytes'], (current,bound,external_bytes)
    archive.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=6) as z:
        for name,p in payloads.items():z.write(p,name,compress_type=zipfile.ZIP_STORED if p.suffix in ('.xz','.zip') else zipfile.ZIP_DEFLATED)
        z.writestr('review_manifest.json',manifest_bytes)
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None and set(z.namelist())==set(manifest)|{'review_manifest.json'}
        for name,expected in manifest.items():
            b=z.read(name);assert len(b)==expected['bytes'] and hashlib.sha256(b).hexdigest()==expected['sha256']
        nested=z.read('selected_R0/'+R0.name);assert hashlib.sha256(nested).hexdigest()==R0_SHA
        with zipfile.ZipFile(io.BytesIO(nested)) as inner:assert inner.testzip() is None and len(inner.namelist())==13
    delivery=dict(path=str(archive.relative_to(ROOT)),bytes=archive.stat().st_size,sha256=sha(archive),members=len(manifest)+1,
                  selected_R0_sha256=R0_SHA,selected_R0_changed=False,large_original_raw_included=False,
                  raw_recovery_index='diagnostic/case_sources.json',all_derived_calls_included=274202,all_team_frames_included=83332)
    save('artifact_manifest.json',delivery)
    save('packaging_check.json',dict(status='passed',archive_CRC=True,all_member_SHA=True,nested_R0_CRC_and_SHA=True,
        source_secret_scan=True,archive_bound_bytes=bound,actual_archive_bytes=archive.stat().st_size,
        current_phase_before_archive_bytes=current,external_docs_bytes=external_bytes,remaining_metadata_reserved_bytes=metadata_headroom))
    actual=sum(p.stat().st_size for p in HERE.rglob('*') if p.is_file())+external_bytes
    assert actual+metadata_headroom<=allocation['phase_allocation_bytes']
    derived=['all_agent_calls.csv.xz','all_team_frames.jsonl.xz','mission_viewer.html','case_team_summary.json','mechanisms.json']
    now=datetime.now(timezone.utc);assert check_closeout_clock(budget)==after_deadline
    save('completion.json',dict(status='saved_trace_diagnostic_completed_and_exported',completed_utc=now.isoformat(),
        elapsed_seconds=(now-datetime.fromisoformat(budget['activation_utc'])).total_seconds(),
        phase_deadline_utc=budget['phase_deadline_utc'],original_deadline_utc=budget['original_deadline_utc'],
        analysis_verified_before_phase_deadline=True,export_after_original_phase_deadline=after_deadline,
        original_phase_clock_reset=False,closeout_deadline_utc=read(HERE/'closeout.json')['deadline_utc'] if after_deadline else None,
        cases=160,calls=274202,agent_chains=1280,team_views=320,team_frames=83332,source_files_reaudited=1503,
        new_matches=0,new_GPU_seconds=0,new_Source_POST=0,competition_submissions=0,selected='unchanged_R0',
        artifact_manifest_sha256=sha(HERE/'artifact_manifest.json'),verification_receipt_pins=receipts,
        derived_file_pins={name:sha(HERE/name) for name in derived},
        retention=dict(actual_phase_bytes=actual,remaining_metadata_reserved_bytes=metadata_headroom,
            phase_cap_bytes=allocation['phase_allocation_bytes'],global_reserved_bytes=allocation['global_reserved_bytes'],global_cap_bytes=allocation['cap_bytes']),
        native_shared_sensor_probe_executed=False,next_phase='D1 Source/seed/full-budget preparation; not launched',
        N1_released=False,legacy_494_495_terminal_status='unknown; detached watch only'))
    print(json.dumps(delivery,ensure_ascii=False))


if __name__=='__main__':main()
