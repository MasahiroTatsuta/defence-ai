"""GPU本学習1版の事前検査/一度だけPOST/状態/全回収。トークンは保存しない。"""
import argparse
import json
from pathlib import Path
import re
import socket
import subprocess
import sys
import urllib.parse
import urllib.request
from io_utils import read,save,sha,stamp
from recover import codes,fetch,verify_api

HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1];OWNER='masahirotatsuta'
sys.path.insert(0,str(ROOT/'kaggle_nb'))
from fetch_kernel import API,get,token

def query(slug):return urllib.parse.urlencode(dict(user_name=OWNER,kernel_slug=slug))

def pins():
    spec=read(HERE/'campaign.json');build=read(HERE/'build_manifest.json');check=read(HERE/'verification.json')
    if check['status']!='passed' or check['build_manifest_sha256']!=sha(HERE/'build_manifest.json'):raise ValueError('unverified build')
    paths=[HERE/'build_manifest.json',HERE/'verification.json']
    for name,pin in build['sources_sha256'].items():
        p=HERE/name
        if sha(p)!=pin:raise ValueError('source changed: '+name)
        paths.append(p)
    for name,key in [('campaign.json','campaign_sha256'),('binding.json','binding_sha256'),('setup_gpu.sh','setup_sha256'),('storage_policy.json','storage_policy_sha256')]:
        p=HERE/name
        if sha(p)!=build[key]:raise ValueError('binding changed: '+name)
        paths.append(p)
    nb=ROOT/spec['notebook'];paths.append(nb)
    if sha(nb)!=build['notebook_sha256'] or len(codes(read(nb)))!=4:raise ValueError('Notebook changed')
    for p in paths:
        subprocess.run(['git','ls-files','--error-unmatch',str(p.relative_to(ROOT))],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
        subprocess.run(['git','diff','--exit-code','HEAD','--',str(p.relative_to(ROOT))],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    return spec

def listing(kind,credential,dest):
    rows=[]
    for page in range(1,21):
        opts=dict(group='profile',user=OWNER,page=page,pageSize=100) if kind=='kernels' else dict(group='my',page=page)
        part=get(API+'/'+kind+'/list?'+urllib.parse.urlencode(opts),credential);save(dest/f'{kind}-page{page}.json',part)
        if not isinstance(part,list):raise ValueError('invalid owner listing')
        if not part:return rows
        rows.extend(part)
    raise ValueError('owner pagination incomplete')

def preflight():
    spec=pins();dest=HERE/'job01';dest.mkdir(exist_ok=True)
    import shutil
    if shutil.disk_usage(ROOT).free<10*1024**3+1024**3:raise ValueError('insufficient free storage for full recovery plus 10GiB reserve')
    if (dest/'execution.json').exists():raise ValueError('already allocated; do not reallocate')
    snap=dest/'preflight';snap.mkdir(exist_ok=True);credential=token()
    quota=get(API+'/kernels/quota',credential);save(snap/'quota.json',quota);g=quota['gpuQuota']
    seconds=lambda x:x.get('seconds',0)+x.get('nanos',0)/1e9
    remaining=seconds(g['totalTimeAllowed'])-seconds(g['timeUsed'])-seconds(g.get('timeReserved',{}))
    budget=spec['gpu_budget']
    if seconds(g.get('timeReserved',{}))!=0:raise ValueError('another GPU job is reserved/running')
    if quota['quotaRefreshTime']!=budget['quota_refresh'] or abs(seconds(g['timeUsed'])-budget['observed_quota_used_seconds'])>.001:
        raise ValueError('GPU usage changed since build; recalculate cumulative eight-hour budget before allocation')
    if remaining<spec['execution_budget_seconds']:raise ValueError('insufficient live GPU quota')
    base=get(API+'/kernels/pull?'+query('defence-ai7'),credential)['metadata'];save(snap/'gpu-base-metadata.json',base)
    if base['currentVersionNumber']!=2 or base['dockerImage']!=spec['gpu_image'] or base['machineShape']!='NvidiaTeslaT4' or not base['enableGpu']:raise ValueError('GPU image/reference changed')
    for ref in spec['kernel_inputs']:
        meta=get(API+'/kernels/pull?'+query(ref.split('/')[1]),credential)['metadata'];save(snap/(ref.split('/')[1]+'.json'),meta)
        state=get(API+'/kernels/status?'+query(ref.split('/')[1]),credential)
        if meta['currentVersionNumber']!=1 or state['status']!='complete':raise ValueError('adapter input changed/incomplete')
    datasets=listing('datasets',credential,snap);target,=[r for r in datasets if r['ref']==spec['dataset']]
    if target['currentVersionNumber']!=1 or not target['isPrivate']:raise ValueError('distribution Input changed')
    owned=listing('kernels',credential,snap)
    numbers=[int(m.group(1)) for r in owned if (m:=re.fullmatch(OWNER+r'/defence-ai(\d+)',r['ref']))]
    slug='defence-ai'+str(max(numbers)+1)
    save(dest/'execution.json',dict(status='preflight_passed',slug=slug,version=1,checked_at=stamp(),
        source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        notebook_sha256=sha(ROOT/spec['notebook']),campaign_sha256=sha(HERE/'campaign.json'),remaining_gpu_seconds=remaining,
        scope='fresh native A4+B4 smoke then fresh main A3h+B3h; same T4/C0; no CPU performance/submission'))
    print('preflight合格:',slug,'GPU残り',remaining/3600,'時間。execution.jsonをコミット後push。')

def current(check_code=True):
    spec=pins();dest=HERE/'job01';execution=read(dest/'execution.json');credential=token()
    status=get(API+'/kernels/status?'+query(execution['slug']),credential)
    if check_code:
        pulled=get(API+'/kernels/pull?'+query(execution['slug']),credential);meta=pulled['metadata']
        if meta['currentVersionNumber']!=1 or meta['dockerImage']!=spec['gpu_image'] or meta['machineShape']!='NvidiaTeslaT4':raise ValueError('GPU version/image/shape mismatch')
        if not all(meta[k] is True for k in ('isPrivate','enableGpu','enableInternet')) or meta['enableTpu'] is not False:raise ValueError('GPU execution flags mismatch')
        if set(meta['kernelDataSources'])!=set(spec['kernel_inputs']) or meta['datasetDataSources']!=[spec['dataset']]:raise ValueError('Input mismatch')
        if codes(json.loads(pulled['blob']['source']))!=codes(read(ROOT/spec['notebook'])):raise ValueError('actual code mismatch')
        if read(dest/'response.json')['kernelId']!=meta['id']:raise ValueError('kernel identity changed')
        save(dest/'latest-metadata.json',meta)
    save(dest/'latest-status.json',status);return status

def push():
    spec=pins();dest=HERE/'job01';execution=read(dest/'execution.json');p=dest/'execution.json'
    subprocess.run(['git','ls-files','--error-unmatch',str(p.relative_to(ROOT))],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    subprocess.run(['git','diff','--exit-code','HEAD','--',str(p.relative_to(ROOT))],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    if execution['notebook_sha256']!=sha(ROOT/spec['notebook']) or execution['campaign_sha256']!=sha(HERE/'campaign.json'):raise ValueError('execution changed')
    request=dict(id=0,slug=OWNER+'/'+execution['slug'],newTitle=execution['slug'],text=json.dumps(read(ROOT/spec['notebook']),ensure_ascii=False),
        language='python',kernelType='notebook',isPrivate=True,enableGpu=True,enableTpu=False,enableInternet=True,machineShape='NvidiaTeslaT4',
        datasetDataSources=[spec['dataset']],kernelDataSources=spec['kernel_inputs'],competitionDataSources=[],modelDataSources=[],
        sessionTimeoutSeconds=spec['notebook_seconds'],dockerImage=spec['gpu_image'],dockerImagePinningType='original')
    save(dest/'request.json',request)
    with (dest/'post_once.lock').open('x') as f:f.write(stamp()+'\n')
    save(dest/'post.json',dict(status='acceptance_unknown',at=stamp()))
    call=urllib.request.Request(API+'/kernels/push',data=json.dumps(request,ensure_ascii=False).encode(),method='POST',
        headers={'Authorization':'Bearer '+token(),'Content-Type':'application/json'})
    with urllib.request.urlopen(call,timeout=120) as response:result=json.loads(response.read())
    save(dest/'response.json',result)
    if result.get('error') or result.get('versionNumber')!=1:raise ValueError('POST not accepted; preserve lock, do not resend')
    print(execution['slug'],current()['status'])

def recover():
    spec=pins();dest=HERE/'job01';execution=read(dest/'execution.json');status=current()
    fetch(execution['slug'],dest/'recovered')
    if status['status']!='complete':raise RuntimeError('failed Notebook all raw files recovered; no gate release')
    report=verify_api(dest/'recovered',spec,ROOT/spec['notebook']);save(dest/'recovery_report.json',report)
    print('GPU本学習全回収合格:',report['verified_matches'],'戦',report['optimizer_updates'])

if __name__=='__main__':
    socket.setdefaulttimeout(45);p=argparse.ArgumentParser(description=__doc__);p.add_argument('mode',choices=['preflight','push','status','recover']);a=p.parse_args()
    if a.mode=='status':print(current())
    else:globals()[a.mode]()
