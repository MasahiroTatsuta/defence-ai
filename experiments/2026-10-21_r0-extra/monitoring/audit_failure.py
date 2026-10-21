"""初回失敗原票を保存版・全SHA・固定条件から検査。成功へ加算しない。"""
import ast,hashlib,json,sys
from pathlib import Path
BASE=Path(__file__).resolve().parents[1];sys.path.insert(0,str(BASE))
from common import read,save,sha,stamp
from audit import inventory,code

def main():
 a=BASE/'runs/036_extra_001_a01';root=a/'job01/recovered';inv=inventory(root,'inventory.json',{'inventory.json'});spec=read(a/'spec.json');job=spec['jobs'][0]
 assert read(root/'status.json')['status']=='error'
 assert code(read(root/'notebook.ipynb'))==code(read(a/'notebook.ipynb'))
 meta=read(root/'metadata.json');assert meta['currentVersionNumber']==1 and meta['isPrivate'] and not any(meta[k] for k in ('enableGpu','enableTpu','enableInternet'))
 assert meta['dockerImage']==spec['docker_image'] and set(meta['kernelDataSources'])==set(spec['kernel_inputs']) and meta['datasetDataSources']==[spec['dataset_input']]
 listed={'files/'+(r.get('fileName') or r['fileNameNullable']) for r in read(root/'output-list.json')};assert listed=={n for n in inv if n.startswith('files/')}
 native,=(root/'files').iterdir();inventory(native,'evidence_inventory.json',{'evidence_inventory.json','completion.json'});inventory(native/'run','inventory.json',{'inventory.json'})
 for name,pin in spec['helpers_sha256'].items():assert sha(native/'helpers'/name)==pin
 assert read(native/'environment.json')==spec['bundle_environment'] and read(native/'campaign.json')==spec and read(native/'job.json')==job
 metrics={}
 for card in job['blocks'][0]:
  m=read(native/'run/matches'/card['card_id']/'metrics.json');assert m['card']==card
  metrics[card['variant']]=dict(completed=m['completed'],failure=m['failure'],peak_rss_bytes=m['peak_rss_bytes'])
 assert metrics['C0']['completed'] and not metrics['R0']['completed'] and metrics['R0']['failure']=='RuntimeError: compressed match output lease exhausted'
 assert read(native/'run/summary.json')['completed_blocks']==[]
 save(BASE/'failure_audit.json',dict(status='failed_originals_all_sha_and_saved_version_verified',at_utc=stamp(),attempt=str(a.relative_to(BASE)),kernel_ref=meta['ref'],version=1,
  cause='compressed match output lease exhausted; 1-seed log-size forecast too small; not action timeout or memory limit',
  cards=job['blocks'][0],metrics=metrics,raw_files=len(inv),raw_bytes=sum(x['bytes'] for x in inv.values()),retained_bytes=sum(x['bytes'] for x in inv.values())+(root/'inventory.json').stat().st_size,
  inventory_sha256=sha(root/'inventory.json'),spec_sha256=sha(a/'spec.json'),notebook_sha256=sha(a/'notebook.ipynb'),
  post_lock_sha256=sha(a/'job01/post_once.lock'),native_helpers_unchanged=42,
  completed_pair_count=0,accepted_performance_samples=0,partial_C0_not_reused=True,
  old_output_lease_bytes=job['output_lease_bytes'],old_all_raw_lease_bytes=job['all_raw_lease_bytes'],
  resolution='reserve more logging space within unchanged global five GiB; repeat both fixed cards in original order; retain original failure and lock'))
 print('Failed raw verified:',len(inv),'originals;',sum(x['bytes'] for x in inv.values()),'bytes; completed pairs=0; accepted samples=0')

if __name__=='__main__':main()
