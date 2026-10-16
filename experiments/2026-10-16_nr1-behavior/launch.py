"""指定された固定Phase2 jobだけを新slugへ一度POSTする。GET再照合/回収は独立して再開可能。"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import socket
import subprocess
import sys
import urllib.parse
import urllib.request

SOURCE=Path(__file__).resolve().parent
ROOT=SOURCE.parents[1]
HERE=SOURCE/'job01'
NUMBER=1
sys.path.insert(0,str(SOURCE))
from evidence import read, save, sha
from recover import codes, fetch, verify_api
sys.path.insert(0,str(ROOT/'kaggle_nb'))
from fetch_kernel import API, get, token
OWNER='masahirotatsuta'


def stamp():return datetime.now(timezone.utc).isoformat()
def query(slug):return urllib.parse.urlencode(dict(user_name=OWNER,kernel_slug=slug))


def pins():
    spec=read(SOURCE/'campaign.json');job=spec['jobs'][NUMBER-1];build=read(SOURCE/'build_manifest.json')
    assert job['job']==NUMBER and len(job['cards'])==(2 if NUMBER==1 else 6)
    assert {c['phase'] for c in job['cards']}=={'pilot'}
    assert spec['binding']['branch']=='NR1' and sha(SOURCE/'binding.json')==spec['binding_sha256']
    assert sha(SOURCE/'campaign.json')==build['campaign_sha256']
    for name,digest in build['sources_sha256'].items():assert sha(SOURCE/name)==digest,name
    nb=ROOT/job['notebook']
    expected=build['notebooks_sha256'][job['notebook']] if NUMBER==1 else read(SOURCE/'job02_release.json')['notebook_sha256']
    assert sha(nb)==expected and len(codes(read(nb)))==4
    for n in job['requires']:
        report=read(SOURCE/f'job{n:02d}/recovery_report.json')
        assert verify_api(SOURCE/f'job{n:02d}/recovered',spec['jobs'][n-1],spec,report['kernel_ref'].split('/')[1])==report
    for p in [SOURCE/'campaign.json',SOURCE/'binding.json',SOURCE/'build_manifest.json',SOURCE/'verification.json',nb,*SOURCE.glob('*.py')]:
        subprocess.run(['git','diff','--exit-code','HEAD','--',str(p.relative_to(ROOT))],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    assert read(SOURCE/'verification.json')['status']=='passed'
    assert read(SOURCE/'verification.json')['build_manifest_sha256']==sha(SOURCE/'build_manifest.json')
    for record in spec['archives'].values():assert sha(ROOT/record['path'])==record['sha256']
    return spec,job



def kernel_inputs(spec):
    import ast
    job=spec['jobs'][NUMBER-1]
    first=read(ROOT/job['notebook'])['cells'][0]['source']
    gates=ast.literal_eval(ast.parse(first).body[0].value)
    assert set(gates)=={str(n) for n in job['requires']}
    return [spec['kernel_input']]+[p['kernel_ref'] for p in spec['binding']['phase1_proofs'].values()]+[gates[str(n)]['kernel_ref'] for n in job['requires']]


def listing(kind,credential,dest):
    result=[]
    for page in range(1,21):
        opts=dict(group='profile',user=OWNER,page=page,pageSize=100) if kind=='kernels' else dict(group='my',page=page)
        chunk=get(API+'/'+kind+'/list?'+urllib.parse.urlencode(opts),credential)
        assert isinstance(chunk,list);save(dest/f'{kind}-page{page}.json',chunk)
        if not chunk:return result
        result.extend(chunk)
    raise RuntimeError('全ページの所有一覧を取得できません')


def preflight():
    spec,job=pins();credential=token();dest=HERE/'preflight';dest.mkdir(exist_ok=True)
    owned=listing('kernels',credential,dest);refs={r['ref'] for r in owned}
    assert OWNER+'/defence-ai226' in refs and OWNER+'/defence-ai249' in refs
    numbers=[int(m.group(1)) for r in refs if (m:=re.fullmatch(OWNER+r'/defence-ai(\d+)',r))]
    slug='defence-ai'+str(max(numbers)+1);assert OWNER+'/'+slug not in refs
    active=[]
    for row in owned:
        value=str(row.get('status','')).lower()
        if value in ('running','queued','pending'):active.append(row['ref'])
    metadata=get(API+'/kernels/pull?'+query('defence-ai226'),credential)['metadata']
    status=get(API+'/kernels/status?'+query('defence-ai226'),credential)
    save(dest/'input-metadata.json',metadata);save(dest/'input-status.json',status)
    assert metadata['id']==138205902 and metadata['currentVersionNumber']==spec['kernel_input_version']==1
    assert metadata['isPrivate'] and metadata['dockerImage']==spec['docker_image'] and status['status']=='complete'
    assert all(metadata[k] is False for k in ('enableGpu','enableTpu','enableInternet'))
    dataset,=[r for r in listing('datasets',credential,dest) if r['ref']==spec['dataset_input']]
    assert dataset['isPrivate'] and dataset['currentVersionNumber']==spec['dataset_input_version']==1
    ready=get(API+'/datasets/status/'+spec['dataset_input'],credential)
    assert (ready if isinstance(ready,str) else ready.get('status'))=='ready'
    save(dest/'dataset-metadata.json',dataset);save(dest/'dataset-status.json',ready)
    for proof in spec['binding']['phase1_proofs'].values():
        oldslug=proof['kernel_ref'].split('/')[1]
        oldmeta=get(API+'/kernels/pull?'+query(oldslug),credential)
        oldstatus=get(API+'/kernels/status?'+query(oldslug),credential)
        save(dest/(oldslug+'-metadata.json'),oldmeta['metadata']);save(dest/(oldslug+'-status.json'),oldstatus)
        assert oldmeta['metadata']['id']==proof['kernel_id'] and oldmeta['metadata']['currentVersionNumber']==1
        assert oldstatus['status']=='complete'
        assert oldmeta['metadata']['isPrivate'] and oldmeta['metadata']['dockerImage']==spec['docker_image']
        assert all(oldmeta['metadata'][k] is False for k in ('enableGpu','enableTpu','enableInternet'))
        prior_job=int(next(k for k,v in spec['binding']['phase1_proofs'].items() if v==proof))
        prior_spec=read(ROOT/'experiments/2026-10-16_loss-diagnostics-retry2/campaign.json')
        prior_nb=ROOT/prior_spec['jobs'][prior_job-1]['notebook']
        assert codes(json.loads(oldmeta['blob']['source']))==codes(read(prior_nb))
    assert len(kernel_inputs(spec))==9+len(job['requires'])
    execution=dict(status='preflight_passed',checked_at=stamp(),job=NUMBER,slug=slug,version=1,timeout_seconds=14400,
        campaign_id=spec['campaign_id'],campaign_sha256=sha(SOURCE/'campaign.json'),notebook_sha256=sha(ROOT/job['notebook']),
        source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        target_absent_method='complete owner pagination',active_in_owner_list=active,
        authorized_scope='only this fixed NR1 behavior job; no exploration/training/submission',
        reported_cpu_parallel_capacity=5,parallel_jobs_for_this_pilot=1,
        performance_samples_added=0,submitted=False)
    if (HERE/'execution.json').exists():assert read(HERE/'execution.json')['slug']==slug
    save(HERE/'execution.json',execution)
    print(json.dumps({k:execution[k] for k in ('status','slug','version','active_in_owner_list')},ensure_ascii=False))


def current():
    spec,job=pins();execution=read(HERE/'execution.json');credential=token()
    pulled=get(API+'/kernels/pull?'+query(execution['slug']),credential);m=pulled['metadata']
    assert m['currentVersionNumber']==1 and m['language']=='python' and m['kernelType']=='notebook'
    assert m['isPrivate'] and all(m[k] is False for k in ('enableGpu','enableTpu','enableInternet'))
    assert m['dockerImage']==spec['docker_image'] and set(m['kernelDataSources'])==set(kernel_inputs(spec))
    assert m['datasetDataSources']==[spec['dataset_input']] and not m['competitionDataSources'] and not m['modelDataSources']
    assert codes(json.loads(pulled['blob']['source']))==codes(read(ROOT/job['notebook']))
    if (HERE/'accepted.json').exists():assert m['id']==read(HERE/'accepted.json')['kernel_id']
    status=get(API+'/kernels/status?'+query(execution['slug']),credential)
    save(HERE/'latest-metadata.json',m);save(HERE/'latest-status.json',dict(observed_at=stamp(),**status))
    print(json.dumps(dict(slug=execution['slug'],version=1,kernel_id=m['id'],status=status['status']),ensure_ascii=False))
    return status


def push():
    spec,job=pins();execution=read(HERE/'execution.json')
    for path in [SOURCE/'launch.py',HERE/'execution.json']:
        subprocess.run(['git','ls-files','--error-unmatch',str(path.relative_to(ROOT))],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
        subprocess.run(['git','diff','--exit-code','HEAD','--',str(path.relative_to(ROOT))],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
    assert not (HERE/'post_once.lock').exists(), '受理不明でも再POSTしない'
    assert execution['campaign_sha256']==sha(SOURCE/'campaign.json') and execution['notebook_sha256']==sha(ROOT/job['notebook'])
    credential=token();notebook=read(ROOT/job['notebook'])
    request=dict(id=0,slug=OWNER+'/'+execution['slug'],newTitle=execution['slug'],text=json.dumps(notebook,ensure_ascii=False),
        language='python',kernelType='notebook',isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,
        datasetDataSources=[spec['dataset_input']],kernelDataSources=kernel_inputs(spec),competitionDataSources=[],modelDataSources=[],
        sessionTimeoutSeconds=14400,dockerImage=spec['docker_image'],dockerImagePinningType='original')
    save(HERE/'request.json',request);payload=json.dumps(request,ensure_ascii=False).encode()
    with (HERE/'post_once.lock').open('x') as f:f.write(stamp()+'\n')
    save(HERE/'post.json',dict(status='acceptance_unknown',started_at=stamp(),request_sha256=hashlib.sha256(payload).hexdigest()))
    call=urllib.request.Request(API+'/kernels/push',data=payload,method='POST',headers={'Authorization':'Bearer '+credential,'Content-Type':'application/json'})
    with urllib.request.urlopen(call,timeout=120) as response:result=json.loads(response.read())
    save(HERE/'response.json',result)
    assert not result.get('error') and not any(result.get(k) for k in ('invalidDatasetSources','invalidKernelSources','invalidCompetitionSources','invalidModelSources'))
    assert result['versionNumber']==1
    save(HERE/'accepted.json',dict(kernel_id=result['kernelId'],version=1,url=result['url'],observed_at=stamp()))
    current()


def recover_now():
    spec,job=pins();execution=read(HERE/'execution.json');status=current()
    assert status['status'] in ('complete','error','cancelAcknowledged')
    archive=HERE/'recovered'
    fetch(job,spec,execution['slug'],archive)
    if status['status']!='complete':
        save(HERE/'recovery_result.json',dict(status='failed_notebook_raw_outputs_recovered',kernel=execution['slug'],
            performance_samples_added=0,neutrality_verified=False,subsequent_jobs_started=0))
        print('失敗版の全原本を回収。後続は開始しません。');return
    report=verify_api(archive,job,spec,execution['slug'])
    save(HERE/'recovery_report.json',report);save(HERE/'recovery_result.json',report)
    print('指定NR1動作診断の回収・検査合格。探索は開始しません。')


if __name__=='__main__':
    socket.setdefaulttimeout(45)
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('mode',choices=['preflight','push','status','recover']);parser.add_argument('--job',type=int,choices=[1,2],required=True);args=parser.parse_args()
    NUMBER=args.job;HERE=SOURCE/f'job{NUMBER:02d}';HERE.mkdir(exist_ok=True)
    {'preflight':preflight,'push':push,'status':current,'recover':recover_now}[args.mode]()
