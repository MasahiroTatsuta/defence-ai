"""stdlibのみ。正規観測・短絡ゲート・外部イベントを原票から検査。"""
from collections import Counter
import hashlib,json,lzma,sys
from pathlib import Path


def verify(dest):
    dest=Path(dest);manifest=json.loads((dest/'probe_manifest.json').read_text());card=json.loads((dest/'card.json').read_text())
    summary={};records={}
    for name,key in [('legal_agent.jsonl.xz','legal_agent'),('external_events.jsonl.xz','external_events')]:
        h=hashlib.sha256();size=0;rows=[]
        with lzma.open(dest/name,'rb') as f:
            for line in f:h.update(line);size+=len(line);rows.append(json.loads(line))
        p=manifest[key];assert h.hexdigest()==p['uncompressed_sha256'] and size==p['uncompressed_bytes'] and len(rows)==p['rows']
        assert (dest/name).stat().st_size==p['compressed_bytes'];records[key]=rows
    legal=records['legal_agent'];deploy=[r for r in legal if r['kind']=='deploy'];sensors=[r for r in legal if r['kind']=='sensor_views']
    assert (bool(deploy) and bool(sensors)) if card['mode']=='measured' else (not legal)
    for r in deploy:
        requested=r['action']['target']
        assert r['filtered_target'] in (0,requested)
        if not requested:assert r['launchable'] is None
        if r['launchable'] is False:assert r['simultaneous_ok'] is None and r['RNorm'] is None
        if r['range_ok'] is False:assert r['cooldown_ok'] is None
        if r['filtered_target']>0:assert all(r[k] is True for k in ['launchable','simultaneous_ok','range_ok','cooldown_ok'])
    escort_views=[v for r in sensors for v in r['views'] if v['initial_missiles']==0 and v['rcs']==16]
    if card['mode']=='measured':assert escort_views
    if card['mode']=='measured':assert manifest['counts']['deploy_RNG_checks']==len(deploy) and manifest['counts']['sensor_logger_RNG_checks']==len(sensors)
    events=records['external_events'];counts=Counter(r['kind'] for r in events)
    detail=json.loads((dest/'0/validation_results.json').read_text())['details']['0'];diag=detail['diagnostics']
    assert counts['Shot']==sum(diag['launched_missiles'].values())
    assert counts['Hit']==sum(diag['hit_counts'].values())
    hit_teams=Counter(r['weapon_team'] for r in events if r['kind']=='Hit');assert all(hit_teams[c]==diag['hit_counts'][c] for c in ('Red','Blue'))
    fire=Counter()
    for r in deploy:
        if not r['action']['target']:fire['no_target']+=1
        elif r['launchable'] is False:fire['not_launchable']+=1
        elif r['simultaneous_ok'] is False:fire['simultaneous_limit']+=1
        elif r['range_ok'] is False:fire['range']+=1
        elif r['cooldown_ok'] is False:fire['cooldown']+=1
        else:assert r['filtered_target']>0;fire['command']+=1
    return dict(status='passed',mode=card['mode'],deploy_rows=len(deploy),sensor_rows=len(sensors),
        escort_views=len(escort_views),escort_sensor_keys_missing=sum(v['sensor_keys'] is None for v in escort_views),
        escort_MWS_key_missing=sum(v['MWS_count'] is None for v in escort_views),escort_MWS_positive=sum((v['MWS_count'] or 0)>0 for v in escort_views),
        firing_first_failure_counts=dict(fire),events=dict(counts),event_counts_match_official_terminal=True,
        extra_native_shot_gate_evaluations=manifest['extra_native_shot_gate_evaluations'],external_data_used_for_Agent=False)


if __name__=='__main__':
    d=Path(sys.argv[1]);(d/'probe_check.json').write_text(json.dumps(verify(d),indent=2)+'\n')
