"""固定Phase1 job02〜08の解除・POST一度・GET監視・全回収。native/MLのimportなし。"""
import ast
from datetime import datetime, timezone
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import re
import socket
import subprocess
import sys
import time
import urllib.error
import urllib.request

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SOURCE = ROOT/'experiments/2026-10-16_loss-diagnostics-retry2'
COLD = ROOT/'experiments/2026-10-16_loss-diagnostics-cold-retry2'
sys.path.insert(0, str(COLD))
import launch as pilot
from launch import API, OWNER, get, listing, query, stamp, token
from evidence import read, save, sha, rows
from recover import codes, fetch, verify_api
from release_job import release
import build_notebooks as builder


def committed(paths):
    for p in paths:
        name = str(p.relative_to(ROOT))
        subprocess.run(['git','ls-files','--error-unmatch',name],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)
        subprocess.run(['git','diff','--exit-code','HEAD','--',name],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)


def prerequisites(job, spec):
    gates = {}
    for n in job['requires']:
        report = read(SOURCE/f'job{n:02d}/recovery_report.json')
        assert report == verify_api(SOURCE/f'job{n:02d}/recovered',spec['jobs'][n-1],spec,report['kernel_ref'].split('/')[1])
        gates[str(n)] = {k:report[k] for k in ('status','campaign_id','kernel_ref','receipt_sha256','archive_inventory_sha256','phase1_started_utc')}
    return gates


def notebook_contract(nb, job, spec, gates):
    assert len(codes(nb)) == 4
    cells = [c['source'] for c in nb['cells'] if c['cell_type']=='code']
    assert all(isinstance(c,str) for c in cells)
    lines = cells[0].split('\n',4)
    expected = [('RECOVERY_GATES',gates),('SPEC',spec),('JOB',job)]
    for line,(name,value) in zip(lines,expected):
        node, = ast.parse(line).body
        assert node.targets[0].id == name and ast.literal_eval(node.value) == value
    node, = ast.parse(lines[3]).body
    helpers = ast.literal_eval(node.value)
    assert node.targets[0].id == 'HELPER_FILES'
    assert {n:hashlib.sha256(s.encode()).hexdigest() for n,s in helpers.items()} == spec['helpers_sha256']
    assert lines[4] == builder.FIRST and cells[1:] == [builder.SECOND,builder.THIRD,builder.FOURTH]
    assert set(gates) == {str(n) for n in job['requires']}


def pins(n):
    spec,_ = pilot.pins()
    job = spec['jobs'][n-1]
    assert n in range(2,9) and job['requires'] == list(range(1,n))
    record = read(SOURCE/f'job{n:02d}_release.json')
    nbpath = ROOT/job['notebook']
    assert record['notebook_sha256'] == sha(nbpath)
    notebook_contract(read(nbpath),job,spec,record['gates'])
    committed([nbpath,SOURCE/f'job{n:02d}_release.json',HERE/'run.py'])
    return spec,job,record['gates']


def phase_deadline():
    report = read(SOURCE/'job01/recovery_report.json')
    return datetime.fromisoformat(report['phase1_started_utc']).timestamp()+86400


def prepare(n):
    spec,_ = pilot.pins(); job = spec['jobs'][n-1]
    assert time.time()+3900 < phase_deadline(), 'Phase1の残り予算不足。未開始カードを保持'
    gates = prerequisites(job,spec)
    release_path = SOURCE/f'job{n:02d}_release.json'
    if not release_path.exists():
        assert sha(ROOT/job['notebook']) == read(SOURCE/'build_manifest.json')['notebooks_sha256'][job['notebook']]
        release(n)
    assert read(release_path)['gates'] == gates
    notebook_contract(read(ROOT/job['notebook']),job,spec,gates)
    subprocess.run(['git','add','--',job['notebook'],str(release_path.relative_to(ROOT))],cwd=ROOT,check=True)
    dirty = subprocess.run(['git','diff','--cached','--quiet'],cwd=ROOT).returncode
    if dirty:
        staged = subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT,text=True).splitlines()
        assert set(staged) <= {job['notebook'],str(release_path.relative_to(ROOT))}, '他のstaged変更を混ぜない'
        subprocess.run(['git','commit','-m',f'experiment: release fixed diagnostic job {n:02d} after recovery gates'],cwd=ROOT,check=True)
    pins(n)


def preflight(n):
    spec,job,gates = pins(n)
    dest = HERE/f'job{n:02d}'; dest.mkdir(exist_ok=True)
    if (dest/'execution.json').exists(): return
    credential = token(); out = dest/'preflight'; out.mkdir(exist_ok=True)
    owned = listing('kernels',credential,out)
    refs = {v['ref'] for v in owned}
    numbers = [int(m.group(1)) for r in refs if (m:=re.fullmatch(OWNER+r'/defence-ai(\d+)',r))]
    slug = 'defence-ai'+str(max(numbers)+1)
    assert OWNER+'/'+slug not in refs
    inputs = sorted({spec['kernel_input']} | {g['kernel_ref'] for g in gates.values()})
    for ref in inputs:
        slug0 = ref.split('/')[1]
        m = get(API+'/kernels/pull?'+query(slug0),credential)['metadata']
        status = get(API+'/kernels/status?'+query(slug0),credential)
        assert m['currentVersionNumber'] == 1 and status['status']=='complete'
        assert m['isPrivate'] and m['dockerImage']==spec['docker_image']
        assert all(m[k] is False for k in ('enableGpu','enableTpu','enableInternet'))
        save(out/(slug0+'-metadata.json'),m); save(out/(slug0+'-status.json'),status)
    dataset, = [d for d in listing('datasets',credential,out) if d['ref']==spec['dataset_input']]
    assert dataset['isPrivate'] and dataset['currentVersionNumber']==1
    ready = get(API+'/datasets/status/'+spec['dataset_input'],credential)
    assert (ready if isinstance(ready,str) else ready.get('status'))=='ready'
    save(out/'dataset-metadata.json',dataset);save(out/'dataset-status.json',ready)
    execution = dict(job=n,slug=slug,version=1,checked_at=stamp(),campaign_sha256=sha(SOURCE/'campaign.json'),
        notebook_sha256=sha(ROOT/job['notebook']),kernel_inputs=inputs,source_commit=subprocess.check_output(
        ['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),reported_cpu_parallel_capacity=5,parallel_jobs=1,
        authorized_scope='remaining fixed Phase1 only; no behavior/performance experiments')
    save(dest/'execution.json',execution)
    subprocess.run(['git','add','--',str((dest/'execution.json').relative_to(ROOT))],cwd=ROOT,check=True)
    subprocess.run(['git','commit','-m',f'experiment: pin diagnostic job {n:02d} before one POST'],cwd=ROOT,check=True)


def push(n):
    spec,job,_ = pins(n); dest = HERE/f'job{n:02d}'; execution = read(dest/'execution.json')
    committed([dest/'execution.json'])
    assert not (dest/'post_once.lock').exists(), '受理不明でも再POSTを禁止'
    assert execution['notebook_sha256']==sha(ROOT/job['notebook']) and execution['campaign_sha256']==sha(SOURCE/'campaign.json')
    assert time.time()+3900 < phase_deadline()
    request = dict(id=0,slug=OWNER+'/'+execution['slug'],newTitle=execution['slug'],text=json.dumps(read(ROOT/job['notebook']),ensure_ascii=False),
        language='python',kernelType='notebook',isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,
        datasetDataSources=[spec['dataset_input']],kernelDataSources=execution['kernel_inputs'],competitionDataSources=[],modelDataSources=[],
        sessionTimeoutSeconds=14400,dockerImage=spec['docker_image'],dockerImagePinningType='original')
    save(dest/'request.json',request); payload=json.dumps(request,ensure_ascii=False).encode()
    with (dest/'post_once.lock').open('x') as f:f.write(stamp()+'\n')
    save(dest/'post.json',dict(status='acceptance_unknown',at=stamp(),request_sha256=hashlib.sha256(payload).hexdigest()))
    call=urllib.request.Request(API+'/kernels/push',data=payload,method='POST',headers={'Authorization':'Bearer '+token(),'Content-Type':'application/json'})
    with urllib.request.urlopen(call,timeout=120) as r: answer=json.loads(r.read())
    save(dest/'response.json',answer)
    assert not answer.get('error') and answer['versionNumber']==1
    assert not any(answer.get(k) for k in ('invalidDatasetSources','invalidKernelSources','invalidCompetitionSources','invalidModelSources'))
    save(dest/'accepted.json',dict(kernel_id=answer['kernelId'],version=1,url=answer['url'],observed_at=stamp()))


def current(n):
    spec,job,_ = pins(n); dest=HERE/f'job{n:02d}'; execution=read(dest/'execution.json'); credential=token()
    pulled=get(API+'/kernels/pull?'+query(execution['slug']),credential); m=pulled['metadata']
    assert m['currentVersionNumber']==1 and m['isPrivate'] and m['dockerImage']==spec['docker_image']
    assert m['language']=='python' and m['kernelType']=='notebook'
    assert all(m[k] is False for k in ('enableGpu','enableTpu','enableInternet'))
    assert set(m['kernelDataSources'])==set(execution['kernel_inputs']) and len(m['kernelDataSources'])==len(execution['kernel_inputs'])
    assert m['datasetDataSources']==[spec['dataset_input']] and not m['competitionDataSources'] and not m['modelDataSources']
    assert codes(json.loads(pulled['blob']['source']))==codes(read(ROOT/job['notebook']))
    if (dest/'accepted.json').exists():assert m['id']==read(dest/'accepted.json')['kernel_id']
    status=get(API+'/kernels/status?'+query(execution['slug']),credential)
    save(dest/'latest-metadata.json',m);save(dest/'latest-status.json',dict(checked_at=stamp(),**status))
    print(json.dumps(dict(job=n,slug=execution['slug'],kernel_id=m['id'],status=status['status'])),flush=True)
    return status['status']


def audit(n):
    # pilotの別stdlib正規化実装を使用。モデル/幾何/nativeの再実行はしない。
    module_spec=importlib.util.spec_from_file_location('independent_audit',COLD/'audit.py')
    independent=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(independent)
    spec,job,_=pins(n); archive=SOURCE/f'job{n:02d}/recovered'
    inventory=read(archive/'inventory.json')
    actual={str(p.relative_to(archive)) for p in archive.rglob('*') if p.is_file() and p.name!='inventory.json'}
    assert actual==set(inventory)
    for name,r in inventory.items():
        p=archive/name;assert not p.is_symlink() and p.resolve().is_relative_to(archive.resolve())
        assert p.stat().st_size==r['bytes'] and sha(p)==r['sha256']
    root,=(archive/'files').glob(job['run_prefix']+'*')
    receipts=read(root/'phase1_receipt.json');pairs=[];max_time=0.;max_rss=0
    for i in range(0,len(job['cards']),2):
        paths=[root/'matches'/(c['phase']+'_'+c['pair_id']+'_'+c['variant']) for c in job['cards'][i:i+2]]
        previous=read(root/f'pair_{i//2+1}.json');counts={}
        assert previous['status']=='passed' and previous['exact'] and previous['float_tolerance']==0
        for name in ('common.jsonl.gz','trace.jsonl.gz','truth_events.jsonl.gz'):
            norms=[independent.normalizer(read(p/'track_ids_final.json')) for p in paths];count=0
            for a,b in itertools.zip_longest(*(rows(p/name) for p in paths)):
                assert a is not None and b is not None
                assert independent.canonical(norms[0](a))==independent.canonical(norms[1](b)),(n,i,name,count)
                count+=1
            counts[name]=count
        assert counts==previous['compared_rows']
        for p in paths:
            m=read(p/'metrics.json');assert m['completed'] and m['failure'] is None and m['shadow_only']
            max_rss=max(max_rss,m['peak_rss_bytes'])
            for key in ('team_action_seconds','conservative_team_seconds'):
                for ts in m[key].values():
                    assert ts and all(0<=t<3 for t in ts);max_time=max(max_time,*ts)
        for r in rows(paths[1]/'decisions.jsonl.gz'):assert r['original_action']==r['applied_action']
        pairs.append(dict(compared_rows=counts,shadows=previous['shadows']))
    assert 0<max_rss<7.5*1024**3
    result=dict(status='independently_verified',job=n,pairs=pairs,receipt=receipts,max_seconds=max_time,peak_rss_bytes=max_rss,
        archive_files=len(inventory),archive_bytes=sum(r['bytes'] for r in inventory.values()),archive_inventory_sha256=sha(archive/'inventory.json'),
        local_native_execution=False,cpp_internal_rng_captured=False,performance_samples_added=0)
    save(HERE/f'job{n:02d}/independent_audit.json',result)
    return result


def recover_job(n,status):
    spec,job,_=pins(n);dest=HERE/f'job{n:02d}';execution=read(dest/'execution.json');archive=SOURCE/f'job{n:02d}/recovered'
    fetch(job,spec,execution['slug'],archive)
    if status!='complete':
        save(dest/'failure.json',dict(status='failed_raw_outputs_recovered',job=n,kernel=execution['slug'],subsequent_jobs_stopped=True))
        raise RuntimeError(f'job{n:02d} failed; all raw outputs recovered; no subsequent jobs')
    report=verify_api(archive,job,spec,execution['slug']);save(SOURCE/f'job{n:02d}/recovery_report.json',report)
    result=audit(n);save(dest/'recovery_result.json',report)
    print('RECOVERED',n,json.dumps(dict(max_seconds=result['max_seconds'],files=result['archive_files'])),flush=True)


def main():
    socket.setdefaulttimeout(45)
    pilot.pins();assert read(COLD/'independent_audit.json')['status']=='cold_pair_independently_verified'
    save(HERE/'monitor_process.json',dict(pid=__import__('os').getpid(),started_at=stamp(),scope='fixed jobs02..08',parallel_jobs=1))
    for n in range(2,9):
        dest=HERE/f'job{n:02d}'
        if (dest/'recovery_result.json').exists():
            audit(n);continue
        prepare(n);preflight(n)
        if not (dest/'post_once.lock').exists():push(n)
        while time.time()<phase_deadline():
            try:status=current(n)
            except (urllib.error.URLError,TimeoutError,ConnectionError) as exc:
                save(HERE/'network_pending.json',dict(job=n,type=type(exc).__name__,at=stamp(),retry='GET only'))
                time.sleep(30);continue
            save(HERE/'monitor_state.json',dict(status=status,job=n,checked_at=stamp(),performance_samples_added=0))
            if status in ('complete','error','cancelAcknowledged'):
                recover_job(n,status);break
            time.sleep(30)
        else:raise TimeoutError('Phase1全体24時間上限。再POSTしない')
    audits=[read(HERE/f'job{n:02d}/independent_audit.json') for n in range(2,9)]
    save(HERE/'complete.json',dict(status='all_remaining_jobs_recovered_and_independently_verified',finished_at=stamp(),jobs=list(range(2,9)),
        verified_cold_prefix=12,verified_full_matches=20,performance_samples_added=0,
        max_seconds=max([read(COLD/'independent_audit.json')['timing_seconds']['reference']['conservative_team_seconds']]+[a['max_seconds'] for a in audits]),
        peak_rss_bytes=max(a['peak_rss_bytes'] for a in audits),behavior_or_performance_experiments_started=0))
    save(HERE/'monitor_state.json',dict(status='finished_all_recovery',at=stamp(),running_jobs=0))
    print('ALL REMAINING PHASE1 JOBS VERIFIED',flush=True)


if __name__=='__main__':
    try:main()
    except BaseException as exc:
        reason=str(exc).replace(token() or 'NEVER_CREDENTIAL','[REDACTED]')
        reason=re.sub(r'https?://\S+','[URL]',reason)
        save(HERE/'monitor_failure.json',dict(type=type(exc).__name__,reason=reason,at=stamp(),subsequent_jobs_stopped=True))
        print('STOPPED:',type(exc).__name__,reason,flush=True)
        raise SystemExit(1)
