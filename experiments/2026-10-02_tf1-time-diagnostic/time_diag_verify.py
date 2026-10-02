"""Diagnostic integrity and exclusive timing. Standard library only."""
import hashlib
import itertools
import json
import math
from pathlib import Path

from fallback_verify import rows, check_match, pair_check
from check_result import check_result
from trace_io import encoded


def read(p):return json.loads(Path(p).read_text())


def project(value,file):
    if file=='fallback.jsonl.gz':value={k:v for k,v in value.items() if k!='adapter_seconds'}
    return value


def prefix_check(dest,anchors):
    checked={}
    assert hashlib.sha256((Path(dest)/'rng_initial.json').read_bytes()).hexdigest()==anchors['rng_initial_sha256']
    for file,expected in anchors['streams'].items():
        digest=hashlib.sha256();count=0
        for row in itertools.islice(rows(Path(dest)/file),expected['records']):
            digest.update(encoded(project(row,file))+b'\n');count+=1
        assert count==expected['records'] and digest.hexdigest()==expected['sha256'],('failed prefix mismatch',file)
        checked[file]=count
    return dict(matched=True,records_checked=checked,failed_run_promoted_to_complete=False)


def check_trial(dest,card,spec):
    checked=dict(check_result(dest,card['color']),**check_match(dest,card,None))
    checked['failed_prefix']=prefix_check(dest,spec['failed_prefix'])
    if card['mode']=='profiled_full':
        profile=read(Path(dest)/'profile.json')
        assert profile['completed'] and profile['final'] and profile['active_sections']==[]
        assert profile['environment_steps']==checked['trace']['steps']
        assert 0<profile['elapsed_seconds']<spec['match_timeout_seconds']
        assert 0<profile['peak_rss_bytes']<7.5*1024**3
        for values in profile['sections'].values():
            assert type(values['calls']) is int and values['calls']>=0
            assert all(math.isfinite(v) and v>=0 for k,v in values.items() if k!='calls')
            assert values['exclusive_wall_seconds']<=values['wall_seconds']+1e-8
            assert values['exclusive_cpu_seconds']<=values['cpu_seconds']+1e-8
        total=sum(v['exclusive_wall_seconds'] for v in profile['sections'].values())
        assert total<=profile['elapsed_seconds']+1e-7
        checked['timing']=dict(profile=profile,accounted_exclusive_wall_seconds=total,
            other_unattributed_seconds=profile['elapsed_seconds']-total,
            note='exclusiveを合計。inclusiveは入れ子なので合計しない。記録有無の因果差ではない。')
    else:
        assert not (Path(dest)/'profile.json').exists()
    return checked


def check_replay(a,b):
    return dict(pair_check(a,b),exact_complete_replay=True)
