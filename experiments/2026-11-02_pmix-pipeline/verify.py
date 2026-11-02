"""ローカル回帰。過去の実原票はPmix native成功とは扱わない。"""
import ast,hashlib,json,sys
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];sys.path[:0]=[str(H),str(ROOT)]
from archive_audit import audit
from monitor_logic import decide,all_recovered
from kaggle_nb.shared_source import verify_bundle

def main():
 for p in H.glob('*.py'):ast.parse(p.read_text(),feature_version=(3,10))
 reference=json.loads((H/'source_reference_v4.json').read_text());verify_bundle(H/'bundles/pmix_preview_v4.zip',reference)
 nb=json.loads((H/'preview_v4.ipynb').read_text());assert len(nb['cells'])==4
 for cell in nb['cells']:ast.parse(cell['source'],feature_version=(3,10))
 try:exec(nb['cells'][0]['source'],{});raise AssertionError('preview launch guard missing')
 except RuntimeError as e:assert 'PREVIEW ONLY' in str(e)
 s={'remote_status':'running','post_monotonic':100,'budget_reserved':True,'slot_available':True,'old_raw_and_lock_preserved':True}
 assert decide(s,399)=='watch' and decide(s,400)=='repost_same_conditions_and_keep_original_watch'
 s['old_raw_and_lock_preserved']=False;assert decide(s,400)=='preserve_before_retry'
 s['budget_reserved']=False;assert decide(s,400)=='retain_and_escalate_budget_or_slot'
 s['remote_status']='complete';assert decide(s,400)=='recover_all' and not all_recovered([s]);s['all_api_recovered']=True;assert all_recovered([s])
 base=ROOT/'experiments/2026-10-29_o1-raw-live-v4';job=base/'runs/002_smoke/job01';arc=job/'recovered';exe=json.loads((job/'execution.json').read_text());oldspec=json.loads((job.parent/'spec.json').read_text());ref=json.loads((base/'source_reference.json').read_text());receipts=list((arc/'files').rglob('source_receipt.json'));assert len(receipts)==1
 spec={'kernel_ref':'masahirotatsuta/'+exe['slug'],'version':exe['version'],'docker_image':oldspec['gpu_image'],'kernel_inputs':exe['kernel_inputs'],'dataset_inputs':[oldspec['dataset_input']],'internet':True,'cell_sha256':exe['cell_sha256'],'source_receipt':str(receipts[0].relative_to(arc)),'source_archive_sha256':ref['archive']['sha256'],'source_manifest_sha256':ref['manifest_sha256']}
 result=audit(arc,spec);assert result['inventory_entries']==360 and not result['main_release']
 bad=dict(spec,source_archive_sha256='0'*64)
 try:audit(arc,bad);raise AssertionError('bad source accepted')
 except ValueError:pass
 print('PASS: 3.10 syntax, guarded preview, source bundle, monitoring decisions, 360 historical API files and wrong-SHA rejection')
if __name__=='__main__':main()
