"""同一seed/陣営の2回を比較する。時間/RSSは再現性比較から除外する。"""
import json
from pathlib import Path


def read(path):
    return json.loads(Path(path).read_text())


def compare(first, second):
    a,b = [read(Path(p)/'trace_manifest.json') for p in (first,second)]
    assert a['completed'] and b['completed'] and a['steps'] > 0 and b['steps'] > 0
    keys = ('frames','steps','trace_sha256','initial_state_sha256','config_sha256')
    differences = [k for k in keys if a[k] != b[k]]
    ra,rb = [read(Path(p)/'0/validation_results.json') for p in (first,second)]
    for key in ('own','status','win','loss','draw'):
        if ra[key] != rb[key]: differences.append('result/'+key)
    da,db = [next(iter(r['details'].values())) for r in (ra,rb)]
    for key in ('scores','endReason','spentTime','numAlives','launchedMissilesAll','hitCounts','step_count'):
        if da[key] != db[key]: differences.append('detail/'+key)
    if read(Path(first)/'rng_initial.json') != read(Path(second)/'rng_initial.json'):
        differences.append('rng_initial')
    return dict(matched=not differences, differences=differences, first=str(first),second=str(second))
