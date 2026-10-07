"""Saved geometry only: compare Python3.10/3.12 arithmetic, no NN or Agent run."""
import copy
import gzip
import hashlib
import inspect
import itertools
import json
import math
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
CAMPAIGN=ROOT/'experiments/2026-10-07_ep2-execution'
sys.path.insert(0,str(CAMPAIGN))
from campaign_common import FROZEN,read,save,sha
sys.path.append(str(FROZEN/'helpers'))
import selection_probe
from ep2_verify import independent_decision


def sequential310(values,start=0):
    total=start
    for value in values:total+=value
    return total


def rows(path):
    with gzip.open(path,'rt') as f:
        for line in f:yield json.loads(line)


def changed_paths(a,b,path=''):
    if isinstance(a,dict):
        assert a.keys()==b.keys()
        return [v for k in a for v in changed_paths(a[k],b[k],path+'.'+k)]
    if isinstance(a,list):
        assert len(a)==len(b)
        return [v for i,(x,y) in enumerate(zip(a,b)) for v in changed_paths(x,y,path+f'[{i}]')]
    return [] if a==b else [path]


def main():
    assert sys.version_info[:2] in ((3,10),(3,12))
    namespace=dict(selection_probe.__dict__,sum=sequential310)
    exec(compile(inspect.getsource(selection_probe.choose),'frozen_probe#explicit_Python310_sum','exec'),namespace)
    reference=namespace['choose'];jobs=[];first=None;total=0;original_failures=0;float_differences=0;other_differences=0;sources={}
    for job in (1,2,3):
        run=next((CAMPAIGN/f'job{job:02d}/recovered/files').glob('cpu_ep2*'))
        match=next((run/'matches').glob('*_EP2_readonly'));count=failures=differences=0
        for f in (match/'ep2.jsonl.gz',match/'fallback.jsonl.gz'):sources[str(f.relative_to(ROOT))]=sha(f)
        for e,r in itertools.zip_longest(rows(match/'ep2.jsonl.gz'),rows(match/'fallback.jsonl.gz')):
            assert e is not None and r is not None and (e['time'],e['agent'],e['asset'])==(r['time'],r['agent'],r['asset'])
            m={k:r[k] for k in ('requested_index','candidates')};o=e['observation'];before=copy.deepcopy([m,o])
            wanted=reference(m,o);assert wanted==e['decision'],'saved Python310 geometry differs from explicit original sum'
            actual=selection_probe.choose(m,o);paths=changed_paths(wanted,actual)
            assert [m,o]==before
            if paths:
                differences+=1;float_differences+=len(paths)
                other_differences+=sum(not path.endswith('.range_rate_mps') for path in paths)
            try:independent_decision(m,o)
            except AssertionError as exc:
                assert str(exc)=='independent strict-closing geometry/rank differs'
                failures+=1
                if first is None:
                    escort=next(f for f in o['friends'].values() if f['initial_missiles']==0)
                    geometry=[]
                    for g in wanted['geometry']:
                        t=o['enemy_tracks'][g['index']];products=[(t['pos'][i]-escort['pos'][i])*(t['vel'][i]-escort['vel'][i]) for i in range(3)]
                        host=next(h for h in actual['geometry'] if h['index']==g['index'])
                        geometry.append(dict(index=g['index'],products=products,sequential_sum=sequential310(products),builtin_sum=sum(products),
                            distance_m=g['distance_m'],saved_range_rate_mps=g['range_rate_mps'],host_range_rate_mps=host['range_rate_mps'],
                            delta_mps=host['range_rate_mps']-g['range_rate_mps'],saved_hex=g['range_rate_mps'].hex(),host_hex=host['range_rate_mps'].hex(),
                            saved_closing=g['closing'],host_closing=host['closing']))
                    first=dict(job=job,time_s=e['time'],asset=e['asset'],changed_paths=paths,
                        saved_chosen_target=wanted['chosen_target'],host_chosen_target=actual['chosen_target'],geometry=geometry)
            count+=1
        jobs.append(dict(job=job,records=count,original_independent_failures=failures,host_decision_differences=differences))
        total+=count;original_failures+=failures
    if sys.version_info[:2]==(3,10):assert not original_failures and not float_differences and first is None
    else:
        assert first['job']==3 and first['time_s']==630.0 and first['asset']=='Blue/BlueF1'
        assert not jobs[0]['original_independent_failures'] and not jobs[1]['original_independent_failures'] and original_failures>0
        assert other_differences==0 and all(p.endswith('.range_rate_mps') for p in first['changed_paths'])
    name=f'numeric_python{sys.version_info.major}{sys.version_info.minor}.json'
    save(HERE/name,dict(status='diagnosis_complete',Python=sys.version.split()[0],jobs=jobs,records=total,
        original_independent_failures=original_failures,rate_fields_differing=float_differences,non_rate_fields_differing=other_differences,
        all_saved_decisions_equal_explicit_Python310_sum=True,first_failure=first,sources=sources,source_sha256=sha(Path(__file__)),
        only_saved_stdlib_geometry_no_Actor_NN_Ray_torch_pickle=True,failed195_promoted=False,
        Python_sum_reference='https://docs.python.org/3.12/library/functions.html#sum'))
    print('原票算術診断:',sys.version.split()[0],total,'判断、独立チェック不一致',original_failures,'NN/対戦/POST0。',flush=True)


if __name__=='__main__':main()
