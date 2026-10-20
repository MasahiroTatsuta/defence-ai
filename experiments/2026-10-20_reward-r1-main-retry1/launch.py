"""固定疎通Notebookのlive事前検査、一度だけPOST、全回収。"""
import argparse
import json
import re
import shutil
import socket
import subprocess
import sys
import urllib.parse
import urllib.request
from common import HERE, ROOT, OWNER, read, save, sha, stamp, verified_tls
from recover import codes, fetch, verify

sys.path.insert(0,str(ROOT/'kaggle_nb'))
from fetch_kernel import API, get, token


def query(slug):
    return urllib.parse.urlencode(dict(user_name=OWNER,kernel_slug=slug))


def pins():
    spec, build, checked = [read(HERE/name) for name in ('campaign.json','build_manifest.json','verification.json')]
    if checked['status'] != 'passed' or checked['build_manifest_sha256'] != sha(HERE/'build_manifest.json'):
        raise ValueError('build not verified')
    paths = [HERE/name for name in ('campaign.json','build_manifest.json','verification.json')]
    if sha(HERE/'live_readiness.json') != build['live_readiness_sha256']:
        raise ValueError('live readiness receipt changed')
    paths.append(HERE/'live_readiness.json')
    for name, pin in build['monitoring_sources_sha256'].items():
        path = ROOT/name
        if sha(path) != pin:
            raise ValueError('monitor/recovery common source changed: '+name)
        paths.append(path)
    if sha(HERE/'campaign.json') != build['campaign_sha256']:
        raise ValueError('campaign changed')
    for name, pin in build['sources_sha256'].items():
        path = HERE/name
        if sha(path) != pin:
            raise ValueError('connection source changed: '+name)
        paths.append(path)
    source = ROOT/'experiments/2026-10-19_reward-r1'
    for name, pin in build['implementation_sources_sha256'].items():
        path = source/name
        if sha(path) != pin:
            raise ValueError('R1 implementation changed')
        paths.append(path)
    notebook = ROOT/spec['notebook']
    if sha(notebook) != build['notebook_sha256']:
        raise ValueError('Notebook changed')
    codes(read(notebook))
    paths.append(notebook)
    for path in paths:
        relative = str(path.relative_to(ROOT))
        subprocess.run(['git','ls-files','--error-unmatch',relative],cwd=ROOT,stdout=subprocess.DEVNULL,check=True)
        subprocess.run(['git','diff','--exit-code','HEAD','--',relative],cwd=ROOT,stdout=subprocess.DEVNULL,check=True)
    return spec


def listing(kind, credential, dest):
    rows = []
    for page in range(1,21):
        options = dict(group='profile',user=OWNER,page=page,pageSize=100) if kind=='kernels' else dict(group='my',page=page)
        part = get(API+'/'+kind+'/list?'+urllib.parse.urlencode(options),credential)
        save(dest/(kind+'-page'+str(page)+'.json'),part)
        if not isinstance(part,list):
            raise ValueError('invalid owner listing')
        if not part:
            return rows
        rows.extend(part)
    raise ValueError('owner pagination incomplete')


def preflight():
    spec = pins()
    verified_tls()
    from audit import verify_prior_local
    from contract import budget
    from check_live import BASELINE
    verify_prior_local()
    dest = HERE/'job01'
    if (dest/'execution.json').exists():
        raise FileExistsError('execution already allocated')
    if shutil.disk_usage(ROOT).free < 12*1024**3:
        raise ValueError('ten GiB reserve plus two GiB recovery required')
    snap = dest/'preflight'
    snap.mkdir(parents=True,exist_ok=True)
    credential = token()
    from check_live import prior_jobs
    prior_jobs(credential,snap)
    quota = get(API+'/kernels/quota',credential)
    save(snap/'quota.json',quota)
    current_budget=budget(read(BASELINE),quota)
    if current_budget != spec['gpu_budget']:
        raise ValueError('live cumulative GPU budget changed; rebuild before allocation, do not reuse stale budget')
    seconds = lambda d:d.get('seconds',0)+d.get('nanos',0)/1e9
    gpu = quota['gpuQuota']
    remaining = seconds(gpu['totalTimeAllowed'])-seconds(gpu['timeUsed'])-seconds(gpu.get('timeReserved',{}))
    if seconds(gpu.get('timeReserved',{})) != 0 or remaining < spec['execution_budget_seconds']:
        raise ValueError('GPU reservation exists or quota insufficient')
    base = get(API+'/kernels/pull?'+query('defence-ai7'),credential)['metadata']
    save(snap/'gpu-base-metadata.json',base)
    if (base['currentVersionNumber'] != 2 or base['dockerImage'] != spec['gpu_image']
            or base['machineShape'] != 'NvidiaTeslaT4' or base['enableGpu'] is not True):
        raise ValueError('live GPU reference/image changed')
    for ref in spec['kernel_inputs']:
        meta = get(API+'/kernels/pull?'+query(ref.split('/')[1]),credential)['metadata']
        status = get(API+'/kernels/status?'+query(ref.split('/')[1]),credential)
        save(snap/(ref.split('/')[1]+'.json'),dict(metadata=meta,status=status))
        if meta['currentVersionNumber'] != 1 or status['status'] != 'complete':
            raise ValueError('source Input is not fixed complete v1')
    datasets = listing('datasets',credential,snap)
    target, = [r for r in datasets if r['ref']==spec['dataset']]
    if target['currentVersionNumber'] != 1 or not target['isPrivate']:
        raise ValueError('distribution version/privacy changed')
    status = get(API+'/datasets/status/'+spec['dataset'],credential)
    save(snap/'dataset-status.json',status)
    if (status if isinstance(status,str) else status.get('status')) != 'ready':
        raise ValueError('Dataset not ready')
    owned = listing('kernels',credential,snap)
    numbers = [int(m.group(1)) for r in owned if (m:=re.fullmatch(OWNER+r'/defence-ai(\d+)',r['ref']))]
    if not numbers:
        raise ValueError('owned kernel list missing')
    slug = 'defence-ai'+str(max(numbers)+1)
    save(dest/'execution.json',dict(status='preflight_passed',slug=slug,version=1,checked_at=stamp(),
        campaign_sha256=sha(HERE/'campaign.json'),notebook_sha256=sha(ROOT/spec['notebook']),
        source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        remaining_gpu_seconds=remaining,quota_used_seconds=seconds(gpu['timeUsed']),quota_refresh=quota['quotaRefreshTime'],
        scope=spec['scope']))
    print('preflight passed:',slug,'remaining GPU hours',round(remaining/3600,3),flush=True)


def current():
    spec = pins()
    verified_tls()
    dest = HERE/'job01'
    execution = read(dest/'execution.json')
    credential = token()
    pulled = get(API+'/kernels/pull?'+query(execution['slug']),credential)
    meta = pulled['metadata']
    if (meta['currentVersionNumber'] != 1 or meta['dockerImage'] != spec['gpu_image'] or not meta['isPrivate']
            or meta['machineShape'] != 'NvidiaTeslaT4' or meta['enableGpu'] is not True
            or meta['enableInternet'] is not True or meta['enableTpu'] is not False
            or set(meta['kernelDataSources']) != set(spec['kernel_inputs']) or meta['datasetDataSources'] != [spec['dataset']]
            or codes(json.loads(pulled['blob']['source'])) != codes(read(ROOT/spec['notebook']))):
        raise ValueError('accepted saved version/code/GPU/Input differs')
    if (dest/'response.json').exists() and read(dest/'response.json')['kernelId'] != meta['id']:
        raise ValueError('accepted kernel identity changed')
    status = get(API+'/kernels/status?'+query(execution['slug']),credential)
    save(dest/'latest-metadata.json',meta)
    save(dest/'latest-status.json',status)
    return status


def push():
    spec = pins()
    verified_tls()
    dest = HERE/'job01'
    execution = read(dest/'execution.json')
    relative = str((dest/'execution.json').relative_to(ROOT))
    subprocess.run(['git','ls-files','--error-unmatch',relative],cwd=ROOT,stdout=subprocess.DEVNULL,check=True)
    subprocess.run(['git','diff','--exit-code','HEAD','--',relative],cwd=ROOT,stdout=subprocess.DEVNULL,check=True)
    if execution['campaign_sha256'] != sha(HERE/'campaign.json') or execution['notebook_sha256'] != sha(ROOT/spec['notebook']):
        raise ValueError('execution changed')
    request = dict(id=0,slug=OWNER+'/'+execution['slug'],newTitle=execution['slug'],
        text=json.dumps(read(ROOT/spec['notebook']),ensure_ascii=False),language='python',kernelType='notebook',
        isPrivate=True,enableGpu=True,enableTpu=False,enableInternet=True,machineShape='NvidiaTeslaT4',
        datasetDataSources=[spec['dataset']],kernelDataSources=spec['kernel_inputs'],competitionDataSources=[],modelDataSources=[],
        sessionTimeoutSeconds=spec['execution_budget_seconds'],dockerImage=spec['gpu_image'],dockerImagePinningType='original')
    save(dest/'request.json',request)
    with (dest/'post_once.lock').open('x') as f:
        f.write(stamp()+'\n')
    save(dest/'post.json',dict(status='acceptance_unknown',at=stamp()))
    call = urllib.request.Request(API+'/kernels/push',data=json.dumps(request,ensure_ascii=False).encode(),method='POST',
        headers={'Authorization':'Bearer '+token(),'Content-Type':'application/json'})
    with urllib.request.urlopen(call,timeout=120) as response:
        result = json.loads(response.read())
    save(dest/'response.json',result)
    if result.get('error') or result.get('versionNumber') != 1:
        raise ValueError('POST not accepted; retain lock, do not resend')
    print(execution['slug'],current()['status'],flush=True)


def recover():
    spec = pins()
    dest = HERE/'job01'
    execution = read(dest/'execution.json')
    status = current()
    fetch(execution['slug'],dest/'recovered')
    if status['status'] != 'complete':
        save(dest/'failure_recovery.json',dict(status='failed_all_raw_recovered',kernel_status=status['status'],
            archive_inventory_sha256=sha(dest/'recovered/inventory.json')))
        raise RuntimeError('failed Notebook all raw outputs recovered; success gate remains closed')
    report = verify(dest/'recovered',spec)
    # Notebook外の起動/終了も含む実GPU消費を終端で確認する。原本や学習時間は変更しない。
    from contract import verify_final_budget
    from check_live import BASELINE
    quota = get(API+'/kernels/quota',token())
    save(HERE/'quota_after.json',quota)
    consumed = verify_final_budget(read(BASELINE),quota,spec['gpu_budget']['quota_refresh'])
    report.update(cumulative_gpu_seconds=consumed,cumulative_gpu_budget_verified=True)
    save(dest/'recovery_report.json',report)
    print('all output verified:',report['verified_matches'],'matches',report['optimizer_updates'],flush=True)


if __name__ == '__main__':
    socket.setdefaulttimeout(45)
    parser = argparse.ArgumentParser()
    parser.add_argument('mode',choices=['preflight','push','status','recover'])
    args = parser.parse_args()
    if args.mode == 'status':
        print(current())
    else:
        globals()[args.mode]()
