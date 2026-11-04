"""固定Source ZIPをInputとして公開するCPU Notebookを準備。POSTは行わない。"""
import ast,base64,hashlib,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];sys.path.insert(0,str(ROOT))
from kaggle_nb.shared_source import verify_bundle

def main():
 out=H/'bundles/source_notebook.ipynb';proof=H/'source_notebook_reference.json'
 if out.exists() or proof.exists():raise FileExistsError('frozen notebook exists')
 ref=json.loads((H/'source_reference.json').read_text());archive=H/'bundles/pmix_sources.zip';verify_bundle(archive,ref)
 orig=ast.parse((ROOT/'experiments/2026-10-27_o1-generator-native/build.py').read_text())
 cells=None
 for n in orig.body:
  if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id=='PUB_CELLS':cells=ast.literal_eval(n.value)
 if not cells or len(cells)!=4:raise ValueError('source publication contract changed')
 cells=[s.replace('o1_generator_shared_sources','pmix_gpu2_shared_sources').replace('shared_generator_sources.zip','pmix_sources.zip') for s in cells]
 bootstrap=(ROOT/'kaggle_nb/shared_source.py').read_text();cells[0]='PAYLOAD='+repr(base64.b64encode(archive.read_bytes()).decode())+'\nREFERENCE='+repr(ref)+'\nBOOTSTRAP='+repr(bootstrap)+'\n'+cells[0]
 for c in cells:ast.parse(c,feature_version=(3,10))
 doc={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},'cells':[{'cell_type':'code','id':'pmix-source-'+str(i),'metadata':{},'source':s,'execution_count':None,'outputs':[]} for i,s in enumerate(cells)]}
 out.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
 row={'status':'source_notebook_prepared_not_posted','source_archive_sha256':ref['archive']['sha256'],'notebook_bytes':out.stat().st_size,'notebook_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'cell_sha256':[hashlib.sha256(c.encode()).hexdigest() for c in cells],'private_cpu_offline_required':True,'source_notebook_contains_weights':True,'launch_ready':False}
 proof.write_text(json.dumps(row,indent=2)+'\n');print(json.dumps(row))
if __name__=='__main__':main()
