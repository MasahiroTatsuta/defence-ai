"""R1 学習job：全API原票と、Kaggle上の train_result.json・load_check.json・model.pth をHostで独立に照合する（torchは使わない）。"""
import json,math
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp
from bootstrap_control import total
from recover import codes


def verify(attempt):
 arc=attempt/'job01/recovered';inventory=read(arc/'inventory.json');job=read(attempt/'job.json');spec=read(attempt/'spec.json')
 assert set(inventory)=={str(p.relative_to(arc)) for p in arc.rglob('*') if p.is_file() and p.name!='inventory.json'}
 for n,pin in inventory.items():assert sha(arc/n)==pin['sha256'] and (arc/n).stat().st_size==pin['bytes']
 assert {n[6:] for n in inventory if n.startswith('files/')}=={r.get('fileName') or r['fileNameNullable'] for r in read(arc/'output-list.json')}
 meta=read(arc/'metadata.json');assert read(arc/'status.json')['status']=='complete'
 assert meta['isPrivate'] and meta['currentVersionNumber']==1 and not meta['enableTpu'] and meta['enableInternet']==bool(job.get('gpu')) and meta['enableGpu']==bool(job.get('gpu'))
 assert meta['dockerImage']==spec['docker_image'] and set(meta['kernelDataSources'])==set(spec['kernel_inputs']) and set(meta['datasetDataSources'])==set(spec['dataset_inputs'])
 assert codes(read(arc/'notebook.ipynb'))==codes(read(attempt/'notebook.ipynb'))
 invs=list((arc/'files').rglob('evidence_inventory.json'));assert len(invs)==1;out=invs[0].parent;proof=read(invs[0])
 assert set(proof)=={str(p.relative_to(out)) for p in out.rglob('*') if p.is_file() and p.name!='evidence_inventory.json'}
 for n,pin in proof.items():assert sha(out/n)==pin['sha256'] and (out/n).stat().st_size==pin['bytes']
 assert read(out/'summary.json')['status']=='complete_pending_api_recovery'
 if job.get('gpu'):
  g=read(out/'gpu_environment.json');assert g['cuda'] and g['torch'].startswith('2.7.0') and g['numpy']=='1.26.4' and g['gymnasium']=='1.0.0' and g['python'].startswith('3.10')
  b=read(out/'binding.json');assert b['r0_zip_sha256']=='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
 else:
  base=read(ROOT/'experiments/2026-11-21_d2-exploration/source_manifest.json')['D2']['base'];environment=read(out/'environment.json')
  assert environment['distribution_version']=='1.2.0' and {n:v['sha256'] for n,v in environment['installed_wheels'].items()}==base['spec']['distribution']['wheels']
 r=read(out/'train/train_result.json');lc=read(out/'train/load_check.json')
 assert r['status']=='trained' and r['steps']>0 and r['model_sha256']==sha(out/'train/model.pth')==lc['model_sha256']
 planned=job['train_args'];got=r['args']
 for k,v in zip(planned[0::2],planned[1::2]):
  key=k[2:].replace('-','_');assert str(got[key])==v or float(got[key])==float(v),(key,got[key],v)
 for e in r['log']:
  if 'holdout' in e:assert math.isfinite(e['holdout']['P']) and math.isfinite(e['holdout']['kl_per_step'])
 assert lc['status']=='passed' and lc['tensors']==315 and lc['policy_steps']>0 and lc['max_step_seconds']<3.0
 assert total(attempt)<=job['all_raw_cap_bytes']
 return dict(status='all_raw_independently_verified',job_id=job['id'],phase=job['phase'],at=stamp(),kernel_ref=OWNER+'/'+read(attempt/'job01/execution.json')['slug'],
  inventory_sha256=sha(arc/'inventory.json'),raw_files=len(inventory),raw_bytes=sum(p['bytes'] for p in inventory.values()),output_root=str(out),
  train=dict({k:v for k,v in r.items() if k!='log'},log=r['log']),load_check=lc,verified_matches=len(job['cards']),checks=[],probes=[],performance_samples_added=0)
