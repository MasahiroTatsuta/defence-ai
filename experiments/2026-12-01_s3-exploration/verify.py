"""S3 探索・独立追試：全API原票、全カード、公式制限、Source/NN/S1役割trace、Q2・S3の差し替え規則（D2の担当2機・W1の弾温存・W2の支援機の弾温存・Q1の接近速度の規律・
E1の相手護衛への遠距離射撃の禁止〈S3は上限を高度で決める〉・Q2の突破役の接近速度の規律・630秒以降の守り役のturn・S3の介入中の突破役の高度保持）をHostで独立検査。"""
import hashlib,json,lzma,sys,math,statistics
from datetime import datetime,timezone
from collections import Counter
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp
from stage import PHASE,JOBS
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
   # S2探索で確認したとおり、HostのmacOSとKaggleのLinuxでは三角関数の丸めが数ulp違うので、見積もりどうしの照合は1e-14（誤差そのものの上限は下のまま）。
   # D2探索exploration_2（2026-11-22）：Hostの機体基準変換の誤差は、Hostが計算し直した突破役の方位を使う。その方位はKaggleの記録と2e-12未満の差を
   # 許している（s1_check.py、別のassert）ので、変換誤差の見積もりどうしの照合もその分（2e-12）を足す。誤差そのものの上限2e-11は変えない。
   gap=2e-12+1e-14 if key=='max_body_conversion_error' else 1e-14
   assert math.isfinite(host[key]) and math.isfinite(saved[key]) and abs(host[key]-saved[key])<=gap
   limit=2e-11 if key=='max_body_conversion_error' else 5e-7
   assert 0<=host[key]<limit and 0<=saved[key]<limit
  else:assert host[key]==saved[key],key


def verify_case(dest,card,fixed):
 d=Path(dest);assert read(d/'card.json')==card
 assert read(d/'initial_config.json')['manager']['seed']==card['seed']
 c=check(d,card);assert c==read(d/'check.json')
 p=s1_check(d);same_probe_report(p,read(d/'s1_check.json'))
 manifest=read(d/'s1_probe_manifest.json');arm=fixed['S3']['candidate']['arms'][card['variant']]
 assert p['rules'] is not None and p['rules']['rows']==p['records']
 assert p['rules']['p1_records']==p['records'] and p['rules']['invalid']==0  # 通過阻止（D2の担当）の評価の例外は0（両腕とも）
 assert p['rules']['w1_records']==p['records'] and p['rules']['w1_invalid']==0  # W1の弾温存の評価の例外は0（両腕とも）
 assert p['rules']['n1_records']==0  # 高度保持（N1）は両腕とも無い
 assert p['rules']['w2_records']==p['records'] and p['rules']['w2_invalid']==0  # W2の支援機の弾温存の評価の例外は0（両腕とも）
 assert p['rules']['q1_records']==p['records'] and p['rules']['q1_invalid']==0  # Q1の接近速度の規律の評価の例外は0（両腕とも）
 assert p['rules']['l1_records']==p['records'] and p['rules']['l1_invalid']==0 and p['rules']['l2_applied_before_switch']==0  # L2の守り役の評価の例外は0、630秒より前の差し替えは0（両腕とも）
 assert p['rules']['e1_records']==p['records'] and p['rules']['e1_invalid']==0  # E1の相手護衛への遠距離射撃の禁止の評価の例外は0（両腕とも）
 assert p['rules']['q2_records']==p['records'] and p['rules']['q2_invalid']==0  # Q2の突破役の接近速度の規律の評価の例外は0（両腕とも）
 if card['variant']=='Q2':assert p['rules']['s3_records']==0 and p['rules']['e1_high_limit_rows']==0
 if card['variant']=='S3':assert p['rules']['s3_records']==p['records'] and p['rules']['s3_invalid']==0  # S3の高度保持の評価の例外は0
 assert len(manifest['modules'])==1
 flags=arm['flags']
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
 """jobの36戦が、3つのunit（各12戦：Gブロック s_u×{B26,A25}×{赤,青}×{Q2,S3}＋Hブロック {s_u,u_u}×{赤,青}でS3対Q2）に一致し、seedは予約どおり"""
 binding=read(HERE/'s3_seed_binding.json')['reserved_ranges'];j=job['index'];units=[3*j,3*j+1,3*j+2]
 assert job['phase']==PHASE and job['id']=='%s_%d'%(PHASE,j) and job['units']==units and len(job['cards'])==36 and 0<=j<JOBS
 assert job['seeds']==[dict(unit=u,s=binding[PHASE+'_s'][u],u=binding[PHASE+'_u'][u]) for u in units]
 expected=set()
 for u in units:
  s,w=binding[PHASE+'_s'][u],binding[PHASE+'_u'][u]
  expected|={('G',u,'S',s,o,c,v) for o in ('B26','A25') for c in ('Red','Blue') for v in ('Q2','S3')}
  expected|={('H',u,slot,seed,'Q2',c,'S3') for slot,seed in (('S',s),('U',w)) for c in ('Red','Blue')}
 got=[(c['block'],c['unit'],c['slot'],c['seed'],c['opponent'],c['color'],c['variant']) for c in job['cards']]
 assert set(got)==expected and len(got)==len(set(got))==36
 assert all(c['mode']=='normal' and c['phase']==PHASE and c['job']==j for c in job['cards']) and len({c['card_id'] for c in job['cards']})==36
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
 assert read(out/'summary.json')['status']=='complete_pending_api_recovery' and read(out/'fixed_S3_Source_binding.json')==fixed
 environment=read(out/'environment.json');base=fixed['S3']['base']
 assert environment['distribution_version']=='1.2.0' and {n:v['sha256'] for n,v in environment['installed_wheels'].items()}==base['spec']['distribution']['wheels']
 checks=[];probes=[];sizes=[];times=[]
 for card in job['cards']:
  c,p,size,seconds=verify_case(out/'matches'/card['card_id'],card,fixed)
  checks.append(c);probes.append(p);sizes.append(size);times.append(seconds)
 job_structure(job)
 # 先頭jobはnativeの代わり（S3 design.md 5章）：S3の24試合で、(1) 高度保持の差し替えが平均40行以上、(2) そのうち180秒以降の突破役の高度の中央値（24試合まとめ）が10,000m以上
 if job['index']==0:
  s3=[p['rules'] for p,card in zip(probes,job['cards']) if card['variant']=='S3'];assert len(s3)==24
  rows=sum(r['s3_applied'] for r in s3);alts=[a for r in s3 for a in r['s3_applied_altitudes_after_180s']]
  assert rows>=40*len(s3),rows
  assert alts and statistics.median(alts)>=10000.0,statistics.median(alts) if alts else None
 actual=fixed['Q2_actual'];assert actual['members_sha256']==fixed['S3']['candidate']['arms']['Q2']['members_sha256']
 binding=read(out/'opponent_Q2_binding.json')
 assert binding==dict(status='OpponentAgent_extracted_from_Q2_submission_ZIP_bytes',zip_sha256=actual['zip_sha256'],bytes=actual['bytes'],members_sha256=actual['members_sha256'],zip_copied_to_output=False)
 assert total(attempt)<=job['all_raw_cap_bytes']
 return dict(status='all_raw_independently_verified',job_id=job['id'],phase=job['phase'],at=stamp(),kernel_ref=OWNER+'/'+read(attempt/'job01/execution.json')['slug'],
  inventory_sha256=sha(arc/'inventory.json'),raw_files=len(inventory),raw_bytes=sum(p['bytes'] for p in inventory.values()),output_root=str(out),checks=checks,probes=probes,
  verified_matches=len(job['cards']),case_bytes=sizes,case_seconds=times,notebook_wall_seconds=read(out/'job_timing.json')['notebook_wall_seconds'],
  opponent_Q2_zip_sha256=actual['zip_sha256'],performance_samples_added=0)
