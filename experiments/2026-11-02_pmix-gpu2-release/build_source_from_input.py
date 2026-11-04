"""B26は検証済みKaggle Inputから復元し、Source POSTのサイズを抑える。

元の固定Sourceは変更せず、新たなZIPと参照票を準備する。POSTはしない。
"""
import ast, base64, copy, hashlib, json, struct, sys, zipfile, zlib
from pathlib import Path
H=Path(__file__).resolve().parent; ROOT=H.parents[1];sys.path.insert(0,str(ROOT))
from kaggle_nb.shared_source import verify_bundle

def digest(data):return hashlib.sha256(data).hexdigest()
def main():
 old=H/'bundles/pmix_sources.zip';target=H/'bundles/pmix_sources_input.zip'
 proof=H/'source_input_notebook_reference.json';refpath=H/'source_input_reference.json'
 notebook=H/'bundles/source_notebook_from_input.ipynb'
 if any(p.exists() for p in (target,proof,refpath,notebook)):raise FileExistsError('input-based source already frozen')
 ref=json.loads((H/'source_reference.json').read_text());verify_bundle(old,ref)
 model_name='repo/B26/model.pth';expected=ref['files'][model_name]['sha256']
 with zipfile.ZipFile(old) as src,zipfile.ZipFile(target,'x') as dst:
  for info in src.infolist():
   data=src.read(info.filename);new=copy.copy(info)
   if info.filename==model_name:new.compress_type=zipfile.ZIP_STORED;model=data
   dst.writestr(new,data)
 assert digest(model)==expected
 data=target.read_bytes()
 with zipfile.ZipFile(target) as z:
  info=z.getinfo(model_name);offset=info.header_offset
  fields=struct.unpack_from('<IHHHHHIIIHH',data,offset)
  assert fields[0]==0x04034b50 and info.compress_type==zipfile.ZIP_STORED
  start=offset+30+fields[-2]+fields[-1];end=start+info.file_size
 assert data[start:end]==model
 ref['archive']={'bytes':len(data),'sha256':digest(data)};verify_bundle(target,ref)
 refpath.write_text(json.dumps(ref,indent=2)+'\n')
 prefix=base64.b64encode(zlib.compress(data[:start],9)).decode()
 suffix=base64.b64encode(zlib.compress(data[end:],9)).decode()
 original=ast.parse((ROOT/'experiments/2026-10-27_o1-generator-native/build.py').read_text())
 cells=next(ast.literal_eval(n.value) for n in original.body if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='PUB_CELLS')
 cells=[s.replace('o1_generator_shared_sources','pmix_gpu2_shared_sources').replace('shared_generator_sources.zip','pmix_sources.zip') for s in cells]
 bootstrap=(ROOT/'kaggle_nb/shared_source.py').read_text()
 prefixcode=("import base64,zlib,hashlib\nfrom pathlib import Path\n"
  "candidates=list(Path('/kaggle/input/defence-ai270').rglob('Learner-26.pth'))\n"
  "candidates=[p for p in candidates if str(p).endswith('/main/B/training/policies/checkpoints/Learner-26.pth')]\n"
  "assert len(candidates)==1, 'B26 Input not unique'\n"
  "weight=candidates[0].read_bytes()\n"
  f"assert hashlib.sha256(weight).hexdigest()=={expected!r}, 'B26 Input SHA mismatch'\n"
  f"payload=zlib.decompress(base64.b64decode({prefix!r}))+weight+zlib.decompress(base64.b64decode({suffix!r}))\n"
  f"assert hashlib.sha256(payload).hexdigest()=={ref['archive']['sha256']!r}\n"
  "PAYLOAD=base64.b64encode(payload).decode()\n")
 cells[0]=prefixcode+'REFERENCE='+repr(ref)+'\nBOOTSTRAP='+repr(bootstrap)+'\n'+cells[0]
 for c in cells:ast.parse(c,feature_version=(3,10))
 doc={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},'cells':[{'cell_type':'code','id':'pmix-input-source-'+str(i),'metadata':{},'source':s,'execution_count':None,'outputs':[]} for i,s in enumerate(cells)]}
 notebook.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
 assert zlib.decompress(base64.b64decode(prefix))+model+zlib.decompress(base64.b64decode(suffix))==data
 row={'status':'prepared_not_posted','source_archive_sha256':ref['archive']['sha256'],'notebook_bytes':notebook.stat().st_size,'notebook_sha256':digest(notebook.read_bytes()),'cell_sha256':[digest(c.encode()) for c in cells],'kernel_input':'masahirotatsuta/defence-ai270','kernel_input_version':1,'b26_model_sha256':expected,'private_cpu_offline_required':True,'launch_ready':False}
 proof.write_text(json.dumps(row,indent=2)+'\n');print(json.dumps(row))
if __name__=='__main__':main()
