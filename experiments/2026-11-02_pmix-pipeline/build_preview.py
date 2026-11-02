"""ローカルのみの保存4セルpreview。Source公開/Notebook起動の機能はない。"""
import ast,hashlib,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];sys.path.insert(0,str(ROOT))
from kaggle_nb.shared_source import build_bundle,verify_bundle

def main():
 c=H/'candidate';ref=json.loads((H/'candidate_manifest.json').read_text());files={str(p.relative_to(c)):p for p in c.rglob('*') if p.is_file() and '__pycache__' not in p.parts}
 assert {n:hashlib.sha256(p.read_bytes()).hexdigest() for n,p in files.items()}==ref['files']
 # 旧manifest/旧承認票は混同防止のため再bundleに含めない。
 for n in ('source_manifest.json','gpu_cap_approval.json','launch_policy.json','seed_binding.json'):
  files.pop(n,None)
 for src,name in ((H.parent/'2026-11-02_pmix-native-prep/native_runner.py','helpers/pmix_native_runner.py'),(H/'monitor_logic.py','helpers/pmix_monitor_logic.py'),(H/'archive_audit.py','helpers/pmix_archive_audit.py'),(H/'episode_audit.py','helpers/pmix_episode_audit.py')):
  files[name]=src
 bundle=H/'bundles/pmix_preview_v4.zip'
 reference=build_bundle(files,bundle);verify_bundle(bundle,reference)
 (H/'source_reference_v4.json').write_text(json.dumps(reference,indent=2,sort_keys=True)+'\n')
 bootstrap=(ROOT/'kaggle_nb/shared_source.py').read_text()
 sources=[
  "raise RuntimeError('PREVIEW ONLY: Pmix approval, launcher and monitoring not connected')\n",
  'REFERENCE='+repr(reference)+'\nBOOTSTRAP='+repr(bootstrap)+'\n'+"from pathlib import Path\nexec(BOOTSTRAP, globals())\nINPUT=Path('/kaggle/input/PMIX_INPUT/pmix_preview_v4.zip')\nRUNTIME=Path('/tmp/pmix_preview_runtime')\nOUT=Path('/kaggle/working/pmix_preview')\nOUT.mkdir(parents=True,exist_ok=True)\ninstall_bundle(INPUT,REFERENCE,RUNTIME,OUT/'source_receipt.json')\n",
  "raise RuntimeError('PREVIEW ONLY: GPU reservation and runner integration unavailable')\n",
  "raise RuntimeError('PREVIEW ONLY: API recovery and independent audit integration unavailable')\n"]
 for code in sources:ast.parse(code,feature_version=(3,10))
 nb={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},'cells':[{'cell_type':'code','id':'pmix-preview-'+str(i),'metadata':{},'source':s,'execution_count':None,'outputs':[]} for i,s in enumerate(sources)]}
 (H/'preview_v4.ipynb').write_text(json.dumps(nb,ensure_ascii=False,indent=2)+'\n');print('preview:',len(reference['files']),'members, SHA',reference['archive']['sha256'])
if __name__=='__main__':main()
