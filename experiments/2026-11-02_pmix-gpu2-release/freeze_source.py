"""監査済みPmix準備Sourceを別名で固定。公開・POSTは行わない。"""
import ast,hashlib,json,shutil,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];sys.path.insert(0,str(ROOT))
from kaggle_nb.shared_source import verify_bundle

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 dest=H/'bundles/pmix_sources.zip';lock=H/'source_lock.json';refdest=H/'source_reference.json'
 if any(p.exists() for p in (dest,lock,refdest)):raise FileExistsError('source evidence already exists')
 base=ROOT/'experiments/2026-11-02_pmix-pipeline';source=base/'bundles/pmix_preview_v4.zip';reference=json.loads((base/'source_reference_v4.json').read_text())
 verify_bundle(source,reference)
 notebooks={}
 for arm in ('Ctrain','Pmix','Pmix-route0','Pmix-route4'):
  path=ROOT/'experiments/2026-11-02_pmix-live-backend'/('notebook_'+arm+'_v2.ipynb');nb=json.loads(path.read_text())
  if len(nb['cells'])!=4:raise ValueError('notebook cell count')
  for cell in nb['cells']:ast.parse(cell['source'],feature_version=(3,10))
  if not nb['cells'][0]['source'].startswith("raise RuntimeError('UNBOUND TEMPLATE"):
   raise ValueError('unbound notebook must reject execution')
  notebooks[arm]={'path':str(path.relative_to(ROOT)),'sha256':sha(path),'cells_sha256':[hashlib.sha256(c['source'].encode()).hexdigest() for c in nb['cells']]}
 dest.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,dest);verify_bundle(dest,reference)
 refdest.write_text(json.dumps(reference,sort_keys=True,indent=2)+'\n')
 data={'status':'local_source_frozen_not_published','source_archive_sha256':reference['archive']['sha256'],'source_manifest_sha256':reference['manifest_sha256'],'source_reference_sha256':sha(refdest),'b26_model_sha256':reference['files']['repo/B26/model.pth']['sha256'],'notebook_templates':notebooks,'notebooks_still_guarded':True,'approved':False,'launch_ready':False}
 lock.write_text(json.dumps(data,sort_keys=True,indent=2)+'\n');print(json.dumps({k:v for k,v in data.items() if k!='notebook_templates'},ensure_ascii=False))
if __name__=='__main__':main()
