"""fetch_kernelで保存版全出力を回収し、ソース/環境/疎通を独立検査する。"""
import ast
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request
from common import HERE, ROOT, OWNER, read, save, sha, verified_tls
from audit import audit, inventory


def codes(nb):
    if nb.get('metadata',{}).get('kernelspec') != dict(display_name='Python 3',language='python',name='python3'):
        raise ValueError('kernelspec differs')
    values = [ast.dump(ast.parse(''.join(c['source']))) for c in nb['cells'] if c['cell_type']=='code']
    if len(values) != 4:
        raise ValueError('four saved cells required')
    return values


def fetch(slug, archive):
    verified_tls()
    sys.path.insert(0, str(ROOT/'kaggle_nb'))
    from fetch_kernel import API, get, token, fetch_files
    credential = token()
    query = urllib.parse.urlencode(dict(user_name=OWNER,kernel_slug=slug))
    pulled, status = get(API+'/kernels/pull?'+query,credential), get(API+'/kernels/status?'+query,credential)
    if status['status'] not in ('complete','error','cancelAcknowledged'):
        raise ValueError('kernel still running')
    files, log = fetch_files(OWNER,slug,credential)
    archive = Path(archive)
    archive.mkdir(parents=True,exist_ok=True)
    texts = {'metadata.json':json.dumps(pulled['metadata'],sort_keys=True,ensure_ascii=False,indent=2)+'\n',
        'status.json':json.dumps(status,sort_keys=True,indent=2)+'\n','notebook.ipynb':pulled['blob']['source'],
        'kernel-log.json':log or '[]',
        'output-list.json':json.dumps([{k:v for k,v in row.items() if 'url' not in k.lower()} for row in files],sort_keys=True,indent=2)+'\n'}
    for name, value in texts.items():
        path = archive/name
        if path.exists() and path.read_text() != value:
            raise ValueError('refuse overwrite of original API snapshot')
        if not path.exists():
            path.write_text(value)
    for item in files:
        name = item.get('fileName') or item['fileNameNullable']
        if Path(name).is_absolute() or '..' in Path(name).parts:
            raise ValueError('unsafe output path')
        path = archive/'files'/name
        path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists():
            continue
        temp = path.with_name(path.name+'.downloading')
        with urllib.request.urlopen(item.get('url') or item['urlNullable'],timeout=120) as response, temp.open('wb') as output:
            for chunk in iter(lambda:response.read(1024*1024),b''):
                output.write(chunk)
        temp.replace(path)
    entries = {str(p.relative_to(archive)):dict(bytes=p.stat().st_size,sha256=sha(p))
               for p in archive.rglob('*') if p.is_file() and p!=archive/'inventory.json'}
    if (archive/'inventory.json').exists() and read(archive/'inventory.json') != entries:
        raise ValueError('refuse change of archived raw inventory')
    save(archive/'inventory.json',entries)
    return len(entries)


def verify(archive, spec):
    archive = Path(archive)
    entries = inventory(archive,'inventory.json',{'inventory.json'})
    listed = {'files/'+(r.get('fileName') or r['fileNameNullable']) for r in read(archive/'output-list.json')}
    if listed != {n for n in entries if n.startswith('files/')}:
        raise ValueError('API file coverage differs')
    meta, status = read(archive/'metadata.json'),read(archive/'status.json')
    if (status['status'] != 'complete' or meta['currentVersionNumber'] != 1 or not meta['isPrivate']
            or meta['dockerImage'] != spec['gpu_image'] or meta['machineShape'] != 'NvidiaTeslaT4'
            or meta['enableGpu'] is not True or meta['enableTpu'] is not False or meta['enableInternet'] is not True
            or set(meta['kernelDataSources']) != set(spec['kernel_inputs']) or meta['datasetDataSources'] != [spec['dataset']]):
        raise ValueError('saved version/GPU/image/Input differs or failed')
    if codes(read(archive/'notebook.ipynb')) != codes(read(ROOT/spec['notebook'])):
        raise ValueError('actual four saved cells differ')
    roots = list((archive/'files').glob(spec['run_prefix']))
    if len(roots) != 1:
        raise ValueError('missing/ambiguous output root')
    root = roots[0]
    if any(not name.startswith('files/'+spec['run_prefix']+'/') for name in listed):
        raise ValueError('unexpected output outside bound runtime')
    if sum(p.stat().st_size for p in root.rglob('*') if p.is_file()) > 1024**3:
        raise ValueError('one-GiB GPU output limit exceeded')
    result = audit(root,spec)
    save(archive.parent/'saved_version_audit.json',dict(result,kaggle_saved_version_metadata_verified=True,
        kernel_ref=meta['ref'],version=1,actual_saved_cells=4,api_inventory_sha256=sha(archive/'inventory.json')))
    return dict(status='api_and_all_files_verified',kernel_ref=meta['ref'],kernel_id=meta['id'],version=1,
        verified_matches=result['verified_matches'],smoke_matches=8,
        matches_per_arm={a:result['arms'][a]['completed_matches'] for a in ('R0','R1')},
        optimizer_updates={a:result['arms'][a]['optimizer_updates'] for a in ('R0','R1')},
        gpu_uuid=result['same_gpu_uuid'],raw_files=len(entries),output_bytes=sum(r['bytes'] for r in entries.values()),
        archive_inventory_sha256=sha(archive/'inventory.json'),audit_sha256=sha(archive.parent/'saved_version_audit.json'),
        run_root=str(root.resolve()),main_training_runs=2,performance_samples_added=0,
        selected_checkpoints={a:result['arms'][a]['checkpoint_sha256'] for a in ('R0','R1')})
