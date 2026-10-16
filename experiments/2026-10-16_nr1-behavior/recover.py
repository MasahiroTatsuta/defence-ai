"""fetch_kernelのGET経路で全原本を回収し、保存コード/実設定とworker証拠を照合。POSTなし。"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request

from evidence import read, save, sha
from verify_job import recover, safe

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def codes(nb):
    return [hashlib.sha256((''.join(c['source']) if isinstance(c['source'],list) else c['source']).encode()).hexdigest()
            for c in nb['cells'] if c['cell_type']=='code']


def verify_api(archive, job, spec, slug):
    metadata, status = read(archive/'metadata.json'),read(archive/'status.json')
    assert status['status']=='complete'
    assert metadata['currentVersionNumber']==1 and metadata['language']=='python' and metadata['kernelType']=='notebook'
    assert metadata['isPrivate'] and all(metadata[k] is False for k in ('enableGpu','enableTpu','enableInternet'))
    assert metadata['dockerImage']==spec['docker_image']
    assert metadata['datasetDataSources']==[spec['dataset_input']]
    assert not metadata['competitionDataSources'] and not metadata['modelDataSources']
    notebook=read(ROOT/job['notebook'])
    assert codes(notebook)==codes(read(archive/'notebook.ipynb')) and len(codes(notebook))==4
    import ast
    first=notebook['cells'][0]['source']; first=''.join(first) if isinstance(first,list) else first
    gates=ast.literal_eval(ast.parse(first).body[0].value)
    assert set(gates)=={str(n) for n in job['requires']}
    assert set(metadata['kernelDataSources'])=={spec['kernel_input']} | {v['kernel_ref'] for v in spec['binding']['phase1_proofs'].values()} | {v['kernel_ref'] for v in gates.values()}
    roots=list((archive/'files').glob(job['run_prefix']+'*')); assert len(roots)==1
    root=roots[0]
    report=recover(root,spec)
    inventory=read(archive/'inventory.json')
    actual={str(p.relative_to(archive)) for p in archive.rglob('*') if p.is_file() and p.name!='inventory.json'}
    assert set(inventory)==actual
    for name,record in inventory.items():
        p=safe(archive,name); assert p.stat().st_size==record['bytes'] and sha(p)==record['sha256']
    report.update(status='job_complete_api_and_files_verified',campaign_id=spec['campaign_id'],
        kernel_ref='masahirotatsuta/'+slug,version=1,kernel_id=metadata['id'],
        receipt_sha256=sha(root/'phase2_receipt.json'),archive_inventory_sha256=sha(archive/'inventory.json'),
        saved_code_sha256=codes(notebook),cpu_offline_private_image_input_refs_verified=True,
        actual_runtime_and_packages_verified_by_sha=True,
        api_version_and_saved_notebook_checks='passed')
    return report


def fetch(job, spec, slug, archive):
    sys.path.insert(0,str(ROOT/'kaggle_nb'))
    from fetch_kernel import API, get, token, fetch_files
    credential=token()
    query=urllib.parse.urlencode(dict(user_name='masahirotatsuta',kernel_slug=slug))
    pulled=get(API+'/kernels/pull?'+query,credential)
    status=get(API+'/kernels/status?'+query,credential)
    assert status['status'] in ('complete','error','cancelAcknowledged'), '実行中は保存版回収を確定しない'
    files, log=fetch_files('masahirotatsuta',slug,credential)
    selected=[r for r in files if (r.get('fileName') or r.get('fileNameNullable') or '').startswith(job['run_prefix'])]
    names=[r.get('fileName') or r['fileNameNullable'] for r in selected]
    assert names and len(names)==len(set(names))
    archive.mkdir(parents=True,exist_ok=True)
    texts={'metadata.json':json.dumps(pulled['metadata'],ensure_ascii=False,indent=2)+'\n',
        'status.json':json.dumps(status,ensure_ascii=False,indent=2)+'\n','notebook.ipynb':pulled['blob']['source'],
        'output-index.json':json.dumps([{k:v for k,v in r.items() if 'url' not in k.lower()} for r in selected],indent=2)+'\n',
        'kernel-log.json':log or '[]'}
    for name,content in texts.items():
        p=archive/name
        if p.exists(): assert p.read_text()==content, '回収原本の上書きを拒否: '+name
        else: p.write_text(content)
    for row,name in zip(selected,names):
        assert not Path(name).is_absolute() and '..' not in Path(name).parts
        path=archive/'files'/name; path.parent.mkdir(parents=True,exist_ok=True)
        if path.exists(): continue
        # 署名URLやcredentialは保存/表示しない。
        temporary=path.with_name(path.name+'.downloading')
        with urllib.request.urlopen(row.get('url') or row['urlNullable'],timeout=120) as response, temporary.open('wb') as output:
            for block in iter(lambda:response.read(1024*1024),b''): output.write(block)
        temporary.replace(path)
    inventory={str(p.relative_to(archive)):dict(bytes=p.stat().st_size,sha256=sha(p))
        for p in archive.rglob('*') if p.is_file() and p.name!='inventory.json'}
    if (archive/'inventory.json').exists(): assert read(archive/'inventory.json')==inventory
    else: save(archive/'inventory.json',inventory)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--job',type=int,required=True); parser.add_argument('--slug',required=True)
    parser.add_argument('--verify-only',action='store_true'); args=parser.parse_args()
    assert args.slug.startswith('defence-ai') and all(c.isalnum() or c=='-' for c in args.slug)
    spec=read(HERE/'campaign.json'); job=spec['jobs'][args.job-1]
    dest=HERE/f'job{args.job:02d}'; archive=dest/'recovered'
    if not args.verify_only: fetch(job,spec,args.slug,archive)
    report=verify_api(archive,job,spec,args.slug)
    save(dest/'recovery_report.json',report)
    print('回収・保存コード/CPU/offline/原票SHA検査合格:',args.job)
