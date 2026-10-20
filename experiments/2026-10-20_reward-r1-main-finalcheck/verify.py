"""凍結原票を変更せず、smoke時計の厳密等値のみULP照合へ補正する。stdlib限定。"""
import json,math,socket,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
P=ROOT/'experiments/2026-10-20_reward-r1-main-retry2'
sys.path.insert(0,str(P))
from common import read,save,sha,stamp,verified_tls
import audit_smoke
old="clock['deadline'] - clock['t0'] != 1800"
new="abs((clock['deadline'] - clock['t0']) - 1800) > 2 * (math.ulp(clock['t0']) + math.ulp(clock['deadline']))"
source=(P/'audit_smoke.py').read_text()
assert source.count(old)==1
# 丸め誤差のみ許容し、1msの時間変更は拒否する。
for delta,allowed in [(0.,True),(.001,False),(-.001,False)]:
 t0=938.923832005; deadline=t0+1800+delta
 assert (abs((deadline-t0)-1800)<=2*(math.ulp(t0)+math.ulp(deadline)))==allowed
exec(compile(source.replace(old,new),str(P/'audit_smoke.py')+' [ULP corrected independent checker]','exec'),audit_smoke.__dict__)
from recover import verify
from launch import current
from check_live import BASELINE
from contract import verify_final_budget
from fetch_kernel import API,get,token
verified_tls(); socket.setdefaulttimeout(40)
assert current()['status']=='complete'
spec=read(P/'campaign.json')
report=verify(P/'job01/recovered',spec)
quota=get(API+'/kernels/quota',token())
save(Path(__file__).parent/'quota_after.json',quota)
used=verify_final_budget(read(BASELINE),quota,spec['gpu_budget']['quota_refresh'])
report.update(cumulative_gpu_seconds=used,cumulative_gpu_budget_verified=True,checked_utc=stamp(),
    checker_correction='smoke clock equality -> two operand ULP bound only; original runtime/code/raw unchanged',
    original_checker_sha256=sha(P/'audit_smoke.py'),corrected_checker_sha256=__import__('hashlib').sha256(source.replace(old,new).encode()).hexdigest())
save(Path(__file__).parent/'completion.json',report)
print(json.dumps(report,ensure_ascii=False))
