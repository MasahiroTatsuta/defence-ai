"""Fixed Python3.10 raw checks; no simulator, model load or new forward."""
import sys
if sys.version_info[:2] != (3,10):
    raise RuntimeError('EP2 raw checker requires fixed Python 3.10')
import hashlib
import json
import math
import os
import resource
import time
from pathlib import Path

def reject(value):raise ValueError('nonfinite JSON: '+value)
def finite_float(value):
    number=float(value)
    if not math.isfinite(number):reject(value)
    return number
def load(path):return json.loads(Path(path).read_text(),parse_constant=reject,parse_float=finite_float)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def main():
    assert len(sys.argv)==3
    request_path,response_path=map(Path,sys.argv[1:]);request=load(request_path)
    start=time.monotonic();here=Path(__file__).resolve().parent
    response=dict(status='failed',request_sha256=sha(request_path),Python=sys.version.split()[0],executable=sys.executable,
        helper_sha256={p.name:sha(p) for p in here.glob('*.py')},result=None)
    try:
        from ep2_verify import check_match,diagnostic_pair,performance_pair
        mode=request['mode']
        if mode=='match':
            assert set(request)=={'mode','dest','row'}
            result=check_match(Path(request['dest']),request['row'])
        elif mode=='diagnostic_pair':
            assert set(request)=={'mode','a','b','condition','anchor','phase'}
            result=diagnostic_pair(Path(request['a']),Path(request['b']),request['condition'],Path(request['anchor']),request['phase'])
        else:
            assert mode=='performance_pair' and set(request)=={'mode','a','b'}
            result=performance_pair(Path(request['a']),Path(request['b']))
        response.update(result=result,status='passed')
    except Exception as exc:
        response.update(exception_type=type(exc).__name__,reason=str(exc));raise
    finally:
        response.update(elapsed_seconds=time.monotonic()-start,
            peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if sys.platform=='darwin' else 1024),
            cpu_affinity=sorted(os.sched_getaffinity(0)) if hasattr(os,'sched_getaffinity') else None)
        if response['peak_rss_bytes']>=7.5*1024**3 or response['elapsed_seconds']>600:
            response.update(status='failed',reason='checker resource limit')
        response_path.write_text(json.dumps(response,allow_nan=False,ensure_ascii=False,indent=2)+'\n')
    assert response['status']=='passed'
if __name__=='__main__':main()
