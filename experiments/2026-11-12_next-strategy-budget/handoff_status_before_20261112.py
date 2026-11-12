#!/usr/bin/env python3
"""引き継ぎの読取り専用preflight。stdlibのみ、ネットワーク/ML/POST/書込みなし。"""
import argparse
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
NATIVE=ROOT/'experiments/2026-11-06_v120-native-source'
PERF=ROOT/'experiments/2026-11-06_v120-resource-performance'
ARTIFACTS={
 'submissions/learnerr0_e30_20261105_ready.zip':'62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13',
 'experiments/2026-11-06_v120-native-source/v120_native_source.zip':'2b3278da759ffcf47918ff19b2ced589b446e33d5fa7789408df89c457cd69f2',
 'experiments/2026-11-06_v120-resource-performance/artifacts/v120_resource30_exploration240_20261107_review.zip':'4acfbf01c063a1e22442be3a56b4e3f8e41f4ea867647d84803083e69afc3118',
 'zip_data/simulator_dist_v1.2.0.zip':'5dbb73bb23f0e54cb33da6b42d5986ce13f72b64c60dc913581b1e9b18fff4bc',
}

def read(p):return json.loads(p.read_bytes())
def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
 return h.hexdigest()

def inspect(verify_local=False):
 result={'checked_utc':datetime.now(timezone.utc).isoformat(),'read_only':True,'network_used':False,'ML_imported':any(n.split('.')[0] in ('torch','numpy','ray','ASRCAISim1') for n in sys.modules)}
 issues=[]
 try:
  closure=read(PERF/'closure.json');done=read(PERF/'completion.json');native=read(NATIVE/'completion.json');nclosure=read(NATIVE/'closure.json')
  for field,name in [('completion_sha256','completion.json'),('independent_verification_sha256','independent_performance_verification.json'),('budget_settlement_sha256','actual_budget_settlement.json'),('final_service_state_sha256','final_service_state.json')]:
   if sha(PERF/name)!=closure[field]:issues.append('完了票SHA不一致: '+name)
  if sha(NATIVE/'completion.json')!=nclosure['completion_sha256']:issues.append('native完了票SHA不一致')
  if done['status']!='resource30_and_exploration240_all_recovered_verified' or done['resource_matches']!=30 or done['exploration_matches']!=240:issues.append('資源/探索の完了状態が想定と異なる')
  if native['verified_matches']!=12 or native['strict_replays']!=24:issues.append('native qualificationが未完')
  selection=read(PERF/'selection_freeze.json')
  if selection['status']!='keep_R0' or selection['candidate'] is not None:issues.append('R0維持の固定票が想定と異なる')
  clock=read(PERF/'clock.json');deadline=datetime.fromisoformat(clock['deadline_utc'])
  result.update(selection='R0',resource_matches=30,exploration_matches=240,native_matches=12,confirmation540_started=False,actual_v120_ZIP7_completed=False,
    overall_deadline_utc=clock['deadline_utc'],overall_clock_expired=datetime.now(timezone.utc)>=deadline,
    next_work='R0の新版実ZIP7戦の接続、または追加学習低下の読取り診断',
    reserved_bytes=closure['retention']['reserved_bytes'],cap_bytes=closure['retention']['cap_bytes'],GPU_spent_seconds='64219.225',GPU_cap_seconds=79200)
 except (OSError,KeyError,ValueError) as exc:issues.append('完了票の不足または読取り不可: '+type(exc).__name__)
 result['local_artifacts']=[]
 for name,pin in ARTIFACTS.items():
  p=ROOT/name;entry={'path':name,'exists':p.is_file()}
  if p.is_file():
   entry['bytes']=p.stat().st_size
   if verify_local:
    entry['SHA_verified']=sha(p)==pin
    if not entry['SHA_verified']:issues.append('ローカル成果物SHA不一致: '+name)
  elif verify_local:issues.append('ローカル専用成果物が不足: '+name)
  result['local_artifacts'].append(entry)
 state=ROOT/'experiments/2026-11-02_pmix-live-backend/detached_monitor_state.json'
 try:
  s=read(state);result['legacy_CPU_watch']={k:s.get(k) for k in ('status','last_poll_utc','scope')}
 except (OSError,ValueError):result['legacy_CPU_watch']={'status':'local_state_missing; terminal not assumed'}
 try:
  ps=subprocess.run(['ps','-ax','-o','pid=,args='],capture_output=True,text=True,timeout=10,check=True)
  result['legacy_watch_PIDs']=[line.split()[0] for line in ps.stdout.splitlines() if 'python' in line and 'watch_detached_cpu.py' in line]
 except (OSError,subprocess.SubprocessError):result['legacy_watch_PIDs']='unverified'
 result['issues']=issues;result['status']='passed' if not issues else 'needs_attention'
 result['verification_scope']='small immutable completion receipts and optional four local SHA; not all raw-files/native compatibility'
 return result

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--verify-local',action='store_true',help='主要4ローカル成果物のSHAも照合。不足時は終了コード2。')
 args=parser.parse_args();r=inspect(args.verify_local);print(json.dumps(r,ensure_ascii=False,indent=2));return 0 if r['status']=='passed' else 2

if __name__=='__main__':raise SystemExit(main())
