"""旧版監視→固定票生成→初回2群→独立gateを一つのイベント駆動作業にする。"""
import json,os,subprocess,sys
from pathlib import Path
from common import HERE,ROOT
import initial_pair,prepare_release,prepare_route,route_pair,run_source,settle_pair,settle_route

def after_pair():
 intent=HERE/'route_pair_reservation.json';locks=lambda:set((HERE/'runs').glob('route_*/job01/post_once.lock'))
 if intent.exists():
  if not locks():raise RuntimeError('route pair reserved without POST; inspection required')
  route_pair.monitor_and_gate()
 else:
  settle_pair.settle()
  if not (HERE/'route_release.json').exists():prepare_route.build()
  before=locks();failure=None
  try:
   posted=route_pair.post_pair()
   if not posted:raise RuntimeError('route POST produced no attempts')
  except Exception as exc:failure=exc
  if locks()-before:route_pair.monitor_and_gate()
  if failure is not None:raise failure
 settle_route.settle()
 sys.path.insert(0,str(ROOT/'experiments/2026-11-02_pmix-gpu2-release'))
 from build_main_input_binding import build
 build()
 print(json.dumps({'status':'attention_required','stage':'main_training','reason':'orchestration_not_yet_connected'}),flush=True)
 raise RuntimeError('main training orchestration not connected')

def main():
 awake=subprocess.Popen(['caffeinate','-dimsu','-w',str(os.getpid())]) if sys.platform=='darwin' else None
 try:
  # 正常待機と全旧版回収は30秒script内。終端までモデルの定期起床は不要。
  run_source.main(keep_awake=False)
  if not (HERE/'source_gate.json').is_file():raise RuntimeError('aggregate Source gate missing after monitoring')
  intent=HERE/'initial_pair_reservation.json';locks=lambda:set((HERE/'runs').glob('initial_*/job01/post_once.lock'))
  if intent.exists():
   if not locks():raise RuntimeError('pair reserved without POST; inspection required')
   initial_pair.monitor_and_gate(keep_awake=False)
   after_pair()
  if not (HERE/'release.json').exists():prepare_release.build()
  before=locks();failure=None
  try:
   posted=initial_pair.post_pair()
   if not posted:raise RuntimeError('initial POST produced no attempts')
  except Exception as exc:failure=exc
  # POST受付不明でも、原本がある場合は先に全版監視・回収へ移る。
  if locks()-before:
   initial_pair.monitor_and_gate(keep_awake=False)
  if failure is not None:raise failure
  after_pair()
 finally:
  if awake:awake.terminate();awake.wait()

if __name__=='__main__':
 try:main()
 except Exception as exc:
  print(json.dumps({'status':'attention_required','stage':'pipeline_supervisor','error_type':type(exc).__name__}),flush=True)
  sys.exit(1)
