"""終端後のKaggle pull/status/output全回収。通信は既存fetch_kernelを使用。"""
import hashlib,json,os,sys,urllib.parse,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT/'kaggle_nb'))
import fetch_kernel
TERMINAL={'complete','error','cancelAcknowledged'}

def digest(path):
 h=hashlib.sha256()
 with path.open('rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()

def immutable(path,data):
 path.parent.mkdir(parents=True,exist_ok=True)
 if path.exists():
  if path.read_bytes()!=data:raise ValueError('refuse overwrite: '+str(path))
  return
 with path.open('xb') as out:out.write(data)

def fetch(owner,slug,dest,cap_bytes,*,get=None,list_files=None,open_url=None,credential=None):
 get=get or fetch_kernel.get;list_files=list_files or fetch_kernel.fetch_files;open_url=open_url or urllib.request.urlopen
 if credential is None:credential=fetch_kernel.token()
 dest=Path(dest);dest.mkdir(parents=True,exist_ok=True)
 query=urllib.parse.urlencode({'userName':owner,'kernelSlug':slug})
 pull=get(fetch_kernel.API+'/kernels/pull?'+query,credential);status=get(fetch_kernel.API+'/kernels/status?'+query,credential)
 if status['status'] not in TERMINAL:raise ValueError('kernel not terminal')
 files,log=list_files(owner,slug,credential);names=[]
 for item in files:
  name=item.get('fileName') or item.get('fileNameNullable');p=Path(name or '')
  if not name or p.is_absolute() or '..' in p.parts or '\\' in name:raise ValueError('unsafe output name')
  names.append(name)
 if len(set(names))!=len(names):raise ValueError('duplicate output names')
 metadata={'metadata.json':json.dumps(pull['metadata'],sort_keys=True,ensure_ascii=False,indent=2)+'\n',
  'status.json':json.dumps(status,sort_keys=True,indent=2)+'\n','notebook.ipynb':pull['blob']['source'],
  'kernel-log.json':log or '[]','output-list.json':json.dumps([{k:v for k,v in x.items() if 'url' not in k.lower()} for x in files],sort_keys=True,indent=2)+'\n'}
 for name,value in metadata.items():immutable(dest/name,value.encode())
 current=sum(p.stat().st_size for p in dest.rglob('*') if p.is_file() and p.name!='inventory.json')
 if current>cap_bytes:raise ValueError('raw output cap exceeded')
 for item,name in zip(files,names):
  path=dest/'files'/name;path.parent.mkdir(parents=True,exist_ok=True)
  if not path.resolve().is_relative_to(dest.resolve()):raise ValueError('output path escapes destination')
  if path.exists():continue
  tmp=path.with_name(path.name+'.downloading')
  with open_url(item.get('url') or item['urlNullable'],timeout=120) as response,tmp.open('xb') as out:
   for chunk in iter(lambda:response.read(1024*1024),b''):
    current+=len(chunk)
    if current>cap_bytes:raise ValueError('raw output cap exceeded')
    out.write(chunk)
  tmp.replace(path)
 inventory={str(p.relative_to(dest)):{'bytes':p.stat().st_size,'sha256':digest(p)} for p in dest.rglob('*') if p.is_file() and p!=dest/'inventory.json'}
 if any(n.endswith('.downloading') for n in inventory):raise ValueError('unfinished download remains')
 immutable(dest/'inventory.json',(json.dumps(inventory,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode())
 return {'status':'all_api_files_recovered','remote_status':status['status'],'file_count':len(files),'inventory_sha256':digest(dest/'inventory.json'),'performance_samples_added':0}

if __name__=='__main__':raise RuntimeError('Use via approved monitoring controller; standalone network operation disabled')
