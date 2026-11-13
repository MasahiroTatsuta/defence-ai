"""全API原票、32カード、公式制限、Source/NN/役割traceをHostで独立検査。"""
import hashlib,json,lzma,sys,math
from datetime import datetime,timezone
from collections import Counter
from pathlib import Path
from common import HERE,ROOT,OWNER,read,save,sha,stamp
from bootstrap_control import total
from recover import codes
sys.path.insert(0,str(HERE/'helpers'))
from check_result import check
from g1_check import verify as g1_check
MIB=1024**2


def same_probe_report(host,saved):
 assert host.keys()==saved.keys()
 for key in host:
  if key in ('max_body_conversion_error','max_actual_last_action_error'):
   assert math.isfinite(host[key]) and math.isfinite(saved[key]) and abs(host[key]-saved[key])<=1e-15
   limit=2e-11 if key=='max_body_conversion_error' else 5e-7
   assert 0<=host[key]<limit and 0<=saved[key]<limit
  else:assert host[key]==saved[key],key


def verify_case(dest,card,fixed):
 d=Path(dest);assert read(d/'card.json')==card
 assert read(d/'initial_config.json')['manager']['seed']==card['seed']
 c=check(d,card);assert c==read(d/'check.json')
 p=g1_check(d);same_probe_report(p,read(d/'g1_check.json'))
 manifest=read(d/'g1_probe_manifest.json')
 expected_source=fixed['G1']['spec']['candidate']['members_sha256' if card['variant']=='G1' else 'base_members_sha256']['R8ContestPyAgentSample01.py']
 assert len(manifest['modules'])==(2 if card['opponent']=='self' else 1)
 assert all(v['Agent_source_SHA256']==expected_source and v['G1']==(card['variant']=='G1') for v in manifest['modules'].values())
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
 assert read(out/'summary.json')['status']=='complete_pending_api_recovery' and read(out/'fixed_G1_Source_binding.json')==fixed
 environment=read(out/'environment.json');base=fixed['G1']['base']
 assert environment['distribution_version']=='1.2.0' and {n:v['sha256'] for n,v in environment['installed_wheels'].items()}==base['spec']['distribution']['wheels']
 checks=[];probes=[];sizes=[];times=[]
 for card in job['cards']:
  c,p,size,seconds=verify_case(out/'matches'/card['card_id'],card,fixed)
  checks.append(c);probes.append(p);sizes.append(size);times.append(seconds)
 pairs=[]
 if job['phase']=='native':pairs=[job['cards']]
 else:pairs=[job['cards'][i:i+2] for i in range(0,len(job['cards']),2)]
 for left,right in pairs:
  a=out/'matches'/left['card_id'];b=out/'matches'/right['card_id'];assert read(a/'initial_physics.json')==read(b/'initial_physics.json')
  for k in ('cpu_identity','cpu_affinity','seed','python_executable'):assert read(a/'metrics.json')[k]==read(b/'metrics.json')[k]
 assert total(attempt)<=job['all_raw_cap_bytes']
 return dict(status='all_raw_independently_verified',job_id=job['id'],phase=job['phase'],at=stamp(),kernel_ref=OWNER+'/'+read(attempt/'job01/execution.json')['slug'],
  inventory_sha256=sha(arc/'inventory.json'),raw_files=len(inventory),raw_bytes=sum(p['bytes'] for p in inventory.values()),output_root=str(out),checks=checks,probes=probes,
  verified_matches=len(job['cards']),case_bytes=sizes,case_seconds=times,notebook_wall_seconds=read(out/'job_timing.json')['notebook_wall_seconds'],
  initial_physics_equal=True,full_closed_loop_scores_equality_required=False,reason='same-seed per-process IRST UUID ordering; exact saved-input NN/Agent replay and immutable Agent source instead',performance_samples_added=0)


def reservation_check():
 b=read(HERE/'budget.json');jobs=read(HERE/'plan.json')['jobs'];attempts=[p for p in (HERE/'runs').glob('*') if (p/'job01/post_once.lock').exists()]
 launched={read(p/'job.json')['id'] for p in attempts};retry_used=any(read(p/'job.json')['serial']>1 for p in attempts)
 future=sum(j['all_raw_cap_bytes'] for j in jobs if j['id'] not in launched)
 pending=sum(max(0,read(p/'job.json')['all_raw_cap_bytes']-total(p)) for p in attempts if not (p/'recovery_done.json').exists())
 upper=b['parent_actual_bytes']+total(HERE)+future+pending+(0 if retry_used else 36*MIB)+32*MIB
 assert upper<=b['pilot_total_bytes'],('pilot all-stage reservation',upper)
 return upper


def accepted_reports():return {p.stem:read(p) for p in (HERE/'accepted').glob('*.json')}


def after_accept(report):
 reports=accepted_reports();jobid=report['job_id'];jobs=read(HERE/'plan.json')['jobs'];remaining=(datetime.fromisoformat(read(HERE/'clock.json')['deadline_utc'])-datetime.now(timezone.utc)).total_seconds()
 if jobid in ('native_0_R0','native_0_G1'):
  setup=max(0,report['notebook_wall_seconds']-sum(report['case_seconds']));case=1.5*max(report['case_seconds']);size=1.5*max(report['case_bytes']);bound=1.5*setup+2*case+600
  assert size<=4*MIB and 2*size+2*MIB<=10*MIB and bound<=10800
  if jobid=='native_0_G1':
   assert sum(p['actual_turn_changes'] for p in report['probes'])>0
   base=reports['native_0_R0'];assert read(Path(base['output_root'])/'matches'/base['checks'][0]['card']['card_id']/'initial_physics.json')==read(Path(report['output_root'])/'matches'/report['checks'][0]['card']['card_id']/'initial_physics.json')
  # Two further waves, resource3h, retry6h, audit1h and admission1h remain reserved.
  reserve=(3 if jobid=='native_0_R0' else 2)*bound+11*3600;assert reserve<=remaining
  save(HERE/('R0_first_pair_gate.json' if jobid=='native_0_R0' else 'G1_first_pair_gate.json'),dict(status='passed',at=stamp(),report_SHA256=sha(HERE/'accepted'/(jobid+'.json')),projected_case_bytes=size,projected_pair_seconds=bound,remaining_reserved_seconds=reserve,remaining_seconds=remaining,performance_samples_added=0))
 native=[j for j in jobs if j['phase']=='native']
 if all(j['id'] in reports for j in native) and not (HERE/'native_gate.json').exists():
  modes=Counter();colors=Counter();mws=0;guard_mws=0
  for j in native:
   for c,p in zip(j['cards'],reports[j['id']]['probes']):
    if c['variant']=='G1':
     modes.update(p['mode_counts']);mws+=p['self_MWS_calls'];guard_mws+=p['guard_self_MWS_calls'];colors.update(p['actual_turn_changes_by_team'])
  assert colors['Red']>0 and colors['Blue']>0
  sample=[reports[j['id']] for j in native];case=max(x for r in sample for x in r['case_seconds']);size=max(x for r in sample for x in r['case_bytes']);setup=max(r['notebook_wall_seconds']-sum(r['case_seconds']) for r in sample)
  assert 1.5*size<=4*MIB and 1.5*setup+8*1.5*case+600<=16200
  resource_projected_seconds=3*setup+12*1.5*case+1200
  assert resource_projected_seconds+8*3600<=remaining
  save(HERE/'native_gate.json',dict(status='passed',at=stamp(),native_matches=12,live_modes=dict(modes),actual_turn_change_color_support=dict(colors),self_MWS_calls=mws,guard_self_MWS_calls=guard_mws,
    live_INTERCEPT=modes['INTERCEPT'],projected_resource_wall_seconds=resource_projected_seconds,INTERCEPT_required_after_resource_before_any_exploration=True,projected_case_bytes=1.5*size,projected_max8_case_job_seconds=1.5*setup+8*1.5*case+600,performance_released=False))
 if jobid=='resource_0':
  setup=max(0,report['notebook_wall_seconds']-sum(report['case_seconds']));size=1.5*max(report['case_bytes']);case=1.5*max(report['case_seconds']);bound=1.5*setup+8*case+600
  assert size<=4*MIB and 8*size+2*MIB<=34*MIB and bound<=16200
  assert bound+8*3600<=remaining
  save(HERE/'resource_first_gate.json',dict(status='passed',at=stamp(),all4_recovered=True,projected_case_bytes=size,projected_max8_case_job_seconds=bound,remaining_seconds=remaining,performance_released=False))
 reservation_check()
