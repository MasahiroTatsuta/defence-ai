"""同条件反復と保存版4基準を厳密比較。時間/RSSだけ比較外。"""
import hashlib
from pathlib import Path
from compare_trace import compare,read


def baseline_check(dest,expected):
    dest=Path(dest);trace=read(dest/'trace_manifest.json')
    for key in ('frames','steps','trace_sha256','initial_state_sha256','config_sha256'):
        assert trace[key]==expected['trace'][key],f'baseline trace changed: {key}'
    assert hashlib.sha256((dest/'rng_initial.json').read_bytes()).hexdigest()==expected['rng_sha256']
    result=read(dest/'0/validation_results.json')
    assert {k:result[k] for k in ('own','status','win','loss','draw')}==expected['result']
    detail=next(iter(result['details'].values()))
    assert {k:v for k,v in detail.items() if k!='finishedTime'}==expected['detail']
    return True


def pair_check(a,b):
    result=compare(a,b)
    x,y=[read(Path(p)/'decision_manifest.json') for p in (a,b)]
    assert x['completed'] and y['completed']
    for key in ('variant','frames','sha256','policy_calls','return_actions','changed_actions','mws_priority_actions','canonicalization_version'):
        if x[key]!=y[key]:result['differences'].append('decision/'+key)
    result['matched']=not result['differences']
    return result
