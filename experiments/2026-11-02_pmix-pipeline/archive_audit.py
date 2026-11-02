"""保存済みAPI原票の厳格な一次監査。これ単体では本学習解放票を発行しない。"""
import hashlib,json
from pathlib import Path


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def audit(archive,spec):
    root=Path(archive).resolve(); inventory=json.loads((root/'inventory.json').read_bytes())
    if not isinstance(inventory,dict) or not inventory:raise ValueError('empty inventory')
    actual={str(p.relative_to(root)) for p in root.rglob('*') if p.is_file() and p!=root/'inventory.json'}
    if actual!=set(inventory):raise ValueError('missing or unlisted files')
    for name,item in inventory.items():
        rel=Path(name)
        if rel.is_absolute() or '..' in rel.parts:raise ValueError('invalid inventory path')
        p=(root/rel).resolve()
        if not p.is_relative_to(root) or not p.is_file():raise ValueError('inventory escapes archive')
        if item['bytes']!=p.stat().st_size or item['sha256']!=sha(p):raise ValueError('inventory digest mismatch')
    outputs=json.loads((root/'output-list.json').read_bytes())
    if not isinstance(outputs,list):raise ValueError('invalid output list')
    names=[x.get('fileName') or x.get('fileNameNullable') for x in outputs]
    if any(not isinstance(n,str) or not n or Path(n).is_absolute() or '..' in Path(n).parts for n in names) or len(names)!=len(set(names)):
        raise ValueError('invalid or duplicate output name')
    saved={str(Path(n).relative_to('files')) for n in inventory if Path(n).parts[0]=='files'}
    if saved!=set(names):raise ValueError('API output list does not match recovered files')
    metadata=json.loads((root/'metadata.json').read_bytes());status=json.loads((root/'status.json').read_bytes())
    nb=json.loads((root/'notebook.ipynb').read_bytes());cells=nb.get('cells',[])
    if status.get('status')!='complete' or metadata.get('ref')!=spec['kernel_ref'] or metadata.get('currentVersionNumber')!=spec['version']:
        raise ValueError('kernel identity or terminal status differs')
    if metadata.get('isPrivate') is not True or metadata.get('enableGpu') is not True or metadata.get('enableTpu') is not False:
        raise ValueError('private GPU settings differ')
    if metadata.get('dockerImage')!=spec['docker_image'] or set(metadata.get('kernelDataSources',[]))!=set(spec['kernel_inputs']):
        raise ValueError('environment/input differs')
    if metadata.get('datasetDataSources')!=spec['dataset_inputs'] or metadata.get('enableInternet')!=spec['internet']:
        raise ValueError('dataset/internet differs')
    if len(cells)!=4 or any(c.get('cell_type')!='code' for c in cells):raise ValueError('saved cells differ')
    hashes=[hashlib.sha256(''.join(c['source']).encode()).hexdigest() for c in cells]
    if hashes!=spec['cell_sha256']:raise ValueError('saved code mismatch')
    source_receipt=root/spec['source_receipt']
    if not source_receipt.resolve().is_relative_to(root) or not source_receipt.is_file():raise ValueError('source receipt missing')
    receipt=json.loads(source_receipt.read_bytes())
    ref=receipt.get('reference',{})
    if (receipt.get('schema')!='shared-source-input-v1' or receipt.get('status')!='all_members_verified'
            or receipt.get('source_output_copies')!=0 or ref.get('archive',{}).get('sha256')!=spec['source_archive_sha256']
            or ref.get('manifest_sha256')!=spec['source_manifest_sha256']):
        raise ValueError('source receipt mismatch')
    return {'status':'archive_integrity_only','kernel_ref':spec['kernel_ref'],'inventory_entries':len(inventory),
            'inventory_sha256':sha(root/'inventory.json'),'source_archive_sha256':spec['source_archive_sha256'],
            'native_evidence_verified':False,'main_release':False}
