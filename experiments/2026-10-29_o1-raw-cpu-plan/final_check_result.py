"""実ZIP7戦用のraw得点とfactory込みCPU制限。標準ライブラリのみ。"""
import hashlib,json,math,sys
from pathlib import Path
from official_raw_result import verify_result

def check_result(dest,card):
    dest=Path(dest);result=json.loads((dest/'0/validation_results.json').read_bytes());m=json.loads((dest/'metrics.json').read_bytes())
    proof=verify_result(result)
    if result['own']!=card['color'] or m['card']!=card:raise ValueError('actual ZIP card differs')
    log=(dest/'match.log').read_text()
    if any(x in log for x in ('TimeOut','Traceback (most recent call last)','MemoryLimitExceed')):raise ValueError('actual ZIP match exception')
    if not m['includes_first_model_load'] or m['model_warmup'] or m['torch_threads']!=1:raise ValueError('cold CPU contract differs')
    if m['python_version'][:2]!=[3,10] or m['distribution_version']!='1.1.0' or m['seed']!=card['seed'] or len(set(m['cpu_affinity']))!=4:raise ValueError('version/seed/CPU contract differs')
    if type(m['peak_rss_bytes']) is not int or not 0<m['peak_rss_bytes']<7.5*1024**3:raise ValueError('actual ZIP RSS limit')
    for color in ('Red','Blue'):
        ordinary=m['team_action_seconds'][color];cold=m['first_factory_inclusive_seconds'][color]
        if not ordinary or len(ordinary)!=len(cold) or any(type(x) not in (int,float) or not math.isfinite(x) or not 0<=x<3 for x in ordinary+cold):raise ValueError('actual ZIP three-second limit')
    detail=next(iter(result['details'].values()))
    return dict(card=card,status='passed',scores=detail['scores'],diagnostic_schema=detail['diagnostics']['schema'],score_contract=proof['score_contract'],raw_result_sha256=hashlib.sha256((dest/'0/validation_results.json').read_bytes()).hexdigest(),max_action_seconds={c:max(m['team_action_seconds'][c]) for c in ('Red','Blue')},peak_rss_bytes=m['peak_rss_bytes'],end_reason=detail['endReason'],verification_python=list(sys.version_info[:3]),verification_executable=sys.executable)
