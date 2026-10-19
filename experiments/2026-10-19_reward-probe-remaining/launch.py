"""固定adapter診断だけの起動/状態/回収。preflightの後にexecutionをコミットしPOSTは1回。"""
import argparse
import ast
from datetime import datetime,timezone
import json
from pathlib import Path
import re
import socket
import subprocess
import sys
import urllib.parse
import urllib.request
sys.path.insert(0,str(Path(__file__).resolve().parent/'probe/runtime'))
from pool_data import read,save,sha
from recover import codes,verify_api,fetch
from build import FIRST

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
OWNER='masahirotatsuta'
sys.path.insert(0,str(ROOT/'kaggle_nb'))
from fetch_kernel import API,get,token


def stamp(): return datetime.now(timezone.utc).isoformat()
def query(slug): return urllib.parse.urlencode(dict(user_name=OWNER,kernel_slug=slug))


def pins(number):
    spec=read(HERE/'campaign.json');job=spec['jobs'][number-1];build=read(HERE/'build_manifest.json')
    verification=read(HERE/'verification.json')
    if sha(HERE/'campaign.json')!=build['campaign_sha256'] or verification['status']!='passed' or verification['build_manifest_sha256']!=sha(HERE/'build_manifest.json'):
        raise ValueError('runtime not verified/frozen')
    if sha(FIRST/'job01/saved_version_audit.json')!=spec['first_saved_audit_sha256'] or sha(FIRST/'job01/recovered/metadata.json')!=spec['first_api_metadata_sha256'] or sha(ROOT/'kaggle_nb/notebooks/reward_d0_retry2.ipynb')!=spec['first_saved_notebook_sha256']:
        raise ValueError('first pair saved proof changed')
    for name,pin in build['sources_sha256'].items():
        if sha(HERE/name)!=pin: raise ValueError('runtime source changed')
    nb=ROOT/job['notebook']
    expected=build['notebooks_sha256'][job['notebook']] if number==1 else read(HERE/f'job{number:02d}_release.json')['notebook_sha256']
    if sha(nb)!=expected or len(codes(read(nb)))!=4: raise ValueError('Notebook changed/unreleased')
    first=read(nb)['cells'][0]['source'];gates=ast.literal_eval(ast.parse(first).body[0].value)
    if set(gates)!={str(n) for n in job['requires']}: raise ValueError('first pair not recovered')
    for n in job['requires']:
        saved=read(HERE/f'job{n:02d}/recovery_report.json')
        if verify_api(HERE/f'job{n:02d}/recovered',spec['jobs'][n-1],spec,ROOT/spec['jobs'][n-1]['notebook'])!=saved:
            raise ValueError('predecessor recovery changed')
    for p in [HERE/'campaign.json',HERE/'build_manifest.json',HERE/'verification.json',nb,*HERE.glob('*.py')]:
        subprocess.run(['git','ls-files','--error-unmatch',str(p.relative_to(ROOT))],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
        subprocess.run(['git','diff','--exit-code','HEAD','--',str(p.relative_to(ROOT))],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    return spec,job,spec['kernel_inputs']+[gates[str(n)]['kernel_ref'] for n in job['requires']]


def listing(kind,credential,dest):
    result=[]
    for page in range(1,21):
        opts=dict(group='profile',user=OWNER,page=page,pageSize=100) if kind=='kernels' else dict(group='my',page=page)
        chunk=get(API+'/'+kind+'/list?'+urllib.parse.urlencode(opts),credential)
        if not isinstance(chunk,list): raise ValueError('invalid owner listing')
        save(dest/f'{kind}-page{page}.json',chunk)
        if not chunk:return result
        result.extend(chunk)
    raise RuntimeError('owner pagination incomplete')


def preflight(number):
    spec,job,inputs=pins(number);dest=HERE/f'job{number:02d}';dest.mkdir(exist_ok=True)
    if (dest/'execution.json').exists(): raise RuntimeError('execution already fixed; do not reallocate slug')
    snapshots=dest/'preflight';snapshots.mkdir(exist_ok=True);credential=token()
    owned=listing('kernels',credential,snapshots)
    numbers=[int(m.group(1)) for r in owned if (m:=re.fullmatch(OWNER+r'/defence-ai(\d+)',r['ref']))]
    if not numbers: raise ValueError('owner kernels unavailable')
    slug='defence-ai'+str(max(numbers)+1)
    base=get(API+'/kernels/pull?'+query(spec['kernel_input'].split('/')[1]),credential)
    save(snapshots/'base-metadata.json',base['metadata'])
    if base['metadata']['currentVersionNumber']!=1 or base['metadata']['dockerImage']!=spec['docker_image']:
        raise ValueError('base runtime version/image changed')
    for ref in spec['kernel_inputs']:
        pulled=get(API+'/kernels/pull?'+query(ref.split('/')[1]),credential);meta=pulled['metadata']
        remote=get(API+'/kernels/status?'+query(ref.split('/')[1]),credential)
        save(snapshots/(ref.split('/')[1]+'.json'),meta)
        if meta['currentVersionNumber']!=1 or remote['status']!='complete': raise ValueError('Input not fixed complete v1')
        if ref==spec['first_pair_receipt']['kernel_ref'] and codes(json.loads(pulled['blob']['source']))!=codes(read(ROOT/'kaggle_nb/notebooks/reward_d0_retry2.ipynb')):
            raise ValueError('actual first pair saved code changed')
    import shutil
    if shutil.disk_usage(ROOT).free<12*1024**3: raise ValueError('10GiB reserve plus 2GiB recovery required')
    datasets=listing('datasets',credential,snapshots)
    target,=[r for r in datasets if r['ref']==spec['dataset_input']]
    if target['currentVersionNumber']!=1 or not target['isPrivate']: raise ValueError('distribution Input changed')
    ready=get(API+'/datasets/status/'+spec['dataset_input'],credential)
    if (ready if isinstance(ready,str) else ready.get('status'))!='ready': raise ValueError('distribution Input not ready')
    save(snapshots/'dataset-status.json',ready)
    execution=dict(status='preflight_passed',job=number,slug=slug,version=1,checked_at=stamp(),
        campaign_sha256=sha(HERE/'campaign.json'),notebook_sha256=sha(ROOT/job['notebook']),
        source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        kernel_inputs=inputs,dataset=spec['dataset_input'],scope=spec['scope'])
    save(dest/'execution.json',execution)
    print('preflight合格:',slug,'v1。execution.jsonをコミット後にpushしてください。')


def current(number):
    spec,job,inputs=pins(number);dest=HERE/f'job{number:02d}';execution=read(dest/'execution.json');credential=token()
    pulled=get(API+'/kernels/pull?'+query(execution['slug']),credential);meta=pulled['metadata']
    if meta['currentVersionNumber']!=1 or not meta['isPrivate'] or meta['dockerImage']!=spec['docker_image']:
        raise ValueError('accepted version/image mismatch')
    if any(meta[k] is not False for k in ('enableGpu','enableTpu','enableInternet')) or set(meta['kernelDataSources'])!=set(inputs) or meta['datasetDataSources']!=[spec['dataset_input']]:
        raise ValueError('accepted CPU/offline/Input mismatch')
    if codes(json.loads(pulled['blob']['source']))!=codes(read(ROOT/job['notebook'])): raise ValueError('accepted code mismatch')
    if (dest/'response.json').exists() and read(dest/'response.json').get('kernelId')!=meta['id']:
        raise ValueError('accepted kernel identity changed')
    status=get(API+'/kernels/status?'+query(execution['slug']),credential)
    save(dest/'latest-metadata.json',meta);save(dest/'latest-status.json',status)
    print(execution['slug'],status['status']);return status


def push(number):
    spec,job,inputs=pins(number);dest=HERE/f'job{number:02d}';execution=read(dest/'execution.json')
    subprocess.run(['git','ls-files','--error-unmatch',str((dest/'execution.json').relative_to(ROOT))],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    subprocess.run(['git','diff','--exit-code','HEAD','--',str((dest/'execution.json').relative_to(ROOT))],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    if execution['notebook_sha256']!=sha(ROOT/job['notebook']) or execution['campaign_sha256']!=sha(HERE/'campaign.json'):
        raise ValueError('execution changed')
    request=dict(id=0,slug=OWNER+'/'+execution['slug'],newTitle=execution['slug'],text=json.dumps(read(ROOT/job['notebook']),ensure_ascii=False),
        language='python',kernelType='notebook',isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,
        datasetDataSources=[spec['dataset_input']],kernelDataSources=inputs,competitionDataSources=[],modelDataSources=[],
        sessionTimeoutSeconds=18000,dockerImage=spec['docker_image'],dockerImagePinningType='original')
    credential=token();save(dest/'request.json',request)
    with (dest/'post_once.lock').open('x') as f:f.write(stamp()+'\n')
    save(dest/'post.json',dict(status='acceptance_unknown',at=stamp()))
    call=urllib.request.Request(API+'/kernels/push',data=json.dumps(request,ensure_ascii=False).encode(),method='POST',
        headers={'Authorization':'Bearer '+credential,'Content-Type':'application/json'})
    with urllib.request.urlopen(call,timeout=120) as response: result=json.loads(response.read())
    save(dest/'response.json',result)
    if result.get('error') or result.get('versionNumber')!=1: raise ValueError('POST not accepted; preserve lock and do not retry')
    current(number)


if __name__=='__main__':
    socket.setdefaulttimeout(45)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['preflight','push','status','recover']);p.add_argument('--job',type=int,choices=[1],required=True);a=p.parse_args()
    if a.mode=='preflight':preflight(a.job)
    elif a.mode=='push':push(a.job)
    elif a.mode=='status':current(a.job)
    else:
        spec,job,_=pins(a.job);dest=HERE/f'job{a.job:02d}';execution=read(dest/'execution.json')
        status=current(a.job)
        fetch(job,execution['slug'],dest/'recovered')
        if status['status']!='complete':
            raise RuntimeError('failed/cancelled Notebook raw recovered; no release')
        report=verify_api(dest/'recovered',job,spec,ROOT/job['notebook']);save(dest/'recovery_report.json',report)
        print('全回収合格:',report['verified_matches'],'試合・3対。D0全8戦の検査用証拠が揃った。')
