import json
from pathlib import Path
import sys
import urllib.parse
import urllib.request
from build import ROOT,read,save,sha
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

