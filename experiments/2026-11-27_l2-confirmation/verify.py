"""L2 探索・独立追試：全API原票、全カード、公式制限、Source/NN/S1役割trace、Q1・L2の差し替え規則（D2の担当2機・W1の弾温存・W2の支援機の弾温存・Q1の接近速度の規律・630秒以降の守り役のturn）をHostで独立検査。
加えて、Gブロックの同じseed・相手・色のQ1とL2の組が、630秒より前は同じ試合（合法記録の input・nn_action・applied_action が一致）であることを全組で確かめる
（experiments/2026-11-26_l2-design/design.md 3章・5章。崩れていれば実装か計測の誤りなので、この job を受理しない）。"""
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


SWITCH_TIME_S=630.0


def legal_rows(path):
 with lzma.open(path,'rt') as f:
  return [r for r in map(json.loads,f) if r['kind']=='deploy']


def pair_identity(out,job):
 """Gブロックの各組（同じunit・相手・色のQ1とL2）で、630秒より前の合法記録の行（input・nn_action・applied_action）が一致するか。"""
 cards={(c['unit'],c['opponent'],c['color'],c['variant']):c for c in job['cards'] if c['block']=='G'}
 checked=0;bad=[];never=0
 for (u,o,c,v),card in sorted(cards.items()):
  if v!='L2':continue
  q=cards[(u,o,c,'Q1')]
  a=[(r['input'],r['nn_action'],r['applied_action']) for r in legal_rows(out/'matches'/card['card_id']/'s1_legal.jsonl.xz') if float(r['input']['t'])<SWITCH_TIME_S]
  b=[(r['input'],r['nn_action'],r['applied_action']) for r in legal_rows(out/'matches'/q['card_id']/'s1_legal.jsonl.xz') if float(r['input']['t'])<SWITCH_TIME_S]
  checked+=1
  if a!=b:bad.append(card['card_id'])
 return dict(pairs_checked=checked,pair_mismatch_before_switch=len(bad),mismatched=bad,switch_time_s=SWITCH_TIME_S)


def verify_case(dest,card,fixed):
 d=Path(dest);assert read(d/'card.json')==card
 assert read(d/'initial_config.json')['manager']['seed']==card['seed']
 c=check(d,card);assert c==read(d/'check.json')
 p=s1_check(d);same_probe_report(p,read(d/'s1_check.json'))
 manifest=read(d/'s1_probe_manifest.json');arm=fixed['L2']['candidate']['arms'][card['variant']]
 assert p['rules'] is not None and p['rules']['rows']==p['records']
 assert p['rules']['p1_records']==p['records'] and p['rules']['invalid']==0  # 通過阻止（D2の担当）の評価の例外は0（両腕とも）
 assert p['rules']['w1_records']==p['records'] and p['rules']['w1_invalid']==0  # W1の弾温存の評価の例外は0（両腕とも）
 assert p['rules']['n1_records']==0  # 土台Q1：高度保持（N1）は両腕とも無い
 assert p['rules']['w2_records']==p['records'] and p['rules']['w2_invalid']==0  # W2の支援機の弾温存の評価の例外は0（両腕とも）
 assert p['rules']['q1_records']==p['records'] and p['rules']['q1_invalid']==0  # Q1の接近速度の規律の評価の例外は0（両腕とも）
 if card['variant']=='Q1':assert p['rules']['l1_records']==0
 if card['variant']=='L2':assert p['rules']['l1_records']==p['records'] and p['rules']['l1_invalid']==0 and p['rules']['l2_applied_before_switch']==0  # L2の守り役の評価の例外は0、630秒より前の差し替えは0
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
 """jobの36戦が、3つのunit（各12戦：Gブロック s_u×{B26,A25}×{赤,青}×{Q1,L2}＋Hブロック {s_u,u_u}×{赤,青}でL2対Q1）に一致し、seedは予約どおり"""
 binding=read(HERE/'l2_seed_binding.json')['reserved_ranges'];j=job['index'];units=[3*j,3*j+1,3*j+2]
 assert job['phase']==PHASE and job['id']=='%s_%d'%(PHASE,j) and job['units']==units and len(job['cards'])==36 and 0<=j<JOBS
 assert job['seeds']==[dict(unit=u,s=binding[PHASE+'_s'][u],u=binding[PHASE+'_u'][u]) for u in units]
 expected=set()
 for u in units:
  s,w=binding[PHASE+'_s'][u],binding[PHASE+'_u'][u]
  expected|={('G',u,'S',s,o,c,v) for o in ('B26','A25') for c in ('Red','Blue') for v in ('Q1','L2')}
  expected|={('H',u,slot,seed,'Q1',c,'L2') for slot,seed in (('S',s),('U',w)) for c in ('Red','Blue')}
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
 assert read(out/'summary.json')['status']=='complete_pending_api_recovery' and read(out/'fixed_L2_Source_binding.json')==fixed
 environment=read(out/'environment.json');base=fixed['L2']['base']
 assert environment['distribution_version']=='1.2.0' and {n:v['sha256'] for n,v in environment['installed_wheels'].items()}==base['spec']['distribution']['wheels']
 checks=[];probes=[];sizes=[];times=[]
 for card in job['cards']:
  c,p,size,seconds=verify_case(out/'matches'/card['card_id'],card,fixed)
  checks.append(c);probes.append(p);sizes.append(size);times.append(seconds)
 job_structure(job)
 # Gの組の切り替え前の一致（全job、design.md 3章）：同じunit・相手・色のQ1とL2の合法記録の行（deploy）を、630秒より前の範囲で比べる
 pairs=pair_identity(out,job)
 assert pairs['pair_mismatch_before_switch']==0,pairs
 # 先頭jobはnativeの代わり（design.md 5章）：規則の全行再計算・例外0・切り替え前の差し替え0は上で確認済み。
 # 守りが働く試合が先頭jobにあれば、そのL2の試合のどれかで差し替えが1行以上あること（無ければ記録して次へ進む）
 if job['index']==0:
  active=[p['rules']['l1_applied'] for p,card in zip(probes,job['cards']) if card['variant']=='L2' and p['rules']['l2_active']]
  assert not active or sum(active)>=1,active
 actual=fixed['Q1_actual'];assert actual['members_sha256']==fixed['L2']['candidate']['arms']['Q1']['members_sha256']
 binding=read(out/'opponent_Q1_binding.json')
 assert binding==dict(status='OpponentAgent_extracted_from_Q1_submission_ZIP_bytes',zip_sha256=actual['zip_sha256'],bytes=actual['bytes'],members_sha256=actual['members_sha256'],zip_copied_to_output=False)
 assert total(attempt)<=job['all_raw_cap_bytes']
 return dict(status='all_raw_independently_verified',job_id=job['id'],phase=job['phase'],at=stamp(),kernel_ref=OWNER+'/'+read(attempt/'job01/execution.json')['slug'],
  inventory_sha256=sha(arc/'inventory.json'),raw_files=len(inventory),raw_bytes=sum(p['bytes'] for p in inventory.values()),output_root=str(out),checks=checks,probes=probes,
  verified_matches=len(job['cards']),case_bytes=sizes,case_seconds=times,notebook_wall_seconds=read(out/'job_timing.json')['notebook_wall_seconds'],
  opponent_Q1_zip_sha256=actual['zip_sha256'],pair_identity=pairs,performance_samples_added=0)
