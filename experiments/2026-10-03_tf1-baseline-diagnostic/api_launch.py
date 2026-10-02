"""Prepare or send one Kaggle push. Never retry a possibly accepted POST."""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import socket
import sys
import urllib.parse
import urllib.request

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT/'kaggle_nb'))
from fetch_kernel import API, get, token


def write(path, data):
    path.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')


def code_hashes(notebook):
    return [hashlib.sha256((''.join(c['source']) if isinstance(c['source'],list) else c['source']).encode()).hexdigest()
        for c in notebook['cells'] if c['cell_type']=='code']


def main():
    socket.setdefaulttimeout(30)
    dest = HERE/'api_launch'
    spec = json.loads((HERE/'manifest.json').read_text())
    preflight = json.loads((dest/'latest_preflight.json').read_text())
    verification = json.loads((HERE/'verification.json').read_text())
    recovery_check = json.loads((HERE/'recovery_checker_verification.json').read_text())
    assert preflight['status']=='ready_to_launch' and preflight['target_absent']
    assert verification['status']=='passed' and verification['plan_id']==spec['plan_id']==preflight['plan_id']
    assert recovery_check['status']=='passed' and recovery_check['plan_id']==spec['plan_id'] and recovery_check['fixture_only']
    notebook_path=ROOT/'kaggle_nb/notebooks/cpu_tf1_baseline_diagnostic.ipynb'
    assert hashlib.sha256(notebook_path.read_bytes()).hexdigest()==preflight['notebook_sha256']
    notebook=json.loads(notebook_path.read_text())
    assert code_hashes(notebook)==preflight['code_cell_sha256']
    for c in notebook['cells']:
        if isinstance(c['source'],list):c['source']=''.join(c['source'])
    request=dict(id=0,slug=preflight['kernel'],newTitle='defence-ai17',text=json.dumps(notebook,ensure_ascii=False),
        language='python',kernelType='notebook',isPrivate=True,enableGpu=False,enableTpu=False,
        enableInternet=False,datasetDataSources=[],competitionDataSources=[],modelDataSources=[],
        kernelDataSources=['masahirotatsuta/defence-ai4','masahirotatsuta/defence-ai11'],sessionTimeoutSeconds=10800)
    write(dest/'request.json',request)
    data=json.dumps(request,ensure_ascii=False).encode()
    print('準備済み:',request['slug'],'1試合、CPU/Private/Internet Off、request SHA',hashlib.sha256(data).hexdigest())
    if sys.argv[1:]!=['--launch']:
        assert not sys.argv[1:]
        print('POST未送信。--launchで1回だけ開始。')
        return
    assert (datetime.now(timezone.utc)-datetime.fromisoformat(preflight['checked_at'])).total_seconds()<900, 'preflight stale; repeat read-only checks'
    report=dict(started_at=datetime.now(timezone.utc).isoformat(),kernel=request['slug'],plan_id=spec['plan_id'],
        request_sha256=hashlib.sha256(data).hexdigest(),post_attempted=False,status='prepared',
        planned_matches=1,completed_matches_verified=0,performance_samples_added=0)
    tok=token()
    # Guard against repeating a request after network interruption or a future continuation.
    with (dest/'post_once.lock').open('x') as lock:lock.write(report['started_at']+'\n')
    report.update(post_attempted=True,status='acceptance_unknown')
    write(dest/'launch_report.json',report)
    try:
        req=urllib.request.Request(API+'/kernels/push',data=data,method='POST',
            headers={'Authorization':'Bearer '+tok,'Content-Type':'application/json'})
        with urllib.request.urlopen(req) as response:result=json.loads(response.read())
        write(dest/'response.json',result)
        assert not result.get('error')
        assert all(not result.get(k) for k in ('invalidDatasetSources','invalidKernelSources','invalidCompetitionSources','invalidModelSources'))
        assert result['versionNumber']==1
        report.update(status='accepted_pending_saved_verification',version=1,kernel_id=result['kernelId'],url=result['url'])
        write(dest/'launch_report.json',report)
        query=urllib.parse.urlencode(dict(user_name='masahirotatsuta',kernel_slug='defence-ai17'))
        saved=get(API+'/kernels/pull?'+query,tok)
        write(dest/'saved-metadata.json',saved['metadata'])
        source=saved['blob']['source']
        (dest/'saved-notebook.ipynb').write_text(source)
        metadata=saved['metadata']
        assert metadata['id']==result['kernelId'] and metadata['currentVersionNumber']==1
        for k in ('isPrivate','enableGpu','enableTpu','enableInternet','kernelType','language'):
            assert metadata[k]==request[k],k
        assert metadata['kernelDataSources']==request['kernelDataSources']
        assert not metadata['datasetDataSources'] and not metadata['competitionDataSources'] and not metadata['modelDataSources']
        assert code_hashes(json.loads(source))==preflight['code_cell_sha256']
        status=get(API+'/kernels/status?'+query,tok)
        write(dest/'session-status.json',status)
        report.update(status='saved_version_verified',saved_code_cells_verified=True,
            saved_settings_verified=True,session_status=status['status'],observed_at=datetime.now(timezone.utc).isoformat())
    except Exception as exc:
        report.update(exception_type=type(exc).__name__,reason=str(exc).replace(tok,'[REDACTED]'))
        raise
    finally:
        write(dest/'launch_report.json',report)
        print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':
    main()
