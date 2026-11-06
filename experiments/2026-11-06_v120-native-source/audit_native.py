"""Hostで全圧縮原票を再検査。ML/pickle/native実行なし。"""
import gzip,hashlib,importlib.util,json,math,sys
from pathlib import Path
from common import HERE,read,sha
sys.path.insert(0,str(HERE/'helpers'))
from codec import rows,digest
from check_result import check

def check_stream(dest):
 manifest=read(dest/'stream_manifest.json');h=hashlib.sha256();size=0;count=0
 with gzip.open(dest/'calls.jsonl.gz','rb') as f:
  for line in f:h.update(line);size+=len(line);count+=1
 assert manifest['completed'] and manifest['rows']==count and manifest['uncompressed_bytes']==size and manifest['uncompressed_sha256']==h.hexdigest()
 assert manifest['compressed_bytes']==(dest/'calls.jsonl.gz').stat().st_size
 it=iter(rows(dest/'calls.jsonl.gz'));header=next(it)
 assert header['kind']=='header' and len(header['factories'])==len(header['resets'])==2 and header['combined_team_call_order']
 names={v['module'] for v in header['factories']};assert names=={'SubmissionAgent','OpponentAgent'}
 assert all(all(r[k] for k in ('hidden_empty','model_is_none','rng_unchanged','mask_restored')) for r in header['resets'])
 previous=digest(header['initial_rng']);cold={name:0 for name in names};calls={name:0 for name in names}
 for row in it:
  if row['kind']=='external_rng':
   assert row['reason']=='RNG advanced outside recorded policy calls'
   previous=digest(row['state']);continue
  assert row['kind']=='step' and row['module'] in names
  assert row['rng_before']==previous,'combined team RNG chain broken'
  previous=row['rng_after'];cold[row['module']]+=int(row['cold']);calls[row['module']]+=1
  assert row['mask']['restored'] and row['mask']['entries']==row['mask']['exits']
  assert len(row['nn_sha256'])==64 and row['input'] is not None and row['action'] is not None
 assert all(n==1 for n in cold.values()) and all(n>0 for n in calls.values())
 replay=read(dest/'replay.json');assert replay['status']=='passed' and replay['input_sha256']==sha(dest/'calls.jsonl.gz')
 assert all(replay[k] is True for k in ('exact_actions_NN_hidden_RNG','combined_both_teams_order','lazy_model_and_reset_checked'))
 assert [v['mode'] for v in replay['proofs']]==['normal','measured'] and len({p['output_sha256'] for p in replay['proofs']})==1
 assert all(v['calls']==sum(calls.values()) and v['cold_calls']==cold and v['warm_reset_checked'] for v in replay['proofs'])
 return dict(calls=calls,rows=count,stream_sha256=sha(dest/'calls.jsonl.gz'),replay_sha256=sha(dest/'replay.json'))

def audit(root,job,source):
 assert read(root/'source_binding.json')==source and read(root/'job.json')==job
 summary=read(root/'summary.json');assert summary['status']=='complete_pending_api_recovery' and summary['performance_samples_added']==0
 assert read(root/'package_bindings.json')==dict(focal=source['spec']['bindings']['weights'],opponent=source['spec']['bindings']['opponents']['B26'])
 env=read(root/'environment.json');assert env['distribution_version']=='1.2.0'
 assert {n:v['sha256'] for n,v in env['installed_wheels'].items()}==source['spec']['distribution']['wheels']
 completed=[];streams=[]
 for card in job['cards']:
  dest=root/'matches'/card['card_id'];assert read(dest/'card.json')==card
  assert sum(p.stat().st_size for p in dest.rglob('*') if p.is_file())<=8*1024**2
  completed.append(check(dest,card));streams.append(check_stream(dest))
 assert completed==summary['completed']
 for i in range(0,len(job['cards']),2):
  a,b=job['cards'][i:i+2];assert [a['mode'],b['mode']]==['normal','measured'] and a['block_id']==b['block_id']
  left=root/'matches'/a['card_id'];right=root/'matches'/b['card_id']
  assert read(left/'initial_physics.json')==read(right/'initial_physics.json'),'initial physical state differs'
  # UUID並びを含むfull trajectory/勝敗の一致は要求しない。
  for key in ('cpu_identity','cpu_affinity','python_executable','seed'):
   assert read(left/'metrics.json')[key]==read(right/'metrics.json')[key],key
 return dict(status='all_raw_independently_verified',verified_matches=len(completed),strict_replays=len(streams)*2,checks=completed,streams=streams,
   initial_physics_equal_per_pair=True,normal_measured_episode_scores_not_equality_gate=True,performance_samples_added=0)
