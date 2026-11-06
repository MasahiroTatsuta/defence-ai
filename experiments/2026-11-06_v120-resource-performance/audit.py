"""全解凍原票・入力復元・CPU/初期物理/Source/公式得点をstdlibで独立監査。"""
import gzip,hashlib,json,sys
from pathlib import Path
from datetime import datetime
from common import HERE,ROOT,read,save,sha
from prepare import PARENT
sys.path.insert(0,str(PARENT/'helpers'));sys.path.insert(0,str(HERE/'helpers'))
from codec import digest
from stage_io import rows
from check_result import check

def stream(dest):
 manifest=read(dest/'stream_manifest.json');h=hashlib.sha256();size=0;count=0
 with gzip.open(dest/'calls.jsonl.gz','rb') as f:
  for line in f:h.update(line);size+=len(line);count+=1
 assert manifest['completed'] and manifest['rows']==count and manifest['uncompressed_bytes']==size and manifest['uncompressed_sha256']==h.hexdigest()
 assert manifest['compressed_bytes']==(dest/'calls.jsonl.gz').stat().st_size
 it=iter(rows(dest/'calls.jsonl.gz'));header=next(it);kinds={v['module']:v['neural'] for v in header['factories']};assert len(kinds)==2 and kinds['SubmissionAgent']
 assert header['combined_team_call_order'] and header['observation_encoding']=='per-agent-buffer-XOR-and-zlib-dictionary-v1'
 assert len(header['resets'])==2 and all(r['rng_unchanged'] for r in header['resets'])
 previous=digest(header['initial_rng']);calls={n:0 for n in kinds};cold={n:0 for n in kinds}
 for row in it:
  if row['kind']=='external_rng':previous=digest(row['state']);continue
  name=row['module'];assert row['kind']=='step' and name in kinds and row['neural']==kinds[name]
  assert row['rng_before']==previous;previous=row['rng_after'];calls[name]+=1;cold[name]+=int(row['cold'])
  assert row['input']['items'][4]==row['agent'] and len(row['nn_sha256'])==64
  if kinds[name]:assert row['mask']['restored'] and row['mask']['entries']==row['mask']['exits']
 assert all(calls[n]>0 and cold[n]==(1 if kinds[n] else 0) for n in kinds)
 replay=read(dest/'replay.json');assert replay['status']=='passed' and replay['input_sha256']==sha(dest/'calls.jsonl.gz')
 assert replay['exact_policy_actions_NN_hidden_RNG'] and replay['combined_both_teams_order'] and replay['lazy_model_and_reset_checked']
 assert [v['mode'] for v in replay['proofs']]==['normal','measured'] and len({v['output_sha256'] for v in replay['proofs']})==1
 assert all(v['calls']==sum(calls.values()) and v['cold_calls']==cold for v in replay['proofs'])
 return dict(calls=calls,cold=cold,stream_sha256=sha(dest/'calls.jsonl.gz'),replay_sha256=sha(dest/'replay.json'))

def audit(root,job,spec):
 import ledger
 source=read(PARENT/'source_manifest.json');assert read(root/'source_binding.json')==source and read(root/'job.json')==job
 assert read(root/'extension_binding.json')==dict(spec=read(HERE/'extension_spec.json'),files_sha256=spec['extension_sha256'])
 summary=read(root/'summary.json');assert summary['status']=='complete_pending_api_recovery'
 environment=read(root/'environment.json');assert environment['distribution_version']=='1.2.0' and {n:v['sha256'] for n,v in environment['installed_wheels'].items()}==source['spec']['distribution']['wheels']
 results=[];streams=[];groups={};verified=[];sizes=[];times=[]
 for card in job['cards']:
  dest=root/'matches'/card['card_id'];assert read(dest/'card.json')==card
  binding=read(dest/'package_binding.json');assert binding['focal']==spec['bindings']['weights'][card['variant']] and binding['opponent']==spec['bindings']['opponents'][card['opponent']]
  assert ledger.bytes_under(dest)<=4*1024**2
  results.append(check(dest,card));streams.append(stream(dest));groups.setdefault(card['block_id'],[]).append((card,dest))
  raw=dest/'0/validation_results.json';detail,=read(raw)['details'].values()
  verified.append(dict(card,verified=True,error=None,score_contract='official_v120_raw_S_no_clipping',score=detail['scores'][card['color']],raw_result_sha256=sha(raw)))
  sizes.append(dict(card_id=card['card_id'],variant=card['variant'],opponent=card['opponent'],color=card['color'],case_bytes=ledger.bytes_under(dest)))
  times.append(dict(card_id=card['card_id'],**read(dest/'timing.json')))
 assert results==summary['completed']
 for block,values in groups.items():
  assert len(values)==3 and {c['variant'] for c,p in values}=={'R0','Ctrain','Pmix'} and [c['position'] for c,p in values]==[1,2,3]
  for name in ('initial_physics.json','initial_config.json'):
   assert all(read(p/name)==read(values[0][1]/name) for c,p in values),'scenario/config mismatch in '+block
  for field in ('cpu_identity','cpu_affinity','python_executable','seed'):
   assert all(read(p/'metrics.json')[field]==read(values[0][1]/'metrics.json')[field] for c,p in values),field
 return dict(status='all_raw_independently_verified',verified_matches=len(results),verified_three_arm_blocks=len(groups),strict_replays=len(results)*2,checks=results,streams=streams,
  sizes=sizes,times=times,verified_rows=verified,notebook_wall_seconds=read(root/'job_timing.json')['notebook_wall_seconds'],all_three_arm_initial_physics_config_CPU_equal=True,
  performance_samples_added=len(results) if job['phase']=='exploration' else 0)
