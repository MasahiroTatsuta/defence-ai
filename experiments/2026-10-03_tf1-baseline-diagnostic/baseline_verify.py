"""Baseline integrity and exact reference hashes; only elapsed timers excluded."""
import hashlib
import itertools
import json
import math
import re
from pathlib import Path

from fallback_verify import rows, check_match
from check_result import check_result
from trace_io import encoded

TIMING_FIELDS={'adapter_seconds','measurement_seconds'}


def project(value,file):
    if file=='fallback.jsonl.gz':
        assert TIMING_FIELDS<=value.keys()
        assert all(math.isfinite(value[k]) and value[k]>=0 for k in TIMING_FIELDS)
        return {k:v for k,v in value.items() if k not in TIMING_FIELDS}
    return value


def stream_hash(dest,file,limit=None):
    count=0;digest=hashlib.sha256()
    for row in itertools.islice(rows(Path(dest)/file),limit):
        digest.update(encoded(project(row,file))+b'\n');count+=1
    return dict(records=count,sha256=digest.hexdigest())


def verify_hashes(dest,anchors,prefix=False):
    for file,anchor in anchors.items():
        assert stream_hash(dest,file,anchor['records'] if prefix else None)==anchor,('reference stream mismatch',file,prefix)


def stable_result(result):
    return {k:result[k] for k in ('color','score','outcome','end_reason','action_calls')}


def match_elapsed(dest):
    matches=re.findall(r'Time elapsed: ([0-9.eE+\-]+)\[s\]',(Path(dest)/'match.log').read_text())
    assert len(matches)==1
    value=float(matches[0]);assert math.isfinite(value) and 0<value<1800
    return value


def reference_check(dest,result,spec):
    reference=spec['profile_reference'];dest=Path(dest)
    assert stable_result(result)==reference['result'], 'reference result mismatch'
    for file,h in reference['fixed_files_sha256'].items():
        assert hashlib.sha256((dest/file).read_bytes()).hexdigest()==h,('reference fixed file mismatch',file)
    verify_hashes(dest,reference['streams'])
    verify_hashes(dest,spec['failed_prefix']['streams'],prefix=True)
    return dict(exact_complete_replay=True,full_streams_sha256_matched=True,
        failed_prefix_matched=True,initial_rng_and_config_matched=True,
        excluded_fields={'fallback.jsonl.gz':sorted(TIMING_FIELDS)},reference_source=reference['source'])


def check_baseline(dest,card,spec):
    assert card['mode']=='baseline_full' and card['variant']=='A'
    assert not (Path(dest)/'profile.json').exists(), 'baseline must use the original unprofiled script'
    checked=dict(check_result(dest,card['color']),**check_match(dest,card,None))
    checked['reference_replay']=reference_check(dest,checked,spec)
    checked['simulator_match_elapsed_seconds']=match_elapsed(dest)
    return checked
