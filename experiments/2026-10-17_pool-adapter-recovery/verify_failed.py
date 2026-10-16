"""260の失敗原本と最新保存版をstdlib/GETだけで照合。再POSTやnative実行なし。"""
import ast
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys
import urllib.parse

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OLD = ROOT / 'experiments/2026-10-16_pool-runtime'
sys.path.insert(0, str(ROOT / 'kaggle_nb'))
from fetch_kernel import API, fetch_files, get, token


def read(path):
    return json.loads(path.read_text())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, sort_keys=True) + '\n')


def codes(nb):
    return [ast.dump(ast.parse(''.join(c['source']))) for c in nb['cells'] if c['cell_type'] == 'code']


def main():
    archive = OLD / 'job01/recovered'
    inventory = read(archive / 'inventory.json')
    files = {str(p.relative_to(archive)): p for p in archive.rglob('*') if p.is_file() and p.name != 'inventory.json'}
    assert set(files) == set(inventory)
    for name, path in files.items():
        assert path.stat().st_size == inventory[name]['bytes'] and digest(path) == inventory[name]['sha256']
    credential = token()
    query = urllib.parse.urlencode(dict(user_name='masahirotatsuta', kernel_slug='defence-ai260'))
    pull = get(API + '/kernels/pull?' + query, credential)
    status = get(API + '/kernels/status?' + query, credential)
    output, log = fetch_files('masahirotatsuta', 'defence-ai260', credential)
    names = [p.get('fileName') or p.get('fileNameNullable') for p in output]
    meta = pull['metadata']
    spec = read(OLD / 'campaign.json')
    assert meta['id'] == 139048325 and meta['currentVersionNumber'] == 1 and meta['isPrivate']
    assert all(meta[k] is False for k in ('enableGpu', 'enableTpu', 'enableInternet'))
    assert meta['dockerImage'] == spec['docker_image']
    assert meta['kernelDataSources'] == [spec['kernel_input']] and meta['datasetDataSources'] == [spec['dataset_input']]
    local = read(ROOT / spec['jobs'][0]['notebook'])
    saved = json.loads(pull['blob']['source'])
    assert len(codes(local)) == 4 and codes(saved) == codes(local) == codes(read(archive / 'notebook.ipynb'))
    assert 'kernelspec' not in local['metadata'] and 'kernelspec' not in saved['metadata']
    assert status['status'] == read(archive / 'status.json')['status'] == 'error' and not names
    assert json.loads(log) == read(archive / 'kernel-log.json')
    text = ''.join(e.get('data', '') for e in json.loads(log))
    assert 'No kernel name found in notebook and no override provided.' in text
    save(HERE / 'latest-metadata.json', meta)
    save(HERE / 'latest-status.json', status)
    save(HERE / 'latest-output-list.json', names)
    report = dict(status='failed_originals_and_latest_api_verified', checked_at=datetime.now(timezone.utc).isoformat(),
                  kernel_ref=meta['ref'], kernel_id=meta['id'], version=1,
                  original_files=len(files) + 1, original_bytes=sum(p.stat().st_size for p in archive.rglob('*') if p.is_file()),
                  inventory_sha256=digest(archive / 'inventory.json'), output_files=0,
                  actual_four_cells_equal=True, CPU_private_offline_image_inputs_equal=True,
                  cause='Notebook metadata.kernelspec missing; papermill stopped before cell 1',
                  native_matches_started=0, native_matches_verified=0, performance_samples_added=0,
                  later_job_posted=(OLD / 'job02/post_once.lock').exists())
    assert not report['later_job_posted']
    save(HERE / 'failure_verification.json', report)
    print(json.dumps(report, ensure_ascii=False))


if __name__ == '__main__':
    main()
