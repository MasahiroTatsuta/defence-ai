"""CPU Source保存版の全回収・独立GET・Source全SHAを検査する。"""
import hashlib,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];sys.path.insert(0,str(ROOT))
from kaggle_nb.shared_source import verify_bundle

def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def verify(archive,spec,reference,api_get):
 root=Path(archive).resolve();inventory=read(root/'inventory.json')
 if not inventory:raise ValueError('empty inventory')
 actual={str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and p!=root/'inventory.json'}
 if actual!=set(inventory):raise ValueError('incomplete API inventory')
 for name,pin in inventory.items():
  rel=Path(name);path=(root/rel).resolve()
  if rel.is_absolute() or '..' in rel.parts or not path.is_relative_to(root) or not path.is_file() or path.stat().st_size!=pin['bytes'] or sha(path)!=pin['sha256']:raise ValueError('raw original mismatch')
 rows=read(root/'output-list.json');names=[x.get('fileName') or x.get('fileNameNullable') for x in rows]
 if len(names)!=len(set(names)) or set(names)!={str(Path(n).relative_to('files')) for n in inventory if Path(n).parts[0]=='files'}:raise ValueError('output list incomplete')
 metadata=read(root/'metadata.json');status=read(root/'status.json')['status'];cells=read(root/'notebook.ipynb')['cells']
 def check(meta,st):
  if (st!='complete' or meta.get('ref')!=spec['kernel_ref'] or meta.get('currentVersionNumber')!=spec['version'] or meta.get('isPrivate') is not True or meta.get('enableGpu') is not False or meta.get('enableInternet') is not False or meta.get('enableTpu') is not False or meta.get('dockerImage')!=spec['docker_image'] or meta.get('kernelDataSources')!=spec.get('kernel_inputs',[]) or meta.get('datasetDataSources')!=[]):raise ValueError('source kernel settings mismatch')
 check(metadata,status)
 live=api_get(spec['kernel_ref']);check(live['metadata'],live['status'])
 if len(cells)!=4 or any(c.get('cell_type')!='code' for c in cells):raise ValueError('source saved cells differ')
 hashes=[hashlib.sha256(''.join(c['source']).encode()).hexdigest() for c in cells]
 if hashes!=spec['cell_sha256']:raise ValueError('source notebook hash mismatch')
 refs=list((root/'files').rglob('source_input_reference.json'));zips=list((root/'files').rglob(spec['archive_name']))
 if len(refs)!=1 or len(zips)!=1 or read(refs[0])!=reference:raise ValueError('source reference missing or changed')
 verify_bundle(zips[0],reference)
 return {'status':'all_source_api_outputs_verified','source_archive_sha256':reference['archive']['sha256'],'kernel_ref':spec['kernel_ref'],'version':spec['version'],'inventory_sha256':sha(root/'inventory.json'),'source_reference_sha256':sha(refs[0]),'performance_samples_added':0,'main_release':False}
