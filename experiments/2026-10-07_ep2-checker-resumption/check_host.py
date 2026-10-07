"""Notebook host only orchestrates the fixed interpreter; stdlib JSON/SHA."""
import hashlib
import json
import math
from pathlib import Path

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def reject(value):raise ValueError('nonfinite JSON: '+value)
def finite_float(value):
    number=float(value)
    if not math.isfinite(number):reject(value)
    return number
def validate_receipt(request_path,response_path,python,helpers,expected,linux=True):
    request=json.loads(Path(request_path).read_text(),parse_constant=reject,parse_float=finite_float)
    response=json.loads(Path(response_path).read_text(),parse_constant=reject,parse_float=finite_float)
    assert response['status']=='passed' and response['Python'].split('.')[:2]==['3','10']
    assert response['executable']==python and response['request_sha256']==sha(request_path)
    assert 0<response['elapsed_seconds']<=600 and 0<response['peak_rss_bytes']<7.5*1024**3
    if linux:assert response['cpu_affinity']==[0,1,2,3]
    assert all(response['helper_sha256'][n]==h for n,h in expected.items())
    assert isinstance(response['result'],dict)
    return response['result']

def run_check(request,stem,python,helpers,runner,deadline,cwd,env,expected,linux=True):
    stem=Path(stem);stem.parent.mkdir(parents=True,exist_ok=True)
    req=stem.with_suffix('.request.json');res=stem.with_suffix('.response.json');log=stem.with_suffix('.log')
    assert not any(p.exists() for p in (req,res,log)), 'checks are single-use'
    req.write_text(json.dumps(request,allow_nan=False,ensure_ascii=False,indent=2)+'\n')
    elapsed=runner([python,str(helpers/'check_worker.py'),str(req),str(res)],log,
        timeout=600,deadline=deadline,cwd=cwd,env=env)
    result=validate_receipt(req,res,python,helpers,expected,linux=linux)
    receipt=dict(request=str(req.relative_to(stem.parent.parent)),response=str(res.relative_to(stem.parent.parent)),
        log=str(log.relative_to(stem.parent.parent)),request_sha256=sha(req),response_sha256=sha(res),log_sha256=sha(log),
        mode=request['mode'],elapsed_seconds=elapsed,checker_timeout_seconds=600)
    return result,receipt
