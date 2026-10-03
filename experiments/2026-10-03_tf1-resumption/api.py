"""Read-only preflight; --launch sends exactly one POST per verified batch."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import socket
import sys
import urllib.error
import urllib.parse
import urllib.request

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
sys.path.append(str(ROOT/'kaggle_nb'))
from fetch_kernel import API, get, token

OWNER='masahirotatsuta'
SLUG='defence-ai18'
INPUTS=[OWNER+'/defence-ai4',OWNER+'/defence-ai11']


def read(p):return json.loads(p.read_text())
def save(p,v):p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def stamp():return datetime.now(timezone.utc).isoformat()
def code_hashes(nb):
    return [hashlib.sha256((''.join(c['source']) if isinstance(c['source'],list) else c['source']).encode()).hexdigest()
        for c in nb['cells'] if c['cell_type']=='code']
def notebook(part):return ROOT/f'kaggle_nb/notebooks/cpu_tf1_resume_batch{part:02d}.ipynb'
def query(slug):return urllib.parse.urlencode(dict(user_name=OWNER,kernel_slug=slug))


def settings(meta):
    assert meta['isPrivate'] and not any(meta[k] for k in ('enableGpu','enableTpu','enableInternet'))
    assert meta['language']=='python' and meta['kernelType']=='notebook'
    assert meta['kernelDataSources']==INPUTS
    assert all(not meta[k] for k in ('datasetDataSources','competitionDataSources','modelDataSources'))


def preflight(part,dest,tok):
    import ast
    spec=read(HERE/'manifest.json')
    checked=read(HERE/'verification.json')
    assert checked['status']=='passed' and checked['plan_id']==spec['plan_id']
    from common import validate_execution,check_notebook
    from verify_results import aggregate_recovered
    validate_execution(spec)
    for name,h in checked['implementation_sha256'].items():assert sha(HERE/name)==h,name
    aggregate=aggregate_recovered(part-1,spec)
    assert aggregate['verified_batches']==list(range(1,part))
    assert aggregate['completed_matches']==12+sum(b['planned_matches'] for b in spec['batches'][:part-1])
    nb=check_notebook(part,spec)
    codes=[''.join(c['source']) for c in nb['cells'] if c['cell_type']=='code']
    values={n.targets[0].id:ast.literal_eval(n.value) for n in ast.parse(codes[0]).body
        if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Name)
        and n.targets[0].id in ('BATCH','COMP_SPEC','HELPER_FILES','COMP_FILES')}
    assert values['BATCH']==part and values['COMP_SPEC']==spec and len(codes)==4
    assert hashlib.sha256(codes[3].encode()).hexdigest()==spec['runner_sha256']
    helpers={**values['HELPER_FILES'],**values['COMP_FILES']}
    assert {n:hashlib.sha256(s.encode()).hexdigest() for n,s in helpers.items()}==spec['helper_sha256']
    assert checked['notebook_sha256'][str(part)]==sha(notebook(part))
    report=dict(checked_at=stamp(),kernel=OWNER+'/'+SLUG,part=part,expected_version=part,
        plan_id=spec['plan_id'],planned_matches=spec['batches'][part-1]['planned_matches'],notebook_sha256=sha(notebook(part)),
        code_cell_sha256=code_hashes(nb),inputs={},post_attempted=False)
    for slug,version in (('defence-ai4',2),('defence-ai11',1)):
        meta=get(API+'/kernels/pull?'+query(slug),tok)['metadata']
        status=get(API+'/kernels/status?'+query(slug),tok)
        save(dest/(slug+'-metadata.json'),meta);save(dest/(slug+'-status.json'),status)
        assert meta['currentVersionNumber']==version and status['status']=='complete'
        report['inputs'][slug]=version
    if part==1:
        try:get(API+'/kernels/pull?'+query(SLUG),tok)
        except urllib.error.HTTPError as exc:
            assert exc.code in (403,404)
            save(dest/'target-error.json',dict(http_status=exc.code))
            if exc.code in (403,404):
                owned=[]
                for page in range(1,21):
                    listing=get(API+'/kernels/list?'+urllib.parse.urlencode(dict(group='profile',user=OWNER,page=page,pageSize=100)),tok)
                    assert isinstance(listing,list)
                    save(dest/f'own-list-{page}.json',listing)
                    if not listing:break
                    owned.extend(listing)
                else:raise RuntimeError('own listing incomplete')
                refs={r['ref'] for r in owned}
                assert set(INPUTS+[OWNER+'/defence-ai17'])<=refs
                assert all(r.startswith(OWNER+'/') for r in refs) and report['kernel'] not in refs
                report['absence_source']='complete_authenticated_own_listing'
            report['kernel_id']=0
        else:raise RuntimeError('defence-ai18 already exists; never create/overwrite blindly')
    else:
        saved=get(API+'/kernels/pull?'+query(SLUG),tok)
        meta=saved['metadata'];settings(meta)
        assert meta['currentVersionNumber']==part-1
        prior_launch=read(HERE/f'batch{part-1:02d}_launch/launch_report.json')
        assert meta['id']==prior_launch['kernel_id']
        assert code_hashes(json.loads(saved['blob']['source']))==code_hashes(read(notebook(part-1)))
        status=get(API+'/kernels/status?'+query(SLUG),tok)
        assert status['status']=='complete'
        save(dest/'before-metadata.json',meta);save(dest/'before-status.json',status)
        (dest/'before-notebook.ipynb').write_text(saved['blob']['source'])
        report['kernel_id']=meta['id']
    report['status']='ready_to_launch'
    save(dest/'preflight.json',report)
    return report,nb


def launch(part,dest,tok,pref,nb):
    assert not (dest/'post_once.lock').exists(),'POST already attempted; never retry'
    assert (datetime.now(timezone.utc)-datetime.fromisoformat(pref['checked_at'])).total_seconds()<900
    assert pref['notebook_sha256']==sha(notebook(part))
    assert code_hashes(nb)==pref['code_cell_sha256']
    for c in nb['cells']:
        if isinstance(c['source'],list):c['source']=''.join(c['source'])
    spec=read(HERE/'manifest.json')
    from common import check_notebook
    assert code_hashes(check_notebook(part,spec))==pref['code_cell_sha256']
    assert pref['plan_id']==spec['plan_id']
    request=dict(id=pref['kernel_id'],slug=OWNER+'/'+SLUG,newTitle=SLUG,text=json.dumps(nb,ensure_ascii=False),
        language='python',kernelType='notebook',isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,
        datasetDataSources=[],competitionDataSources=[],modelDataSources=[],kernelDataSources=INPUTS,
        sessionTimeoutSeconds=21600)
    save(dest/'request.json',request)
    data=json.dumps(request,ensure_ascii=False).encode()
    report=dict(started_at=stamp(),part=part,kernel=request['slug'],plan_id=pref['plan_id'],
        planned_matches=spec['batches'][part-1]['planned_matches'],completed_matches_verified=0,performance_samples_added=0,
        request_sha256=hashlib.sha256(data).hexdigest(),post_attempted=True,status='acceptance_unknown')
    with (dest/'post_once.lock').open('x') as f:f.write(report['started_at']+'\n')
    save(dest/'launch_report.json',report)
    try:
        req=urllib.request.Request(API+'/kernels/push',data=data,method='POST',
            headers={'Authorization':'Bearer '+tok,'Content-Type':'application/json'})
        with urllib.request.urlopen(req) as response:result=json.loads(response.read())
        save(dest/'response.json',result)
        assert not result.get('error')
        assert not any(result.get(k) for k in ('invalidDatasetSources','invalidKernelSources','invalidCompetitionSources','invalidModelSources'))
        assert result['versionNumber']==part
        if part>1:assert result['kernelId']==pref['kernel_id']
        report.update(status='accepted_pending_saved_verification',version=part,kernel_id=result['kernelId'],url=result['url'])
        save(dest/'launch_report.json',report)
        saved=get(API+'/kernels/pull?'+query(SLUG),tok)
        save(dest/'saved-metadata.json',saved['metadata'])
        (dest/'saved-notebook.ipynb').write_text(saved['blob']['source'])
        meta=saved['metadata'];settings(meta)
        assert meta['id']==result['kernelId'] and meta['currentVersionNumber']==part
        assert code_hashes(json.loads(saved['blob']['source']))==pref['code_cell_sha256']
        status=get(API+'/kernels/status?'+query(SLUG),tok)
        save(dest/'session-status.json',status)
        report.update(status='saved_version_verified',saved_code_cells_verified=True,saved_settings_verified=True,
            session_status=status['status'],observed_at=stamp())
    except Exception as exc:
        report.update(exception_type=type(exc).__name__,reason=str(exc).replace(tok,'[REDACTED]'))
        raise
    finally:
        save(dest/'launch_report.json',report)
        print(json.dumps(report,ensure_ascii=False))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--part',type=int,choices=range(1,20),default=1)
    parser.add_argument('--launch',action='store_true')
    args=parser.parse_args()
    socket.setdefaulttimeout(30)
    dest=HERE/f'batch{args.part:02d}_launch';dest.mkdir(exist_ok=True)
    if args.launch:assert not (dest/'post_once.lock').exists(),'POST already attempted; GET status/output, never retry'
    # The source being submitted must already be saved in Git.
    import subprocess
    for path in [*HERE.glob('*.py'),HERE/'manifest.json',HERE/'verification.json',HERE/'legacy_import.json',notebook(args.part)]:
        rel=str(path.relative_to(ROOT))
        subprocess.run(['git','ls-files','--error-unmatch',rel],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
        subprocess.run(['git','diff','--exit-code','HEAD','--',rel],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    tok=token()
    pref,nb=preflight(args.part,dest,tok)
    print('事前照会:',pref['status'],pref['kernel'],'part',args.part)
    if args.launch:launch(args.part,dest,tok,pref,nb)
    else:print('GETのみ。POST未送信。')


if __name__=='__main__':main()
