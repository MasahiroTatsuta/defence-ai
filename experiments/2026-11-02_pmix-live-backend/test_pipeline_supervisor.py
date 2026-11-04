"""旧回収→release→初回→監視の順序と未完成後続の停止を模擬検査。"""
import sys,tempfile,types
from pathlib import Path
import pipeline_supervisor as p
old_platform=sys.platform;sys.platform='synthetic'
try:
 for variant in ('missing_source','success','post_unknown'):
  with tempfile.TemporaryDirectory() as d:
   p.HERE=Path(d);events=[]
   def source(**kwargs):
    events.append('source')
    if variant!='missing_source':(p.HERE/'source_gate.json').write_text('{}')
   def prepare():events.append('prepare');(p.HERE/'release.json').write_text('{}')
   def post():
    events.append('post');lock=p.HERE/'runs/initial_synthetic/job01/post_once.lock';lock.parent.mkdir(parents=True);lock.write_text('synthetic')
    if variant=='post_unknown':raise OSError('synthetic')
    return [str(lock.parent.parent)]
   def monitor(**kwargs):events.append('monitor_gate')
   def settle():events.append('settle')
   def prepare_route():events.append('prepare_route');(p.HERE/'route_release.json').write_text('{}')
   def route_post():
    events.append('route_post');lock=p.HERE/'runs/route_synthetic/job01/post_once.lock';lock.parent.mkdir(parents=True);lock.write_text('synthetic');return [str(lock.parent.parent)]
   def route_monitor():events.append('route_gate')
   def route_settle():events.append('route_settle')
   sys.modules['build_main_input_binding']=types.SimpleNamespace(build=lambda:events.append('main_input_binding'))
   sys.modules['main_supervisor']=types.SimpleNamespace(main=lambda:events.append('main_pipeline'))
   p.run_source=types.SimpleNamespace(main=source);p.prepare_release=types.SimpleNamespace(build=prepare);p.initial_pair=types.SimpleNamespace(post_pair=post,monitor_and_gate=monitor);p.settle_pair=types.SimpleNamespace(settle=settle)
   p.prepare_route=types.SimpleNamespace(build=prepare_route);p.route_pair=types.SimpleNamespace(post_pair=route_post,monitor_and_gate=route_monitor)
   p.settle_route=types.SimpleNamespace(settle=route_settle)
   if variant=='success':p.main()
   else:
    try:p.main();raise AssertionError('failed source/POST reported success')
    except (RuntimeError,OSError):pass
   if variant=='missing_source':assert events==['source']
   elif variant=='post_unknown':assert events==['source','prepare','post','monitor_gate']
   else:assert events==['source','prepare','post','monitor_gate','settle','prepare_route','route_post','route_gate','route_settle','main_input_binding','main_pipeline']
finally:sys.platform=old_platform
print('supervisor: Source → initial gate → settlement → route gate → main pipeline; failed POST still fully monitored')
