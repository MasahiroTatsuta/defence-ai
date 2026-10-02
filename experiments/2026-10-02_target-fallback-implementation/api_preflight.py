"""Read-only Kaggle checks. No POST, no credentials in reports."""
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import socket
import sys
import urllib.error
import urllib.parse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT/'kaggle_nb'))
from fetch_kernel import API, get, token


def main():
    socket.setdefaulttimeout(20)
    dest = HERE/'api_launch'
    dest.mkdir(exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    spec = json.loads((HERE/'manifest.json').read_text())
    verification = json.loads((HERE/'verification.json').read_text())
    assert verification['status']=='passed' and verification['plan_id']==spec['plan_id']
    nbpath = ROOT/'kaggle_nb/notebooks/cpu_target_fallback_diagnostic.ipynb'
    notebook = json.loads(nbpath.read_text())
    codes = [''.join(c['source']) for c in notebook['cells'] if c['cell_type']=='code']
    assert len(codes)==4
    values = {n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(codes[0]).body
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
        and n.targets[0].id in ('SPEC','COMP_SPEC','HELPER_FILES','COMP_FILES')}
    assert values['COMP_SPEC']==spec
    helper_files={**values['HELPER_FILES'], **values['COMP_FILES']}
    assert {n:hashlib.sha256(v.encode()).hexdigest() for n,v in helper_files.items()}==spec['helper_sha256']
    assert hashlib.sha256(codes[3].encode()).hexdigest()==spec['runner_sha256']
    report=dict(checked_at=datetime.now(timezone.utc).isoformat(),status='checking',
        kernel='masahirotatsuta/defence-ai14',planned_matches=16,plan_id=spec['plan_id'],
        notebook_sha256=hashlib.sha256(nbpath.read_bytes()).hexdigest(),
        code_cell_sha256=[hashlib.sha256(c.encode()).hexdigest() for c in codes],
        isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,
        sessionTimeoutSeconds=10800,inputs={},post_attempted=False,actual_kaggle_run=False)
    tok=token()
    try:
        for slug,version in (('defence-ai4',2),('defence-ai11',1)):
            report['active_check']=slug+'/metadata'
            result=get(API+'/kernels/pull?'+urllib.parse.urlencode(dict(user_name='masahirotatsuta',kernel_slug=slug)),tok)
            metadata=result['metadata']
            (dest/(stamp+'_'+slug+'_metadata.json')).write_text(json.dumps(metadata,ensure_ascii=False,indent=2)+'\n')
            assert metadata['currentVersionNumber']==version, 'input saved version changed'
            report['inputs'][slug]=dict(version=version,verified=True)
            report['active_check']=slug+'/status'
            status=get(API+'/kernels/status?'+urllib.parse.urlencode(dict(user_name='masahirotatsuta',kernel_slug=slug)),tok)
            (dest/(stamp+'_'+slug+'_status.json')).write_text(json.dumps(status,ensure_ascii=False,indent=2)+'\n')
            assert status['status']=='complete', 'input not completed'
        try:
            report['active_check']='defence-ai14/absence'
            get(API+'/kernels/pull?'+urllib.parse.urlencode(dict(user_name='masahirotatsuta',kernel_slug='defence-ai14')),tok)
        except urllib.error.HTTPError as exc:
            body=exc.read(65536).decode('utf-8',errors='replace').replace(tok,'[REDACTED]')
            error=dict(http_status=exc.code,body=body)
            (dest/(stamp+'_target_error.json')).write_text(json.dumps(error,ensure_ascii=False,indent=2)+'\n')
            report['target_error']=error
            if exc.code==403:
                # Pull returns permission-denied for some absent private slugs.
                # Require a complete authenticated own listing, including known private inputs.
                owned=[]
                for page in range(1,21):
                    query=dict(group='profile',user='masahirotatsuta',page=page,pageSize=100)
                    listing=get(API+'/kernels/list?'+urllib.parse.urlencode(query),tok)
                    assert isinstance(listing,list), 'unexpected own-list response'
                    (dest/(stamp+f'_own_list_{page}.json')).write_text(json.dumps(listing,ensure_ascii=False,indent=2)+'\n')
                    if not listing:
                        break
                    owned.extend(listing)
                else:
                    raise RuntimeError('own listing pagination incomplete')
                refs={k['ref'] for k in owned}
                assert {'masahirotatsuta/defence-ai4','masahirotatsuta/defence-ai11','masahirotatsuta/defence-ai13'} <= refs
                assert all(r.startswith('masahirotatsuta/') for r in refs)
                assert report['kernel'] not in refs, 'target already exists'
                report['target_absence_source']='complete_authenticated_own_listing'
                report['own_kernel_count']=len(refs)
            else:
                assert exc.code==404, 'target existence unresolved; inspect saved target error'
            report['target_absent']=True
        else:
            raise RuntimeError('defence-ai14 already exists; never overwrite')
        report['status']='ready_to_launch'
    except Exception as exc:
        report.update(status='preflight_failed',exception_type=type(exc).__name__,reason=str(exc))
        if isinstance(exc,urllib.error.HTTPError):report['http_status']=exc.code
    (dest/(stamp+'_preflight.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    (dest/'latest_preflight.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps({k:report[k] for k in ('status','kernel','plan_id','post_attempted','actual_kaggle_run')},ensure_ascii=False))
    if report['status']!='ready_to_launch':
        print(report['exception_type']+': '+report['reason'])
        return 1
    return 0


if __name__=='__main__':
    sys.exit(main())
