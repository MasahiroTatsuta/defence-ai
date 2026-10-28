"""旧Inputを保持し、新環境検査を組み込んだ配布候補と4セルを別名生成。POSTしない。"""
import ast,hashlib,importlib.util,json,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
from kaggle_nb.shared_source import install_bundle,build_bundle,verify_bundle
OLD=ROOT/'experiments/2026-10-28_o1-through-zip'
def save(p,v):p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 reference=json.loads((OLD/'source_reference.json').read_bytes())
 if (HERE/'source_reference.json').exists():raise FileExistsError('do not overwrite frozen preview; use a new revision')
 with tempfile.TemporaryDirectory(prefix='gpu_path_preview_') as temp:
  root=Path(temp);install_bundle(OLD/'bundles/o1_learning_sources.zip',reference,root/'old',root/'receipt.json')
  files={name:root/'old'/name for name in reference['files']}
  files['helpers/environment_check.py']=ROOT/'kaggle_nb/gpu_environment_check.py'
  files['helpers/environment_manifests.py']=ROOT/'kaggle_nb/environment_manifests.py'
  new=build_bundle(files,HERE/'bundles/o1_learning_sources.zip');verify_bundle(HERE/'bundles/o1_learning_sources.zip',new)
 changed=[n for n,pin in reference['files'].items() if new['files'][n]!=pin];added=sorted(set(new['files'])-set(reference['files']))
 assert changed==['helpers/environment_check.py'] and added==['helpers/environment_manifests.py']
 save(HERE/'source_reference.json',new)
 sys.path.insert(0,str(OLD))
 spec=importlib.util.spec_from_file_location('repaired_notebook_builder',OLD/'build.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);module.HERE=HERE
 for kind in ['sources','smoke','main']:
  module.notebook(kind,HERE/'notebook_previews'/kind,dict(mode=kind,run_name='unallocated_preview',lease_seconds=2808 if kind=='smoke' else 25200))
  nb=json.loads((HERE/'notebook_previews'/kind/'notebook.ipynb').read_text());assert len(nb['cells'])==4
  for cell in nb['cells']:ast.parse(cell['source'],feature_version=(3,10))
 save(HERE/'preview.json',dict(status='prepared_not_published',members=len(new['files']),changed=changed,added=added,
  unchanged_original_members=len(reference['files'])-len(changed),old_reference_sha256=sha(OLD/'source_reference.json'),
  source_reference_sha256=sha(HERE/'source_reference.json'),new_posts=0,native_checked=False,stop_preserved=(OLD/'STOP_NEW_POSTS.json').exists(),
  sources={str(p.relative_to(ROOT)):sha(p) for p in [ROOT/'kaggle_nb/gpu_reservation.py',ROOT/'kaggle_nb/environment_manifests.py',ROOT/'kaggle_nb/gpu_environment_check.py',OLD/'launch.py',OLD/'build.py',OLD/'prepare.py',OLD/'checks.py']}))
 print('preview prepared:',len(new['files']),'members, 98 original members unchanged, 12 cells parsed; POST 0')
if __name__=='__main__':main()
