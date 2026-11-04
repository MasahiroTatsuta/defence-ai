"""main予約→POST→全回収→独立gate→精算と受付不明時の回収を模擬検査。"""
import sys,tempfile,types
from pathlib import Path
import main_supervisor as p
sys.platform='synthetic'
for unknown in (False,True):
 with tempfile.TemporaryDirectory() as tmp:
  p.HERE=Path(tmp);events=[]
  def prepare():events.append('prepare');(p.HERE/'main_release.json').write_text('{}')
  def post():
   events.append('reserve_post');q=p.HERE/'runs/main_synthetic/job01/post_once.lock';q.parent.mkdir(parents=True);q.write_text('synthetic')
   if unknown:raise OSError('unknown acceptance')
   return ['synthetic']
  def gate():events.append('recover_all_main_gate')
  def settle():events.append('settle');return {'main_gate_sha256':'synthetic','reported_gpu_usage_seconds':'25000'}
  p.prepare_main=types.SimpleNamespace(build=prepare);p.main_pair=types.SimpleNamespace(post_pair=post,monitor_and_gate=gate);p.settle_main=types.SimpleNamespace(settle=settle)
  if unknown:
   try:p.main();raise AssertionError('unknown POST reported success')
   except OSError:pass
   assert events==['prepare','reserve_post','recover_all_main_gate'] and not (p.HERE/'main_completion.json').exists()
  else:
   p.main();assert events==['prepare','reserve_post','recover_all_main_gate','settle'] and (p.HERE/'main_completion.json').exists()
print('main supervisor: uncertain POST still monitored; successful recovery/gate/settlement required for completion')
