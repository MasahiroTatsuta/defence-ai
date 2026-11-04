"""固定3時間のPmix本学習1群。公開・起動ゲートは別途必要。"""
import json,math,os,sys,time
from pathlib import Path

def validate_config(cfg,selected):
 if selected not in ('Ctrain','Pmix'):raise ValueError('unknown main role')
 pool=cfg['pool'];learner=cfg['train_args']['Learner'];mm=cfg['match_maker_args']
 if pool['arm']!=selected or pool['mode']!='main' or pool['seed']!=27812000 or pool['max_issued']!=2048 or pool.get('route_index_offset',0)!=0:raise ValueError('main schedule/seed differs')
 if mm['pool']!=pool or mm['seed']!=27812000:raise ValueError('matchmaker seed/pool differs')
 if learner['time_limit']!=10800 or learner['actor_return_weight']!=1 or learner['num_gpus']!=1 or learner['epochs']!=-1 or learner['worker']['num_parallel']!=2:raise ValueError('main learner conditions differ')

def validate_report(report,end):
 if report.get('normal_shutdown') is not True or end.get('normal_shutdown') is not True or report.get('replay',{}).get('untrainable_records')!=0:raise ValueError('incomplete shutdown/replay')
 if type(report.get('issued_matches')) is not int or report.get('completed_matches')!=report['issued_matches'] or report['completed_matches']<16 or type(report.get('optimizer_updates')) is not int or report['optimizer_updates']<1000 or type(report.get('epoch')) is not int or report['epoch']<3 or type(report.get('elapsed_seconds')) not in (int,float) or not math.isfinite(report['elapsed_seconds']) or report['elapsed_seconds']<10800:raise ValueError('main duration/matches/updates/epochs below fixed minimum')
 if report.get('gpu_uuid') in (None,'','None'):raise ValueError('GPU UUID missing')

def run_arm(runtime,out,deadline,arm_runner,selected):
 if sys.platform!='linux' or sys.version_info[:2]!=(3,10):raise RuntimeError('Kaggle Linux Python3.10 only')
 runtime,out=Path(runtime),Path(out);folder=out/'main'/selected;folder.mkdir(parents=True,exist_ok=False)
 text=(runtime/'main'/selected/'config.json').read_text().replace('{OUT}',str(out)).replace('{RUNTIME}',str(runtime));cfg=json.loads(text);validate_config(cfg,selected)
 from o1_initial_binding import validate_initial_binding
 validate_initial_binding(cfg,str(runtime/'initial/model.pth'))
 (folder/'config.json').write_text(text)
 if deadline-time.monotonic()<11220+300:raise TimeoutError('insufficient time for full 3h plus drain and CPU check')
 env=dict(os.environ,POOL_ARM_DIR=str(folder),POOL_TEACHER_ARM='Ctrain',H4_DIAGNOSTIC_DIR=str(folder/'numeric_diagnostics'))
 arm_runner([sys.executable,'-B',str(runtime/'helpers/launch_arm.py'),str(folder/'config.json')],folder/'training.log',cwd=runtime/'repo',env=env,timeout=11220,deadline=deadline-300)
 report=json.loads((folder/'arm_report.json').read_bytes());end=json.loads((folder/'process_end.json').read_bytes());validate_report(report,end)
 return {'status':'main_finished_not_independently_verified','gpu_uuid':report['gpu_uuid'],'role':selected,'performance_samples_added':0}

if __name__=='__main__':raise RuntimeError('PREPARATION ONLY: all-route gate and main release are not connected')
