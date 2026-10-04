"""Full original checks plus independently read actor-visible UUID exclusions."""
import ast
import copy
import inspect
import itertools
import math
from pathlib import Path
import fallback_verify as original
from fallback_verify import read, rows, checked_rows
from check_outputs import check_outputs, check_pair
from compare_trace import compare
from shared_core import valid_uuid


def internal_variant(mode):
    assert mode in ('A','TF1','TF1S','TF2')
    return 'A' if mode=='A' else 'TF1'


def shared_rows(dest, mode):
    manifest = read(Path(dest)/'shared_manifest.json')
    assert manifest['completed'] and manifest['mode']==mode
    assert manifest['original_instrumentation_variant']==internal_variant(mode)
    assert manifest['original_id_tables_unchanged']
    assert manifest['maximum_cached_missile_age_seconds']==1.
    assert 0 <= manifest['max_collection_seconds'] <= .25
    if mode=='TF1':
        assert not manifest['enabled'] and not manifest['streams']
        return {},dict(records=0,dead_source_live_missiles=0,physical_missing_from_cache=0)
    assert manifest['enabled'] and len(manifest['streams'])==1
    stream=manifest['streams'][0]
    assert stream['file']=='shared_missiles.jsonl.gz'
    recorded=list(checked_rows(Path(dest)/stream['file'],stream))
    lookup={(r['time'],r['actor']):r for r in recorded}
    assert len(lookup)==len(recorded)
    physical=iter(rows(Path(dest)/'trace.jsonl.gz'));previous=next(physical)['state']
    used=set();dead=missing=0;raw_mapping={};track_ids=read(Path(dest)/'track_ids.json')
    for frame,normal in itertools.zip_longest(physical,rows(Path(dest)/'decisions.jsonl.gz')):
        assert frame is not None and normal is not None
        for name,n in normal['agents'].items():
            key=(normal['time'],name);r=lookup[key];used.add(key)
            assert r['mode']==mode and r['asset']==n['observation']['parent']
            assert r['time']==previous['time'] and r['maximum_age_seconds']==1.
            sources={s['asset']:s for s in r['sources']}
            assert len(sources)==5 and sources.keys()==n['observation']['friends'].keys()
            msls=r['missiles'];assert len({m['missile'] for m in msls})==len(msls)
            physical_live={k:v for k,v in previous['missiles'].items()
                if k.startswith(r['asset'].split('/')[0]+'/') and v['alive']}
            assert {m['missile'] for m in msls}<=physical_live.keys(), 'received cache has stale/nonexistent live missile'
            missing+=len(physical_live.keys()-{m['missile'] for m in msls})
            for source,s in sources.items():
                assert s['alive']==previous['fighters'][source]['alive']
                assert s['live_launched_missiles']==sum(m['source']==source for m in msls)
            for m in msls:
                assert m['alive'] is True and m['has_launched'] is True
                assert m['source'] in sources and m['missile'].startswith(m['source']+'/')
                assert m['source_alive']==sources[m['source']]['alive']
                dead+=not m['source_alive']
                assert m['target']['truth']==physical_live[m['missile']]['target']['truth']
                assert -1e-8<=m['age_seconds']<=1.+1e-8
                assert m['motion_time']['timeSystem']=='TT'
                assert math.isclose(r['cache_time_tt']-m['motion_time']['value'],m['age_seconds'],abs_tol=1e-8)
                raw=m['raw_target_uuid'];assert raw.startswith('UUID:');valid_uuid(raw[5:])
                assert track_ids[raw[5:]]==m['target']['truth'], 'raw received target UUID mapping differs from saved IDs'
                assert raw_mapping.setdefault(raw,m['target']['truth'])==m['target']['truth']
            assert [c['target_truth'] for c in r['candidates']]==[t['truth'] for t in n['observation']['enemy_tracks']]
            for i,c in enumerate(r['candidates']):
                assert c['index']==i and c['raw_target_uuid'].startswith('UUID:')
                valid_uuid(c['raw_target_uuid'][5:])
                assert track_ids[c['raw_target_uuid'][5:]]==c['target_truth']
                assert raw_mapping.setdefault(c['raw_target_uuid'],c['target_truth'])==c['target_truth']
        previous=frame['state']
    assert used==lookup.keys()
    return lookup,dict(records=len(lookup),dead_source_live_missiles=dead,physical_missing_from_cache=missing,
        received_uuid_valid=True,received_targets_physical_crosscheck=True)


def make_inspector():
    source=inspect.getsource(original.inspect)
    old="engaged = {m['target']['truth'] for m in msls}"
    assert source.count(old)==1
    source=source.replace(old,"engaged = {m['target']['truth'] for m in (_received[(r['time'], name)]['missiles'] if _candidate else msls)}")
    tree=ast.parse(source);ns=dict(original.__dict__)
    exec(compile(tree,'shared_verify#received-exclusion-only','exec'),ns)
    return ns


def check_match(dest,row):
    mode=row['variant'];legacy=dict(row,variant=internal_variant(mode))
    checked=check_outputs(Path(dest),legacy)
    received,shared=shared_rows(dest,mode)
    ns=make_inspector();ns.update(_received=received,_candidate=mode=='TF2')
    checked['fallback']=ns['inspect'](dest,legacy,checked)
    if mode!='TF1':
        own_rows=rows(Path(dest)/'fallback.jsonl.gz')
        for r in own_rows:
            received_row=received[(r['time'],r['agent'])]
            assert received_row['rng_before_sha256']==r['rng_before_sha256']
            all_msls={m['missile']:m['target']['truth'] for m in received_row['missiles']}
            assert all(all_msls.get(m['missile'])==m['target']['truth'] for m in r['own_observed_missiles'])
    metrics=read(Path(dest)/'metrics.json');mf=read(Path(dest)/'shared_manifest.json')
    times=metrics['team_action_seconds'][row['color']]
    collection=metrics['shared_step_collection_seconds']
    assert collection==mf['step_collection_seconds'] and len(collection)==len(times)
    adapter=metrics['candidate_step_adapter_seconds']
    conservative=[a+b+c for a,b,c in zip(times,adapter,collection)]
    assert conservative and all(math.isfinite(x) and 0<=x<3 for x in conservative)
    assert all(math.isfinite(x) and 0<=x<=1 for x in collection)
    shared['max_conservative_action_seconds']=max(conservative)
    checked['shared']=shared
    return checked


def equal_full(a,b):
    """Every original field except exactly the two predeclared wall-clock values."""
    a,b=Path(a),Path(b)
    assert check_pair(a,b)
    assert compare(a,b)['matched']
    for file in ('trace.jsonl.gz','decisions.jsonl.gz','weapon_pipeline.jsonl.gz','fallback.jsonl.gz'):
        for x,y in itertools.zip_longest(rows(a/file),rows(b/file)):
            assert x is not None and y is not None,('full replay length',file)
            if file=='fallback.jsonl.gz':
                x.pop('adapter_seconds');y.pop('adapter_seconds')
                x.pop('measurement_seconds');y.pop('measurement_seconds')
            assert x==y,('full replay mismatch',file)
    for file in ('coordinate_ids.json','decision_coordinate_ids.json','fallback_coordinate_ids.json'):
        assert reference_structure(read(a/file))==reference_structure(read(b/file)),('original reference structure changed',file)
    assert track_structure(read(a/'track_ids.json'))==track_structure(read(b/'track_ids.json')), 'track label set changed'
    x,y=[read(p/'0/validation_results.json') for p in (a,b)]
    assert {k:x[k] for k in ('own','status','win','loss','draw')}=={k:y[k] for k in ('own','status','win','loss','draw')}
    return dict(full_original_streams_equal=True,full_nn_rng_equal=True)


def reference_structure(table):
    """Opaque UUID spelling varies per process; label/share relationships do not."""
    assert set(table)=={'managers','coordinates'}
    managers=table['managers'];coordinates=table['coordinates'];entities={};pairs=set()
    assert len(set(managers.values()))==len(managers)
    assert sorted(managers.values())==[f'CRS_MANAGER_{i:04d}' for i in range(len(managers))]
    for identity in managers:valid_uuid(identity)
    result=[]
    for i,c in enumerate(coordinates):
        assert set(c)=={'manager','entity','label'} and c['manager'] in managers
        valid_uuid(c['entity']);assert c['label']==f'CRS_{i:04d}'
        pair=(c['manager'],c['entity']);assert pair not in pairs; pairs.add(pair)
        entity=entities.setdefault(c['entity'],f'ENTITY_{len(entities):04d}')
        result.append(dict(manager=managers[c['manager']],entity=entity,label=c['label']))
    return dict(managers=sorted(managers.values()),coordinates=result)


def track_structure(table):
    assert table.get('00000000-0000-0000-0000-000000000000')=='NO_TARGET'
    assert len(set(table.values()))==len(table), 'track UUID aliases multiple references'
    for identity,label in table.items():
        assert isinstance(label,str) and label
        if label!='NO_TARGET':valid_uuid(identity)
    return sorted(table.values())


def candidate_pair(a,b):
    a,b=Path(a),Path(b);assert check_pair(a,b)
    first=read(b/'fallback_manifest.json')['first_change_time'];frames=0
    for x,y in itertools.zip_longest(rows(a/'trace.jsonl.gz'),rows(b/'trace.jsonl.gz')):
        if x is None or y is None:
            assert first is not None;break
        if x['kind']=='step' and first is not None and x['action_time']>=first:
            assert x['action_time']==y['action_time'];break
        assert x==y,'physical/NN/RNG differs before TF2 change';frames+=1
    for x,y in itertools.zip_longest(rows(a/'decisions.jsonl.gz'),rows(b/'decisions.jsonl.gz')):
        if x is None or y is None:
            assert first is not None;break
        if first is not None and x['time']>first:break
        assert x['time']==y['time'] and x['agents'].keys()==y['agents'].keys()
        for name,n in x['agents'].items():
            for key in ('observation','original_action','applied_action'):
                assert n[key]==y['agents'][name][key],('pre-change mismatch',key)
    for file,keys in [('fallback.jsonl.gz',('time','agent','asset','candidates','own_observed_missiles','decision','raw_nn_action','rng_before_sha256')),
                      ('shared_missiles.jsonl.gz',('time','actor','asset','cache_time_tt','sources','missiles','candidates','rng_before_sha256'))]:
        for x,y in itertools.zip_longest(rows(a/file),rows(b/file)):
            if x is None or y is None:
                assert first is not None;break
            if first is not None and x['time']>first:break
            for key in keys:
                # A retains TF1 shadow choice; TF2 deliberately uses expanded exclusion.
                if key=='decision':continue
                if key in ('missiles','candidates') and file=='shared_missiles.jsonl.gz':
                    x[key]=[{k:v for k,v in z.items() if k!='raw_target_uuid'} for z in x[key]]
                    y[key]=[{k:v for k,v in z.items() if k!='raw_target_uuid'} for z in y[key]]
                assert x[key]==y[key],('pre-change measurement mismatch',file,key)
    if first is None:
        assert compare(a,b)['matched']
        x,y=[read(p/'0/validation_results.json') for p in (a,b)]
        assert {k:x[k] for k in ('own','status','win','loss','draw')}=={k:y[k] for k in ('own','status','win','loss','draw')}
    return dict(first_change_time=first,matched_before_interference=True,
        exact_physical_frames_compared=frames,full_match_equal_if_unchanged=first is None)
