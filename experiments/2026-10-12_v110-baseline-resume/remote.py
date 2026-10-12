"""Private・CPU・offlineの新保存版を一度だけ開始。回収はGETのみ。"""
import re
import socket
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from common import *

sys.path.insert(0, str(ROOT / 'kaggle_nb'))
from fetch_kernel import API, get, token, fetch_files


def query(slug):
    return urllib.parse.urlencode(dict(user_name=OWNER, kernel_slug=slug))


def safe_error(exc):
    return re.sub(r'https?://\S+', '[URL]', str(exc).replace(token(), '[REDACTED]'))


def require_saved():
    campaign = plan()
    verified = read(HERE / 'verification.json')
    assert verified['status'] == 'local_checks_passed' and verified['campaign_id'] == campaign['campaign_id']
    paths = [*HERE.glob('*.py'), HERE / 'campaign.json', HERE / 'build_manifest.json', HERE / 'verification.json', HERE / 'plan.md']
    paths += [ROOT / job['notebook'] for job in campaign['jobs']]
    paths.append(MIGRATION / 'check_result.py')
    paths += [HERE/'reuse_proof.json', ROOT/'experiments/2026-10-12_v110-static-mask-recovery/verification.json']
    for path in paths:
        rel = str(path.relative_to(ROOT))
        subprocess.run(['git', 'ls-files', '--error-unmatch', rel], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
        subprocess.run(['git', 'diff', '--exit-code', 'HEAD', '--', rel], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    for name, digest in verified['implementation_sha256'].items():
        assert sha(HERE / name) == digest, name
    assert sha(HERE / 'campaign.json') == read(HERE / 'build_manifest.json')['campaign_sha256']
    assert sha(FROZEN / 'bundle_manifest.json') == campaign['bundle_manifest_sha256']
    assert sha(ROOT / 'experiments/2026-10-12_simulator-v110-smoke-recovery/verification.json') == campaign['frozen_inputs_proof_sha256']
    assert sha(HERE/'reuse_proof.json') == campaign['reuse_proof_sha256']
    assert sha(ROOT/'experiments/2026-10-12_v110-static-mask-recovery/verification.json') == campaign['shortening_proof_sha256']
    speed = read(ROOT/'experiments/2026-10-12_v110-static-mask/campaign.json')
    for name, digest in campaign['variants_sha256'].items():
        assert digest == speed['variants_sha256'][name] == sha(HERE/name), name


def settings(metadata, job):
    campaign = plan()
    assert metadata['language'] == 'python' and metadata['kernelType'] == 'notebook'
    assert metadata['isPrivate'] and not any(metadata[k] for k in ('enableGpu', 'enableTpu', 'enableInternet'))
    assert metadata['kernelDataSources'] == [campaign['kernel_input']]
    assert metadata['datasetDataSources'] == [campaign['dataset_input']]
    assert not metadata['competitionDataSources'] and not metadata['modelDataSources']
    assert metadata['currentVersionNumber'] == job['version'] == 1
    assert metadata['dockerImage'] == campaign['docker_image']


def listing(kind, tok, destination):
    rows = []
    for page in range(1, 21):
        options = dict(group='profile', user=OWNER, page=page, pageSize=100) if kind == 'kernels' else dict(group='my', page=page)
        chunk = get(API + '/' + kind + '/list?' + urllib.parse.urlencode(options), tok)
        assert isinstance(chunk, list)
        save(destination / f'{kind}-page{page}.json', chunk)
        if not chunk:
            return rows
        rows.extend(chunk)
    raise RuntimeError('自己所有一覧が未完了です')


def preflight(job, tok):
    campaign = plan()
    dest = directory(job) / 'launch'
    dest.mkdir(parents=True, exist_ok=True)
    assert OWNER + '/' + job['slug'] not in {r['ref'] for r in listing('kernels', tok, dest)}
    metadata = get(API + '/kernels/pull?' + query('defence-ai226'), tok)['metadata']
    status = get(API + '/kernels/status?' + query('defence-ai226'), tok)
    save(dest / 'input-metadata.json', metadata); save(dest / 'input-status.json', status)
    assert metadata['id'] == 138205902 and metadata['currentVersionNumber'] == campaign['kernel_input_version'] == 1
    assert metadata['isPrivate'] and metadata['dockerImage'] == campaign['docker_image'] and status['status'] == 'complete'
    dataset, = [r for r in listing('datasets', tok, dest) if r['ref'] == campaign['dataset_input']]
    assert dataset['isPrivate'] and dataset['currentVersionNumber'] == campaign['dataset_input_version'] == 1
    ready = get(API + '/datasets/status/' + campaign['dataset_input'], tok)
    assert (ready if isinstance(ready, str) else ready.get('status')) == 'ready'
    save(dest / 'dataset-metadata.json', dataset)
    report = dict(status='ready_to_launch', checked_at=stamp(), job=job['job'], input_version=1, dataset_version=1,
        target_absent=True, docker_image=campaign['docker_image'])
    save(dest / 'preflight.json', report)
    return report


def push(job, tok):
    assert not job.get('reused_from'), '再利用版はGET/原票検査のみ。POSTしません'
    require_saved()
    campaign = plan()
    dest = directory(job) / 'launch'
    assert not (dest / 'post_once.lock').exists(), 'POST済みまたは受理不明。同版GETのみで確認してください'
    preflight(job, tok)
    nb = read(ROOT / job['notebook'])
    assert sha(ROOT / job['notebook']) == read(HERE / 'build_manifest.json')['notebooks_sha256'][job['notebook']]
    request = dict(id=0, slug=OWNER + '/' + job['slug'], newTitle=job['slug'], text=json.dumps(nb, ensure_ascii=False),
        language='python', kernelType='notebook', isPrivate=True, enableGpu=False, enableTpu=False, enableInternet=False,
        datasetDataSources=[campaign['dataset_input']], kernelDataSources=[campaign['kernel_input']],
        competitionDataSources=[], modelDataSources=[], sessionTimeoutSeconds=job['timeout_seconds'],
        dockerImage=campaign['docker_image'], dockerImagePinningType='original')
    save(dest / 'request.json', request)
    data = json.dumps(request, ensure_ascii=False).encode()
    with (dest / 'post_once.lock').open('x') as lock:
        lock.write(stamp() + '\n')
    report = dict(status='acceptance_unknown', started_at=stamp(), request_sha256=hashlib.sha256(data).hexdigest())
    save(dest / 'post.json', report)
    call = urllib.request.Request(API + '/kernels/push', data=data, method='POST',
        headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(call, timeout=120) as response:
        result = json.loads(response.read())
    save(dest / 'response.json', result)
    assert not result.get('error') and not any(result.get(k) for k in ('invalidDatasetSources', 'invalidKernelSources', 'invalidCompetitionSources', 'invalidModelSources'))
    assert result['versionNumber'] == 1
    save(dest / 'accepted.json', dict(kernel_id=result['kernelId'], version=1, url=result['url'], observed_at=stamp()))
    status, _ = current(job, tok)
    report.update(status='saved_version_verified', observed_at=stamp(), kernel_id=result['kernelId'], session_status=status['status'])
    save(dest / 'post.json', report)
    print('開始:', job['name'], result['url'], '版1', status['status'], flush=True)


def current(job, tok):
    pulled = get(API + '/kernels/pull?' + query(job['slug']), tok)
    metadata = pulled['metadata']
    settings(metadata, job)
    assert metadata['id'] == read(directory(job) / 'launch/accepted.json')['kernel_id']
    assert code_hashes(json.loads(pulled['blob']['source'])) == code_hashes(read(ROOT / job['notebook']))
    status = get(API + '/kernels/status?' + query(job['slug']), tok)
    save(directory(job) / 'launch/latest-metadata.json', metadata)
    save(directory(job) / 'launch/latest-status.json', dict(observed_at=stamp(), **status))
    return status, pulled


def immutable_text(path, content, metadata=False):
    if path.exists():
        if metadata:
            old, new = read(path), json.loads(content)
            assert {k: v for k, v in old.items() if k != 'lastRunTime'} == {k: v for k, v in new.items() if k != 'lastRunTime'}
        else:
            assert path.read_text() == content, '保存原本が変化しました: ' + path.name
    else:
        temporary = path.with_name(path.name + '.saving')
        temporary.write_text(content); temporary.replace(path)


def archive(job, tok):
    status, pulled = current(job, tok)
    assert status['status'] in ('complete', 'error', 'cancelAcknowledged')
    dest = directory(job) / 'recovered'
    dest.mkdir(parents=True, exist_ok=True)
    files, log = fetch_files(OWNER, job['slug'], tok)
    selected = [row for row in files if (row.get('fileName') or row.get('fileNameNullable') or '').startswith(job['run_prefix'])
                and '/__pycache__/' not in (row.get('fileName') or row.get('fileNameNullable') or '')]
    names = [row.get('fileName') or row['fileNameNullable'] for row in selected]
    assert len(names) == len(set(names)) and all(not n.startswith('/') and '..' not in n.split('/') for n in names)
    assert len({n.split('/')[0] for n in names}) <= 1
    sanitized = [{k: v for k, v in row.items() if 'url' not in k.lower()} for row in selected]
    evidence = {'metadata.json': pulled['metadata'], 'status.json': status, 'output-index.json': sanitized}
    texts = {n: json.dumps(v, ensure_ascii=False, indent=2, allow_nan=False) + '\n' for n, v in evidence.items()}
    texts.update({'notebook.ipynb': pulled['blob']['source'], 'kernel-log.json': log or '[]',
        'kernel-log.txt': ''.join(e.get('data', '') for e in json.loads(log or '[]'))})
    for name, content in texts.items():
        immutable_text(dest / name, content, metadata=name == 'metadata.json')
    if (dest / 'inventory.json').exists():
        from verify_job import verify_inventory
        verify_inventory(dest)
    for index, row in enumerate(selected, 1):
        name = row.get('fileName') or row['fileNameNullable']
        path = dest / 'files' / name
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            temporary = path.with_name(path.name + '.downloading')
            with urllib.request.urlopen(row.get('url') or row['urlNullable'], timeout=120) as response, temporary.open('wb') as out:
                for block in iter(lambda: response.read(1024 * 1024), b''):
                    out.write(block)
            temporary.replace(path)
        if index % 50 == 0:
            print(job['name'], '取得', index, '/', len(selected), flush=True)
    inventory = {'files/' + n: dict(bytes=(dest / 'files' / n).stat().st_size, sha256=sha(dest / 'files' / n)) for n in names}
    inventory.update({'api/' + n: dict(bytes=(dest / n).stat().st_size, sha256=sha(dest / n)) for n in texts})
    if (dest / 'inventory.json').exists():
        assert read(dest / 'inventory.json') == inventory
    else:
        save(dest / 'inventory.json', inventory)
    return dest / 'files' / names[0].split('/')[0] if names else None
