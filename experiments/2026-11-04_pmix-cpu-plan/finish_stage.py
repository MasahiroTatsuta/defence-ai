"""各段階の全旧版回収と固定統計を再照合。未開始/失敗を成功数に含めない。"""
import json,subprocess,sys,time
from pathlib import Path

def finish(root):
    root=Path(root).resolve();sys.path.insert(0,str(root))
    from common import read,save,sha,stamp
    from audit import inventory
    spec=read(root/'campaign.json');state=read(root/'state.json');assert state['status'] in (spec['phase']+'_passed','stopped_at_gate') and not state['active_attempts']
    accepted=[];rows=[];attempts=[];pids=[]
    for job in spec['jobs']:
        item=state['jobs'][job['id']]
        if item.get('accepted_attempt'):
            a=root/item['accepted_attempt'];r=read(a/'job01/recovery_report.json');assert r['status']=='api_and_all_files_verified' and sha(a/'job01/recovery_report.json')==item['accepted_report_sha256']
            assert sha(r['independent_audit_file'])==r['independent_audit_sha256'] and sha(r['verified_rows_file'])==r['verified_rows_sha256']
            checked=read(r['independent_audit_file']);assert checked==read(Path(r['run_root'])/'native_checks.json') and checked['verified_matches']==len(job['cards'])
            rows+=read(r['verified_rows_file']);accepted.append(dict(job_id=job['id'],attempt=item['accepted_attempt'],report_sha256=sha(a/'job01/recovery_report.json'),verified_matches=len(job['cards'])))
        for name in item['attempts']:
            a=root/name;w=read(a/'watch_state.json');assert w['status'] in ('complete','failed')
            inv=inventory(a/'job01/recovered');attempts.append(dict(attempt=name,remote_status=read(a/'job01/recovered/status.json')['status'],raw_bytes=sum(v['bytes'] for v in inv.values()),inventory_sha256=sha(a/'job01/recovered/inventory.json')))
            pids += [w.get(k) for k in ('pid','sse_pid','response_watch_pid')]
    assert len(rows)==len({r['card_id'] for r in rows})==state['verified_matches']
    def alive(pid):
        if not pid:return False
        r=subprocess.run(['ps','-o','stat=,command=','-p',str(pid)],capture_output=True,text=True)
        return r.returncode==0 and str(root) in r.stdout and r.stdout.strip() and not r.stdout.strip().startswith('Z')
    until=time.monotonic()+30
    while any(alive(pid) for pid in pids):
        if time.monotonic()>=until:raise RuntimeError('CPU terminal monitor cleanup did not finish')
        time.sleep(.2)
    reports=[]
    if spec['phase']!='resource':
        sys.path.insert(0,str(root/'implementation'));from evaluate import evaluate
        cards=read(root/'implementation/plan.json')['cards']
        for stage in ('main','guard'):
            ss=[r for r in rows if r['stage']==stage];expected=[c for c in cards if c['stage']==stage]
            if len(ss)==len(expected):
                report=evaluate(ss,cards,'Pmix',spec['phase'],stage);assert report==read(root/(stage+'_gate.json'));reports.append(report)
    if state['status']==spec['phase']+'_passed':assert len(rows)==spec['planned_matches'] and (spec['phase']=='resource' or len(reports)==2 and all(r['status']=='passed' for r in reports))
    save(root/'verified_rows_all.json',rows)
    result=dict(status='all_phase_gates_passed' if state['status']==spec['phase']+'_passed' else 'stopped_at_fixed_gate_no_adoption',phase=spec['phase'],completed_utc=stamp(),verified_matches=len(rows),verified_performance_matches=0 if spec['phase']=='resource' else len(rows),canonical_match_errors=0,reports=reports,canonical=accepted,attempts=attempts,all_monitor_pids_exited=True,all_old_versions_recovered=True,rows_sha256=sha(root/'verified_rows_all.json'),state_sha256=sha(root/'state.json'),stop_reason=state.get('stop_reason'),performance_confirmed_candidate=False,competition_submission=False)
    save(root/'completion.json',result);return result

if __name__=='__main__':print(finish(sys.argv[1]))
