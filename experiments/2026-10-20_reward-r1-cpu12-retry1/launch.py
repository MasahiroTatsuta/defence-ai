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
from common import HERE,ROOT,OWNER,read,save,sha,stamp,verified_tls
from recover import codes,fetch
PREP=HERE
JOB_NUMBER=1
sys.path.insert(0,str(PREP))
from audit import verify
sys.path.insert(0,str(ROOT/'kaggle_nb'))
from fetch_kernel import API,get,token

def query(slug): return urllib.parse.urlencode(dict(user_name=OWNER,kernel_slug=slug))

def pins(number):
    if number!=JOB_NUMBER:raise ValueError('only assigned smoke job authorized')
    spec=read(PREP/'campaign.json');job=spec['jobs'][number-1];build=read(PREP/'build_manifest.json')
    v=read(PREP/'verification.json')
    if sha(PREP/'campaign.json')!=build['campaign_sha256'] or v['status']!='passed' or v['build_manifest_sha256']!=sha(PREP/'build_manifest.json'):
        raise ValueError('runtime not verified/frozen')
    for name,pin in build['sources_sha256'].items():
        if sha(PREP/name)!=pin:raise ValueError('runtime source changed')
    for name,pin in spec['helpers_sha256'].items():
        if sha(PREP/'runtime'/name)!=pin:raise ValueError('helper changed')
    nb=ROOT/job['notebook']
    if sha(nb)!=build['notebooks_sha256'][job['notebook']]:raise ValueError('Notebook changed')
    codes(read(nb))
    if job['id']!='cpu12_resource_001' or job['requires']!=['cpu_smoke_001'] or job['phase']!='resource_diag':
        raise ValueError('smoke scope changed')
    first=ROOT/'experiments/2026-10-20_reward-r1-cpu-first/job01'
    gate=spec['first_recovery_gate']
    if sha(first/'recovery_report.json')!=gate['recovery_report_sha256'] or sha(first/'recovered/inventory.json')!=gate['api_inventory_sha256']:
        raise ValueError('first API receipt changed')
    for p in [PREP/'campaign.json',PREP/'build_manifest.json',PREP/'verification.json',nb,*PREP.glob('*.py'),*HERE.glob('*.py')]:
        subprocess.run(['git','ls-files','--error-unmatch',str(p.relative_to(ROOT))],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
        subprocess.run(['git','diff','--exit-code','HEAD','--',str(p.relative_to(ROOT))],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    completed=ROOT/'experiments/2026-10-20_reward-r1-cpu-completion/completion.json'
    if sha(completed)!=spec['prior_cpu_completion_sha256'] or read(completed)['verified_matches']!=24:
        raise ValueError('CPU24 completion gate differs')
    return spec,job,spec['kernel_inputs']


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
    spec,job,inputs=pins(number);dest=HERE/'job01';dest.mkdir(exist_ok=True)
    if (dest/'execution.json').exists(): raise RuntimeError('execution already fixed; do not reallocate slug')
    snapshots=dest/'preflight';snapshots.mkdir(exist_ok=True);credential=token()
    owned=listing('kernels',credential,snapshots)
    numbers=[int(m.group(1)) for r in owned if (m:=re.fullmatch(OWNER+r'/defence-ai(\d+)',r['ref']))]
    if not numbers: raise ValueError('owner kernels unavailable')
    slug='defence-ai'+str(max(numbers)+1)
    base=get(API+'/kernels/pull?'+query(spec['kernel_inputs'][0].split('/')[1]),credential)
    save(snapshots/'base-metadata.json',base['metadata'])
    if base['metadata']['currentVersionNumber']!=1 or base['metadata']['dockerImage']!=spec['docker_image']:
        raise ValueError('base runtime version/image changed')
    for ref in spec['kernel_inputs']:
        meta=get(API+'/kernels/pull?'+query(ref.split('/')[1]),credential)['metadata']
        remote=get(API+'/kernels/status?'+query(ref.split('/')[1]),credential)
        save(snapshots/(ref.split('/')[1]+'.json'),meta)
        if meta['currentVersionNumber']!=1 or remote['status']!='complete': raise ValueError('Input not fixed complete v1')
    import shutil
    if shutil.disk_usage(ROOT).free<12*1024**3: raise ValueError('10GiB reserve plus 2GiB recovery required')
    datasets=listing('datasets',credential,snapshots)
    target,=[r for r in datasets if r['ref']==spec['dataset_input']]
    if target['currentVersionNumber']!=1 or not target['isPrivate']: raise ValueError('distribution Input changed')
    ready=get(API+'/datasets/status/'+spec['dataset_input'],credential)
    if (ready if isinstance(ready,str) else ready.get('status'))!='ready': raise ValueError('distribution Input not ready')
    save(snapshots/'dataset-status.json',ready)
    prior=read(ROOT/'experiments/2026-10-20_reward-r1-budget-and-zips/budget_report.json')
    extra=0
    for inv in (ROOT/'experiments').glob('*reward-r1-cpu12*/job*/recovered/inventory.json'):
        extra+=sum(x['bytes'] for x in read(inv).values())+inv.stat().st_size
    reserved=extra+prior['known_prior_retained_bytes']+prior['zip_artifact_bytes']+2*128*1024**2+job['output_lease_bytes']
    if reserved>5*1024**3:raise ValueError('global five-GiB reserve exceeded')
    save(snapshots/'resource_reservation.json',dict(reserved_bytes=reserved,cap_bytes=5*1024**3,performance_released=False))
    execution=dict(status='preflight_passed',job=number,slug=slug,version=1,checked_at=stamp(),
        campaign_sha256=sha(PREP/'campaign.json'),notebook_sha256=sha(ROOT/job['notebook']),
        source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        kernel_inputs=inputs,dataset=spec['dataset_input'],scope='only preregistered 12 resource diagnostic matches; no performance release', binding_sha256=sha(PREP/'first_gate.json'), session_timeout_seconds=28800)
    save(dest/'execution.json',execution)
    print('preflight合格:',slug,'v1。execution.jsonをコミット後にpushしてください。')


def current(number):
    spec,job,inputs=pins(number);dest=HERE/'job01';execution=read(dest/'execution.json');credential=token()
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
    spec,job,inputs=pins(number);dest=HERE/'job01';execution=read(dest/'execution.json')
    subprocess.run(['git','ls-files','--error-unmatch',str((dest/'execution.json').relative_to(ROOT))],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    subprocess.run(['git','diff','--exit-code','HEAD','--',str((dest/'execution.json').relative_to(ROOT))],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    if execution['notebook_sha256']!=sha(ROOT/job['notebook']) or execution['campaign_sha256']!=sha(PREP/'campaign.json'):
        raise ValueError('execution changed')
    request=dict(id=0,slug=OWNER+'/'+execution['slug'],newTitle=execution['slug'],text=json.dumps(read(ROOT/job['notebook']),ensure_ascii=False),
        language='python',kernelType='notebook',isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,
        datasetDataSources=[spec['dataset_input']],kernelDataSources=inputs,competitionDataSources=[],modelDataSources=[],
        sessionTimeoutSeconds=28800,dockerImage=spec['docker_image'],dockerImagePinningType='original')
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
    verified_tls()
    socket.setdefaulttimeout(45)
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['preflight','push','status','recover']);p.add_argument('--job',type=int,choices=[JOB_NUMBER],default=JOB_NUMBER);a=p.parse_args()
    if a.mode=='preflight':preflight(a.job)
    elif a.mode=='push':push(a.job)
    elif a.mode=='status':current(a.job)
    else:
        spec,job,_=pins(a.job);dest=HERE/'job01';execution=read(dest/'execution.json')
        status=current(a.job)
        fetch(execution['slug'],dest/'recovered')
        if status['status']!='complete':
            raise RuntimeError('failed/cancelled Notebook raw recovered; no release')
        report=verify(dest/'recovered',a.job);save(dest/'recovery_report.json',report)
        print('全回収合格:',report['verified_matches'],'試合。性能比較は起動しない。')
