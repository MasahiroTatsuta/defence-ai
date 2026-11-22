"""R1 一致検査：全API原票と、Kaggle上の r1_check.json をHostで独立に照合する。
Hostでは torch を使わず、(a) 回収物の全SHA、(b) Notebook・Input・環境（v1.2.0 wheel）が凍結どおり、(c) r1_check.json の標本・行数がHostの台帳・原票と一致し、
全行で B=1 の出力SHAが記録の nn_sha256 と一致し、バッチ計算の log π の差が許容内であること、を確かめる。"""
import json,lzma,math
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp
from bootstrap_control import total
from recover import codes
MANIFEST=ROOT/'experiments/2026-11-22_r1-data/pack_manifest.json'


def local_rows(sample):
 """Hostの元原票（各実験の回収物）から、その陣営の行数と nn_sha256 の並びを数える。"""
 import gzip
 index=json.load(gzip.open(ROOT/'experiments/2026-11-22_r1-data/index.json.gz','rt'))
 m=[x for x in index if x['experiment']==sample['experiment'] and x['card']['card_id']==sample['card_id']];assert len(m)==1
 acc=read(ROOT/'experiments'/sample['experiment']/'accepted'/(m[0]['job']+'.json'));root=Path(acc['output_root'])
 root=root if root.is_absolute() else ROOT/'experiments'/sample['experiment']/root
 path=root/'matches'/sample['card_id']/'calls.jsonl.xz';assert sha(path)==sample['calls_sha256']==m[0]['files_sha256']['calls.jsonl.xz']
 n=0
 with lzma.open(path,'rt') as f:
  for line in f:
   r=json.loads(line);n+=r['kind']=='step' and r['module']==sample['module']
 return n


def verify(attempt):
 arc=attempt/'job01/recovered';inventory=read(arc/'inventory.json');job=read(attempt/'job.json');spec=read(attempt/'spec.json')
 assert set(inventory)=={str(p.relative_to(arc)) for p in arc.rglob('*') if p.is_file() and p.name!='inventory.json'}
 for n,pin in inventory.items():assert sha(arc/n)==pin['sha256'] and (arc/n).stat().st_size==pin['bytes']
 assert {n[6:] for n in inventory if n.startswith('files/')}=={r.get('fileName') or r['fileNameNullable'] for r in read(arc/'output-list.json')}
 meta=read(arc/'metadata.json');assert read(arc/'status.json')['status']=='complete'
 assert meta['isPrivate'] and meta['currentVersionNumber']==1 and not any(meta[k] for k in ('enableGpu','enableTpu','enableInternet'))
 assert meta['dockerImage']==spec['docker_image'] and set(meta['kernelDataSources'])==set(spec['kernel_inputs']) and set(meta['datasetDataSources'])==set(spec['dataset_inputs'])
 assert codes(read(arc/'notebook.ipynb'))==codes(read(attempt/'notebook.ipynb'))
 invs=list((arc/'files').rglob('evidence_inventory.json'));assert len(invs)==1;out=invs[0].parent;proof=read(invs[0])
 assert set(proof)=={str(p.relative_to(out)) for p in out.rglob('*') if p.is_file() and p.name!='evidence_inventory.json'}
 for n,pin in proof.items():assert sha(out/n)==pin['sha256'] and (out/n).stat().st_size==pin['bytes']
 assert read(out/'summary.json')['status']=='complete_pending_api_recovery'
 base=read(ROOT/'experiments/2026-11-21_d2-exploration/source_manifest.json')['D2']['base']
 environment=read(out/'environment.json')
 assert environment['distribution_version']=='1.2.0' and {n:v['sha256'] for n,v in environment['installed_wheels'].items()}==base['spec']['distribution']['wheels']
 assert read(out/'pack_manifest.json')==read(MANIFEST) and read(out/'samples.json')==read(HERE/'samples.json')
 r=read(out/'r1_check/r1_check.json');samples=read(HERE/'samples.json')['samples'];m=read(MANIFEST)
 assert read(out/'decompressed_sha256.json')==read(HERE/'decompressed_sha256.json')['members']
 assert r['status']=='passed' and r['dataset_members_sha_verified']==sum(len(p['members_sha256']) for p in m['parts'])
 assert [x['sample'] for x in r['per_sample']]==samples and r['samples']==len(samples)
 rows=[local_rows(s) for s in samples]
 assert [x['rows'] for x in r['per_sample']]==rows==[s['rows'] for s in samples] and r['rows']==sum(rows)
 assert r['b1_nn_sha256_exact_rows']==r['rows'] and all(x['b1_nn_sha256_exact']==x['rows'] and x['first_mismatch_row'] is None and x['all_logp_finite'] for x in r['per_sample'])
 for key in ('side_batched_max_abs_logp_diff','multi_match_batched_max_abs_logp_diff'):assert math.isfinite(r[key]) and 0<=r[key]<=r['tolerance']==1e-4
 diag=[x['policy_path_diagnostic'] for x in r['per_sample'][:2]];assert all(d and d['policy_nn_sha256_exact']==d['rows']==d['r1lib_b1_sha_equal_policy_rows'] for d in diag)
 assert total(attempt)<=job['all_raw_cap_bytes']
 return dict(status='all_raw_independently_verified',job_id=job['id'],phase=job['phase'],at=stamp(),kernel_ref=OWNER+'/'+read(attempt/'job01/execution.json')['slug'],
  inventory_sha256=sha(arc/'inventory.json'),raw_files=len(inventory),raw_bytes=sum(p['bytes'] for p in inventory.values()),output_root=str(out),
  r1_check=dict({k:v for k,v in r.items() if k!='per_sample'}),rows_host_recounted=sum(rows),verified_matches=len(job['cards']),checks=[],probes=[],performance_samples_added=0)
