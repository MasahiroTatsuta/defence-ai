"""S2探索720：全API原票、全カード、公式制限、Source/NN/S1役割trace、S2の差し替え規則をHostで独立検査。"""
import hashlib,json,lzma,sys,math
from datetime import datetime,timezone
from collections import Counter
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp
from bootstrap_control import total
from recover import codes
sys.path.insert(0,str(HERE/'helpers'))
from check_result import check
from s1_check import verify as s1_check
MIB=1024**2


def same_probe_report(host,saved):
 assert host.keys()==saved.keys()
 for key in host:
  if key in ('max_body_conversion_error','max_actual_last_action_error'):
   # 2026-11-17 exploration_0：HostのmacOSとKaggleのLinuxでは三角関数の丸めが数ulp違い、誤差の見積もりどうしの差が1.17e-15になった（他の全項目は完全一致）。
   # 照合の許容を1e-15→1e-14に直す。誤差そのものの上限（下の2e-11／5e-7）は変えない。修正前の判定票は runs/exploration_0_01/recovery_done_tolerance_1e-15.json に保存。
   assert math.isfinite(host[key]) and math.isfinite(saved[key]) and abs(host[key]-saved[key])<=1e-14
   limit=2e-11 if key=='max_body_conversion_error' else 5e-7
   assert 0<=host[key]<limit and 0<=saved[key]<limit
  else:assert host[key]==saved[key],key


def verify_case(dest,card,fixed):
 d=Path(dest);assert read(d/'card.json')==card
 assert read(d/'initial_config.json')['manager']['seed']==card['seed']
 c=check(d,card);assert c==read(d/'check.json')
 p=s1_check(d);same_probe_report(p,read(d/'s1_check.json'))
 manifest=read(d/'s1_probe_manifest.json');arm=fixed['S2']['candidate']['arms'][card['variant']]
 assert p['S2_rules'] is not None and p['S2_rules']['rows']==p['records']
 assert len(manifest['modules'])==1
 flags=arm['flags'] if card['variant']!='S1a' else dict(ALTITUDE_HOLD=None,HOLD_ALTITUDE_M=None,FORCE_ESCORT_SHOT=None)
 assert all(v['Agent_source_SHA256']==arm['members_sha256']['R8ContestPyAgentSample01.py'] and v['S1'] and v['strikers']==1 and v['arm_flags']==flags for v in manifest['modules'].values())
 stream=read(d/'stream_manifest.json');h=hashlib.sha256();size=0;count=0;header=None;cold=0
 with lzma.open(d/'calls.jsonl.xz','rb') as f:
  for line in f:
   h.update(line);size+=len(line);count+=1;r=json.loads(line)
   if r['kind']=='header':header=r
   if r['kind']=='step':
    cold+=r['cold']
    if r['neural']:assert r['mask']['restored']
 assert header and cold==sum(v['neural'] for v in header['factories'])
 assert stream['completed'] and stream['uncompressed_sha256']==h.hexdigest() and stream['uncompressed_bytes']==size and stream['rows']==count
 replay=read(d/'replay.json');assert replay['status']=='passed' and replay['input_sha256']==sha(d/'calls.jsonl.xz') and replay['exact_policy_actions_NN_hidden_RNG']
 assert len(replay['proofs'])==2 and replay['proofs'][0]['output_sha256']==replay['proofs'][1]['output_sha256']
 assert total(d)<=4*MIB
 return c,p,total(d),read(d/'timing.json')['all_case_seconds']


def job_structure(job):
 """探索720：jobの36戦がGブロック20戦（s_j×B26/A25×赤青×S1a/S2a〜S2d）とHブロック16戦（{s_j,u_j}×S2a〜S2d×赤青、相手S1a）に一致し、seedは予約どおり"""
 binding=read(HERE/'s2_seed_binding.json')['reserved_ranges'];j=job['index'];s,u=binding['exploration_s'][j],binding['exploration_u'][j]
 assert job['phase']=='exploration' and job['id']=='exploration_%d'%j and job['seeds']==dict(s=s,u=u) and len(job['cards'])==36
 assert all(c['mode']=='normal' and c['phase']=='exploration' and c['job']==j for c in job['cards']) and len({c['card_id'] for c in job['cards']})==36
 G=[c for c in job['cards'] if c['block']=='G'];H=[c for c in job['cards'] if c['block']=='H'];assert len(G)+len(H)==36
 assert sorted((c['opponent'],c['color'],c['variant']) for c in G)==sorted((o,x,v) for o in ('B26','A25') for x in ('Red','Blue') for v in ('S1a','S2a','S2b','S2c','S2d')) and all(c['seed']==s for c in G)
 assert sorted((c['seed'],c['color'],c['variant']) for c in H)==sorted((z,x,v) for z in (s,u) for x in ('Red','Blue') for v in ('S2a','S2b','S2c','S2d')) and all(c['opponent']=='S1a' for c in H)
 return True


def verify(attempt):
 arc=attempt/'job01/recovered';inventory=read(arc/'inventory.json');job=read(attempt/'job.json');spec=read(attempt/'spec.json');fixed=read(HERE/'source_manifest.json')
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
 assert read(out/'summary.json')['status']=='complete_pending_api_recovery' and read(out/'fixed_S2_Source_binding.json')==fixed
 environment=read(out/'environment.json');base=fixed['S2']['base']
 assert environment['distribution_version']=='1.2.0' and {n:v['sha256'] for n,v in environment['installed_wheels'].items()}==base['spec']['distribution']['wheels']
 checks=[];probes=[];sizes=[];times=[]
 for card in job['cards']:
  c,p,size,seconds=verify_case(out/'matches'/card['card_id'],card,fixed)
  checks.append(c);probes.append(p);sizes.append(size);times.append(seconds)
 job_structure(job)
 actual=fixed['S1a_actual'];assert actual['members_sha256']==fixed['S2']['candidate']['arms']['S1a']['members_sha256']
 binding=read(out/'opponent_S1a_binding.json')
 assert binding==dict(status='OpponentAgent_extracted_from_S1a_submission_ZIP_bytes',zip_sha256=actual['zip_sha256'],bytes=actual['bytes'],members_sha256=actual['members_sha256'],zip_copied_to_output=False)
 assert total(attempt)<=job['all_raw_cap_bytes']
 return dict(status='all_raw_independently_verified',job_id=job['id'],phase=job['phase'],at=stamp(),kernel_ref=OWNER+'/'+read(attempt/'job01/execution.json')['slug'],
  inventory_sha256=sha(arc/'inventory.json'),raw_files=len(inventory),raw_bytes=sum(p['bytes'] for p in inventory.values()),output_root=str(out),checks=checks,probes=probes,
  verified_matches=len(job['cards']),case_bytes=sizes,case_seconds=times,notebook_wall_seconds=read(out/'job_timing.json')['notebook_wall_seconds'],
  opponent_S1a_zip_sha256=actual['zip_sha256'],performance_samples_added=0)
