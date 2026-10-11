"""新版Private Dataset/固定image CPU Notebookの開始とGET回収。資格情報を保存しない。"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import socket
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
MIGRATION = ROOT / 'experiments/2026-10-12_simulator-v1.1.0-migration'
sys.path.insert(0, str(ROOT / 'kaggle_nb'))
from fetch_kernel import API, get, token, fetch_files
OWNER = 'masahirotatsuta'
DATASET = 'asrc-simulator-v110-20261012'
KERNEL = 'defence-ai226'
NOTEBOOK = ROOT / 'kaggle_nb/notebooks/simulator_v110_cpu_smoke.ipynb'
VENV = '/tmp/defence_submission_venv310/bin/python'


def read(p): return json.loads(Path(p).read_text())
def save(p, value):
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')
def sha(p):
    digest = hashlib.sha256()
    with Path(p).open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''): digest.update(block)
    return digest.hexdigest()
def stamp(): return datetime.now(timezone.utc).isoformat()
def spec(): return read(MIGRATION / 'build_manifest.json')
def query(slug): return urllib.parse.urlencode(dict(user_name=OWNER, kernel_slug=slug))
def codes(nb):
    return [hashlib.sha256((''.join(c['source']) if isinstance(c['source'], list) else c['source']).encode()).hexdigest()
            for c in nb['cells'] if c['cell_type'] == 'code']


def owned(kind, tok):
    rows = []
    for page in range(1, 21):
        params = dict(group='profile', user=OWNER, page=page, pageSize=100) if kind == 'kernels' else dict(group='my', page=page)
        result = get(API + '/' + kind + '/list?' + urllib.parse.urlencode(params), tok)
        assert isinstance(result, list)
        save(HERE / 'preflight' / f'{kind}-page{page}.json', result)
        if not result: return rows
        rows.extend(result)
    raise RuntimeError('owned listing incomplete')


def once(name, payload, tok):
    dest = HERE / name
    dest.mkdir(exist_ok=True)
    with (dest / 'post_once.lock').open('x') as lock: lock.write(stamp() + '\n')
    data = json.dumps(payload, ensure_ascii=False).encode()
    save(dest / 'post.json', dict(status='acceptance_unknown', started_at=stamp(), request_sha256=hashlib.sha256(data).hexdigest()))
    endpoint = '/blobs/upload' if name == 'upload' else '/datasets/create/new' if name == 'dataset' else '/kernels/push'
    request = urllib.request.Request(API + endpoint, data=data, method='POST',
        headers={'Authorization': 'Bearer ' + tok, 'Content-Type': 'application/json'})
    with urllib.request.urlopen(request, timeout=120) as response: result = json.loads(response.read())
    # Upload response contains a signed URL/blob token: keep only in memory.
    if name != 'upload': save(dest / 'response.json', result)
    save(dest / 'post.json', dict(status='response_received', observed_at=stamp(), request_sha256=hashlib.sha256(data).hexdigest()))
    return result


def require_saved():
    assert sha(NOTEBOOK) == spec()['notebook_sha256']
    paths = [HERE / 'remote.py', HERE / 'verify_recovery.py', HERE / 'watch.py', NOTEBOOK,
             MIGRATION / 'build_manifest.json', MIGRATION / 'local_fixture_verification.json']
    assert read(MIGRATION / 'local_fixture_verification.json')['status'] == 'local_fixture_passed_only'
    for path in paths:
        name = str(path.relative_to(ROOT))
        subprocess.run(['git', 'ls-files', '--error-unmatch', name], check=True, stdout=subprocess.DEVNULL)
        subprocess.run(['git', 'diff', '--exit-code', 'HEAD', '--', name], check=True, stdout=subprocess.DEVNULL)


def create_dataset(tok):
    require_saved()
    assert OWNER + '/' + DATASET not in {r['ref'] for r in owned('datasets', tok)}, 'never overwrite an existing Dataset'
    p = ROOT / spec()['kaggle_input_zip']['path']
    assert sha(p) == spec()['kaggle_input_zip']['sha256'] and p.stat().st_size == spec()['kaggle_input_zip']['bytes']
    metadata = dict(title='ASRC simulator v1.1.0 private CPU input', slug=DATASET, ownerSlug=OWNER,
                    licenseName='other', isPrivate=True, convertToCsv=False,
                    description='Organizer v1.1.0 Linux wheels for private competition testing. Original distribution terms apply.', categoryIds=[])
    save(HERE / 'dataset' / 'metadata-request.json', metadata)
    uploaded = once('upload', dict(type='dataset', name=p.name, contentLength=p.stat().st_size,
                                   lastModifiedEpochSeconds=int(p.stat().st_mtime), contentType='application/zip'), tok)
    url = uploaded['createUrl']
    parsed = urllib.parse.urlparse(url)
    assert parsed.scheme == 'https' and (parsed.hostname.endswith('.googleapis.com') or parsed.hostname.endswith('.googleusercontent.com'))
    data = p.read_bytes()
    request = urllib.request.Request(url, data=data, method='PUT', headers={'Content-Type': 'application/zip', 'Content-Length': str(len(data))})
    with urllib.request.urlopen(request, timeout=180) as response:
        assert response.status in (200, 201); response.read()
    save(HERE / 'upload' / 'completed.json', dict(status='uploaded', bytes=len(data), sha256=sha(p), observed_at=stamp()))
    result = once('dataset', dict(metadata, files=[{'token': uploaded['token']}]), tok)
    assert not result.get('error'), 'Dataset creation response reported an error'
    save(HERE / 'dataset' / 'created.json', dict(status='created_pending_ready', ref=OWNER+'/'+DATASET, version=1, observed_at=stamp()))
    print('新版Private Dataset作成要求:', OWNER+'/'+DATASET, flush=True)


def dataset_check(tok, download=False):
    status = get(API + '/datasets/status/' + OWNER + '/' + DATASET, tok)
    save(HERE / 'dataset' / 'status.json', status)
    entries = [r for r in owned('datasets', tok) if r['ref'] == OWNER+'/'+DATASET]
    assert len(entries) == 1 and entries[0]['isPrivate'] and entries[0]['currentVersionNumber'] == 1
    save(HERE / 'dataset' / 'metadata.json', entries[0])
    ready = status if isinstance(status, str) else status.get('status')
    assert ready == 'ready', 'Dataset is not ready'
    files = get(API + '/datasets/list/' + OWNER + '/' + DATASET + '?datasetVersionNumber=1', tok)
    save(HERE / 'dataset' / 'files.json', files)
    if download:
        dest = ROOT / 'zip_data/simulator_v110_kaggle_roundtrip.zip'
        req = urllib.request.Request(API + '/datasets/download/' + OWNER + '/' + DATASET + '?datasetVersionNumber=1', headers={'Authorization': 'Bearer '+tok})
        with urllib.request.urlopen(req, timeout=120) as response, dest.open('wb') as out:
            while True:
                block = response.read(1024*1024)
                if not block: break
                out.write(block)
        expected = {'dist/linux/'+n: h for n, h in spec()['distribution']['wheels'].items()}
        expected['dist/linux/requirements.txt'] = spec()['distribution']['requirements_sha256']
        expected['distribution_manifest.json'] = sha(ROOT / 'kaggle_nb/distributions/v1.1.0.json')
        with zipfile.ZipFile(dest) as archive:
            names = [e.filename for e in archive.infolist() if not e.is_dir()]
            assert set(names) == set(expected) and len(names) == len(expected), names
            for name, digest in expected.items(): assert hashlib.sha256(archive.read(name)).hexdigest() == digest, name
        save(HERE / 'dataset' / 'roundtrip.json', dict(status='all_11_files_sha_verified', ref=OWNER+'/'+DATASET, version=1,
            isPrivate=True, files=expected, download_archive_sha256=sha(dest), observed_at=stamp()))
    else:
        verified = read(HERE / 'dataset' / 'roundtrip.json')
        assert verified['status'] == 'all_11_files_sha_verified' and verified['version'] == 1
    return entries[0]


def settings(meta):
    assert meta['isPrivate'] and not any(meta[k] for k in ('enableGpu', 'enableTpu', 'enableInternet'))
    assert meta['language'] == 'python' and meta['kernelType'] == 'notebook'
    assert meta['kernelDataSources'] == [OWNER+'/defence-ai4']
    assert meta['datasetDataSources'] == [OWNER+'/'+DATASET]
    assert not meta['competitionDataSources'] and not meta['modelDataSources']
    assert meta['currentVersionNumber'] == 1 and meta['dockerImage'] == spec()['docker_image']


def launch(tok):
    require_saved(); dataset_check(tok)
    assert OWNER+'/'+KERNEL not in {r['ref'] for r in owned('kernels', tok)}, 'never overwrite an existing Notebook'
    old = get(API+'/kernels/pull?'+query('defence-ai4'), tok)['metadata']
    status = get(API+'/kernels/status?'+query('defence-ai4'), tok)
    save(HERE/'launch/old-input-metadata.json', old); save(HERE/'launch/old-input-status.json', status)
    assert old['currentVersionNumber'] == 2 and status['status'] == 'complete' and old['dockerImage'] == spec()['docker_image']
    nb = read(NOTEBOOK)
    for cell in nb['cells']:
        if isinstance(cell['source'], list): cell['source'] = ''.join(cell['source'])
    request = dict(id=0, slug=OWNER+'/'+KERNEL, newTitle=KERNEL, text=json.dumps(nb, ensure_ascii=False), language='python',
        kernelType='notebook', isPrivate=True, enableGpu=False, enableTpu=False, enableInternet=False,
        datasetDataSources=[OWNER+'/'+DATASET], kernelDataSources=[OWNER+'/defence-ai4'], competitionDataSources=[], modelDataSources=[],
        sessionTimeoutSeconds=10800, dockerImage=spec()['docker_image'], dockerImagePinningType='original')
    save(HERE/'launch/request.json', request)
    result = once('launch', request, tok)
    assert not result.get('error') and not any(result.get(k) for k in ('invalidDatasetSources', 'invalidKernelSources', 'invalidCompetitionSources', 'invalidModelSources'))
    assert result['versionNumber'] == 1
    save(HERE/'launch/accepted.json', dict(kernel_id=result['kernelId'], version=1, url=result['url'], observed_at=stamp()))
    current(tok)
    print('新版CPU7診断戦を開始:', result['url'], '版1', flush=True)


def current(tok):
    pulled = get(API+'/kernels/pull?'+query(KERNEL), tok)
    settings(pulled['metadata'])
    accepted = read(HERE/'launch/accepted.json')
    assert pulled['metadata']['id'] == accepted['kernel_id']
    assert codes(json.loads(pulled['blob']['source'])) == codes(read(NOTEBOOK))
    status = get(API+'/kernels/status?'+query(KERNEL), tok)
    save(HERE/'launch/latest-metadata.json', pulled['metadata']); save(HERE/'launch/latest-status.json', dict(observed_at=stamp(), **status))
    (HERE/'launch/saved-notebook.ipynb').write_text(pulled['blob']['source'])
    return status, pulled


def archive(tok):
    status, pulled = current(tok)
    assert status['status'] in ('complete', 'error', 'cancelAcknowledged')
    dest = HERE/'recovered'; dest.mkdir(exist_ok=True)
    files, log = fetch_files(OWNER, KERNEL, tok)
    selected = [r for r in files if (r.get('fileName') or r.get('fileNameNullable') or '').startswith('v110_cpu_smoke_') and '/__pycache__/' not in (r.get('fileName') or r.get('fileNameNullable') or '')]
    names = [r.get('fileName') or r['fileNameNullable'] for r in selected]
    assert len(names) == len(set(names)) and all(not n.startswith('/') and '..' not in n.split('/') for n in names)
    entries = json.loads(log or '[]')
    evidence = {'metadata.json': pulled['metadata'], 'status.json': status,
        'output-index.json': [{k: v for k, v in r.items() if 'url' not in k.lower()} for r in selected]}
    for name, value in evidence.items():
        if (dest/name).exists(): assert read(dest/name) == value
        else: save(dest/name, value)
    texts = {'notebook.ipynb': pulled['blob']['source'], 'kernel-log.json': log or '[]', 'kernel-log.txt': ''.join(e.get('data','') for e in entries)}
    for name, value in texts.items():
        if (dest/name).exists(): assert (dest/name).read_text() == value
        else: (dest/name).write_text(value)
    for i, row in enumerate(selected, 1):
        name = row.get('fileName') or row['fileNameNullable']; p = dest/'files'/name; p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists():
            temp = p.with_name(p.name+'.downloading')
            with urllib.request.urlopen(row.get('url') or row['urlNullable'], timeout=120) as response, temp.open('wb') as out:
                while True:
                    block = response.read(1024*1024)
                    if not block: break
                    out.write(block)
            temp.replace(p)
        if i%20 == 0: print('取得', i, '/', len(selected), flush=True)
    inventory = {'files/'+n: dict(bytes=(dest/'files'/n).stat().st_size, sha256=sha(dest/'files'/n)) for n in names}
    inventory.update({'api/'+n: dict(bytes=(dest/n).stat().st_size, sha256=sha(dest/n)) for n in list(evidence)+list(texts)})
    if (dest/'inventory.json').exists(): assert read(dest/'inventory.json') == inventory
    else: save(dest/'inventory.json', inventory)
    assert len({n.split('/')[0] for n in names}) <= 1
    return dest/'files'/names[0].split('/')[0] if names else None


if __name__ == '__main__':
    socket.setdefaulttimeout(30)
    try:
        tok = token()
        action, = sys.argv[1:]
        if action == '--create-dataset': create_dataset(tok)
        elif action == '--verify-dataset': dataset_check(tok, download=True); print('新版Input11ファイルの全SHA照合成功')
        elif action == '--launch': launch(tok)
        elif action == '--status': print(current(tok)[0])
        elif action == '--recover': print(archive(tok))
        else: raise ValueError('unknown action')
    except Exception as exc:
        reason = re.sub(r'https?://\S+', '[URL]', str(exc).replace(token(), '[REDACTED]'))
        save(HERE/'transport-error.json', dict(observed_at=stamp(), type=type(exc).__name__, reason=reason, post_retry=False))
        print('停止:', type(exc).__name__, reason, flush=True)
        raise SystemExit(1)
