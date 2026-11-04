"""実496のInput探索失敗に対するNotebook修正版を別名で固定。"""
import ast,hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent
def sha(b):return hashlib.sha256(b).hexdigest()
src=H/'bundles/source_notebook_from_input.ipynb';dst=H/'bundles/source_notebook_from_input_v2.ipynb'
old=H/'source_input_notebook_reference.json';ref=H/'source_input_notebook_reference_v2.json'
if dst.exists() or ref.exists():raise FileExistsError('corrected notebook already frozen')
doc=json.loads(src.read_text());before="Path('/kaggle/input/defence-ai270')";after="Path('/kaggle/input')"
cell=doc['cells'][0]['source'];assert cell.count(before)==1
doc['cells'][0]['source']=cell.replace(before,after)
for c in doc['cells']:ast.parse(c['source'],feature_version=(3,10))
dst.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
data=json.loads(old.read_text());data.update(notebook_bytes=dst.stat().st_size,notebook_sha256=sha(dst.read_bytes()),cell_sha256=[sha(c['source'].encode()) for c in doc['cells']],corrects='defence-ai496 Input mount lookup',status='prepared_not_posted')
ref.write_text(json.dumps(data,indent=2)+'\n');print(json.dumps(data))
