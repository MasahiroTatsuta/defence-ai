"""物理/判断ログ、射撃指令と実弾/残弾を検査。A/Dの設定ファイルは同一。"""
import gzip
import hashlib
import json
from pathlib import Path

from inspect_decisions import check_decisions
from compare_results import baseline_check
from trace_io import encoded


def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def check_outputs(dest,row):
    dest=Path(dest);manifest=read(dest/'trace_manifest.json');decision=read(dest/'decision_manifest.json')
    assert manifest['completed'] and manifest['canonicalization_version']==2 and manifest['steps']>0
    assert row['variant'] in ('A','D','TF1')
    assert decision['completed'] and decision['return_actions']==decision['mws_priority_actions']==0
    if row['variant']=='A':assert decision['changed_actions']==0
    rng=read(dest/'rng_initial.json');assert rng['seed']==row['seed'] and rng['pythonhashseed']==str(row['seed'])
    assert rng['deterministic_algorithms'] is True
    metrics=read(dest/'metrics.json');assert 0<len(metrics['cpu_affinity'])<=4
    assert not metrics.get('action_failures',[]),'action failure is not a completed match'
    digest=hashlib.sha256();size=0;count=0;last=None;initial=None;launches={}
    with gzip.open(dest/'trace.jsonl.gz','rb') as stream:
        for line in stream:
            frame=json.loads(line);assert encoded(frame)+b'\n'==line
            if last is None:
                assert frame['kind']=='reset' and frame['state']['time']==0
                initial=frame['state']
                assert hashlib.sha256(encoded(frame['state'])).hexdigest()==manifest['initial_state_sha256']
            else:assert frame['kind']=='step' and frame['index']==count and frame['action_time']==last['time'] and frame['state']['time']>last['time']
            for name,missile in frame['state']['missiles'].items():
                if name not in launches:
                    assert last is not None and last['time']<=missile['launched_time']['value']<=frame['state']['time']
                    launches[name]=missile['team']
            last=frame['state'];count+=1;size+=len(line);digest.update(line)
    assert digest.hexdigest()==manifest['trace_sha256'] and count==manifest['frames']==manifest['steps']+1
    assert size==manifest['uncompressed_bytes'] and size<=128*1024**2
    config=read(dest/'initial_config.json')
    assert hashlib.sha256(encoded({k:config[k] for k in ('manager','factory')})).hexdigest()==manifest['config_sha256']
    assert config['factory']['Agent']['Agent_0']['config']['use_override_evasion'] is True
    assert config['factory']['Agent']['Agent_0']['config']['shotThresholdTable']==[0.,.1,.2,.3,.4,.5]
    detail=next(iter(read(dest/'0/validation_results.json')['details'].values()))
    assert detail['step_count']==manifest['steps'] and detail['spentTime']==last['time']
    checked=check_decisions(dest,dict(row,trace=manifest))
    own=row['color'];assets=last['fighters'];fighters=[f'{own}/{own}F{i}' for i in range(1,5)]
    for team in ('Red','Blue'):
        spent=sum(a['remaining_missiles']-assets[n]['remaining_missiles'] for n,a in initial['fighters'].items() if a['team']==team)
        observed=sum(t==team for t in launches.values())
        assert spent==observed, f'ammo/launch mismatch: {team} spent={spent} observed={observed}'
    return dict(own_fire_commands=checked.get('fire_commands',0),
        own_missiles_fired=sum(t==own for t in launches.values()),
        own_remaining_missiles_all_assets=sum(assets[n]['remaining_missiles'] for n in fighters),
        own_remaining_missiles_alive=sum(assets[n]['remaining_missiles'] for n in fighters if assets[n]['alive']),
        trace=manifest,decision=decision,own_escort_alive=assets[f'{own}/{own}E']['alive'],
        own_fighters_alive=sum(assets[n]['alive'] for n in fighters),warning_actions=checked.get('warning_actions',0))


def check_anchor(dest,expected):
    assert baseline_check(dest,expected)
    decision=read(Path(dest)/'decision_manifest.json')
    for k,v in expected['decision'].items():assert decision[k]==v,('anchor decision',k)
    return True


def check_pair(a,d):
    a,d=Path(a),Path(d)
    assert (a/'rng_initial.json').read_bytes()==(d/'rng_initial.json').read_bytes()
    assert read(a/'trace_manifest.json')['initial_state_sha256']==read(d/'trace_manifest.json')['initial_state_sha256']
    assert read(a/'initial_config.json')==read(d/'initial_config.json'),'A/D configuration changed'
    assert read(d/'initial_config.json')['factory']['Agent']['Agent_0']['config']['use_override_evasion'] is True
    return True
