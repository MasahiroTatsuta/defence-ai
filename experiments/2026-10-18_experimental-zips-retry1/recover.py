"""fetch_kernel.pyのGET経由で保存版を回収し、実4セル/環境/全原本SHAを照合。POSTなし。"""
import argparse
import ast
import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request
from pool_data import read,save,sha
from check_output import verify

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]


def codes(nb):
    if nb.get('metadata',{}).get('kernelspec')!=dict(display_name='Python 3',language='python',name='python3') or nb.get('metadata',{}).get('language_info',{}).get('name')!='python':
        raise ValueError('Python kernelspec/language metadata missing or changed')
    return [ast.dump(ast.parse(''.join(c['source']))) for c in nb['cells'] if c['cell_type']=='code']


def verify_api(archive,job,spec,expected_notebook):
    archive=Path(archive);meta=read(archive/'metadata.json');status=read(archive/'status.json')
    if status['status']!='complete' or meta['currentVersionNumber']!=1 or not meta['isPrivate']:
        raise ValueError('not a completed private version1')
    if meta['dockerImage']!=spec['docker_image'] or any(meta[k] is not False for k in ('enableGpu','enableTpu','enableInternet')):
        raise ValueError('CPU/offline/image mismatch')
    if meta['language']!='python' or meta['kernelType']!='notebook': raise ValueError('wrong kernel type')
    if codes(read(archive/'notebook.ipynb'))!=codes(read(expected_notebook)):
        raise ValueError('saved four cells changed')
    expected_refs=set(spec['kernel_inputs'])
    if job['requires']:
        first=read(expected_notebook)['cells'][0]['source']
        gates=ast.literal_eval(ast.parse(first).body[0].value)
        expected_refs|={g['kernel_ref'] for g in gates.values()}
    if set(meta['kernelDataSources'])!=expected_refs or set(meta['datasetDataSources'])!={spec['dataset_input']}:
        raise ValueError('actual Input references mismatch')
    roots=list((archive/'files').glob(job['run_prefix']+'*'))
    if len(roots)!=1: raise ValueError('missing/ambiguous run output')
    root=roots[0];report=verify(root,spec,job);receipt=read(root/'pool_receipt.json')
    if receipt['status']!='native_complete_pending_api_recovery' or receipt['inventory_sha256']!=sha(root/'evidence_inventory.json'):
        raise ValueError('completion receipt mismatch')
    if receipt['verified_matches']!=report['verified_matches']: raise ValueError('receipt count mismatch')
    inventory=read(archive/'inventory.json')
    listed=read(archive/'output-list.json')
    expected_files={'files/'+(r.get('fileName') or r['fileNameNullable']) for r in listed}
    if expected_files!={n for n in inventory if n.startswith('files/')}:raise ValueError('API list and all downloaded files differ')
    actual={str(p.relative_to(archive)) for p in archive.rglob('*') if p.is_file() and p!=archive/'inventory.json'}
    if actual!=set(inventory): raise ValueError('missing/extra downloaded files')
    for name,item in inventory.items():
        p=(archive/name).resolve()
        if not p.is_relative_to(archive.resolve()) or p.stat().st_size!=item['bytes'] or sha(p)!=item['sha256']:
            raise ValueError('download checksum mismatch')
    report.update(status='api_and_all_files_verified',kernel_ref=meta['ref'],kernel_id=meta['id'],version=1,
                  receipt_sha256=sha(root/'pool_receipt.json'),campaign_id=spec['campaign_id'],
                  archive_inventory_sha256=sha(archive/'inventory.json'),run_root=str(root.resolve()),
                  diagnostic_verified_full_matches=receipt['diagnostic_verified_full_matches'],
                  output_bytes=sum(p.stat().st_size for p in root.rglob('*') if p.is_file()))
    return report


def fetch(job,slug,archive):
    sys.path.insert(0,str(ROOT/'kaggle_nb'))
    from fetch_kernel import API,get,token,fetch_files
    credential=token();query=urllib.parse.urlencode(dict(user_name='masahirotatsuta',kernel_slug=slug))
    pulled=get(API+'/kernels/pull?'+query,credential);status=get(API+'/kernels/status?'+query,credential)
    if status['status'] not in ('complete','error','cancelAcknowledged'): raise ValueError('kernel is still running')
    files,log=fetch_files('masahirotatsuta',slug,credential)
    selected=[r for r in files if (r.get('fileName') or r.get('fileNameNullable') or '').startswith(job['run_prefix'])]
    if len(selected)!=len(files): raise ValueError('unexpected output outside diagnostic root; retain and investigate before release')
    archive=Path(archive);archive.mkdir(parents=True,exist_ok=True)
    texts={'metadata.json':json.dumps(pulled['metadata'],sort_keys=True,ensure_ascii=False,indent=2)+'\n',
           'status.json':json.dumps(status,sort_keys=True,ensure_ascii=False,indent=2)+'\n',
           'output-list.json':json.dumps([{k:v for k,v in r.items() if k not in ('url','urlNullable')} for r in files],sort_keys=True,indent=2)+'\n',
           'notebook.ipynb':pulled['blob']['source'],'kernel-log.json':log or '[]'}
    for name,text in texts.items():
        p=archive/name
        if p.exists():
            if p.read_text()!=text: raise ValueError('refuse overwrite of recovered API snapshot')
        else: p.write_text(text)
    for item in selected:
        name=item.get('fileName') or item['fileNameNullable']
        if Path(name).is_absolute() or '..' in Path(name).parts: raise ValueError('unsafe output path')
        p=archive/'files'/name;p.parent.mkdir(parents=True,exist_ok=True)
        if p.exists(): continue
        temporary=p.with_name(p.name+'.downloading')
        with urllib.request.urlopen(item.get('url') or item['urlNullable'],timeout=120) as response,temporary.open('wb') as output:
            for part in iter(lambda:response.read(1024*1024),b''): output.write(part)
        temporary.replace(p)
    inventory={str(p.relative_to(archive)):dict(bytes=p.stat().st_size,sha256=sha(p))
               for p in archive.rglob('*') if p.is_file() and p!=archive/'inventory.json'}
    if (archive/'inventory.json').exists() and read(archive/'inventory.json')!=inventory:
        raise ValueError('refuse change to recovered inventory')
    save(archive/'inventory.json',inventory)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('job',type=int);p.add_argument('--slug',required=True)
    p.add_argument('--verify-only',action='store_true');a=p.parse_args();spec=read(HERE/'campaign.json');job=spec['jobs'][a.job-1]
    archive=HERE/f'job{a.job:02d}/recovered'
    if not a.verify_only: fetch(job,a.slug,archive)
    report=verify_api(archive,job,spec,ROOT/job['notebook'])
    save(archive.parent/'recovery_report.json',report)
    print('原票/API照合合格:',a.job,report['verified_matches'],'試合')
