"""Pmix最初のPOSTからの全工程時計と、戻さないCPU段階時計。"""
from datetime import datetime,timezone,timedelta
from common import HERE,ROOT,read,save,sha

def deadline(stage,now=None,*,activate=False):
 now=now or datetime.now(timezone.utc);clock=read(HERE/'pipeline_clock.json');protocol=read(HERE/'protocol.json')
 if sha(HERE/'pipeline_clock.json')!=protocol['pipeline_clock_sha256'] or sha(ROOT/clock['origin_post_lock'])!=clock['origin_post_lock_sha256']:raise ValueError('whole-pipeline clock changed')
 cpu=HERE/'cpu_scope_clock.json'
 if not cpu.exists() and activate:save(cpu,dict(started_utc=now.isoformat(),deadline_utc=(now+timedelta(hours=150)).isoformat()))
 cpu_end=datetime.fromisoformat(read(cpu)['deadline_utc']) if cpu.exists() else now+timedelta(hours=150)
 return min(now+timedelta(hours=clock['stage_hours'][stage]),datetime.fromisoformat(clock['overall_deadline_utc']),cpu_end)
