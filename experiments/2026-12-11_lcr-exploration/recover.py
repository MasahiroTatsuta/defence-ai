"""fetch_kernelで保存版全出力を回収し、ソース/環境/疎通を独立検査する。"""
import ast
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request
from common import HERE, ROOT, OWNER, read, save, sha, verified_tls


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
    from transport import API, get, token, fetch_files
    credential = token()
    query = urllib.parse.urlencode(dict(userName=OWNER,kernelSlug=slug))
    pulled, status = get(API+'/kernels/pull?'+query,credential), get(API+'/kernels/status?'+query,credential)
    if status['status'] not in ('complete','error','cancelAcknowledged'):
        raise ValueError('kernel still running')
    files, log = fetch_files(OWNER,slug,credential)
    archive = Path(archive)
    from partial_recovery import preserve
    preserved=preserve(archive)
    execution=read(archive.parent/'execution.json') if (archive.parent/'execution.json').exists() else {}
    job_path=archive.parents[1]/'job.json'
    cap=execution.get('all_raw_cap_bytes')
    if cap is None and job_path.exists():
        job=read(job_path);cap=job['all_raw_lease_bytes']+job.get('failure_extra_bytes',0)
    if cap is None:raise ValueError('raw recovery cap missing')
    if preserved>=cap:raise ValueError('preserved partial downloads exhausted raw cap')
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
    used=preserved+sum(p.stat().st_size for p in archive.rglob('*') if p.is_file())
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
                if used+len(chunk)>cap:raise ValueError('all-original recovery cap exceeded')
                output.write(chunk);used+=len(chunk)
        temp.replace(path)
    entries = {str(p.relative_to(archive)):dict(bytes=p.stat().st_size,sha256=sha(p))
               for p in archive.rglob('*') if p.is_file() and p!=archive/'inventory.json'}
    if (archive/'inventory.json').exists() and read(archive/'inventory.json') != entries:
        raise ValueError('refuse change of archived raw inventory')
    save(archive/'inventory.json',entries)
    return len(entries)
