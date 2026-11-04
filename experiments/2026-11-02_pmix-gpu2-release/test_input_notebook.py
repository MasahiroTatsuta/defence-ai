"""CPUセルを一時Inputで実行し、出力Sourceの完全一致を検査。"""
import json, tempfile
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1]
doc=json.loads((H/'bundles/source_notebook_from_input_v2.ipynb').read_text())
with tempfile.TemporaryDirectory() as d:
 root=Path(d);inputroot=root/'input/defence-ai270';weight=inputroot/'gpu_pool_main/test/main/B/training/policies/checkpoints/Learner-26.pth';weight.parent.mkdir(parents=True)
 weight.write_bytes((ROOT/'experiments/2026-11-02_pmix-pipeline/candidate/repo/B26/model.pth').read_bytes())
 out=root/'output';scope={}
 for c in doc['cells']:
  src=c['source'].replace('/kaggle/input',str(root/'input')).replace('/kaggle/working/pmix_gpu2_shared_sources',str(out))
  exec(compile(src,'source-cell','exec'),scope)
 assert (out/'pmix_sources.zip').read_bytes()==(H/'bundles/pmix_sources_input.zip').read_bytes()
 assert json.loads((out/'receipt.json').read_text())['status']=='sources_verified'
print('input notebook: all four CPU cells reconstruct exact Source with pinned B26')
