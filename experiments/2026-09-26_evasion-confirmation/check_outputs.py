"""実対戦ログを検査。A/Cの設定差は回避上書き1項目に限定。"""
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
    assert decision['completed'] and decision['changed_actions']==decision['return_actions']==0
    rng=read(dest/'rng_initial.json');assert rng['seed']==row['seed'] and rng['pythonhashseed']==str(row['seed'])
    assert rng['deterministic_algorithms'] is True
    metrics=read(dest/'metrics.json');assert 0<len(metrics['cpu_affinity'])<=4
    digest=hashlib.sha256();size=0;count=0;last=None
    with gzip.open(dest/'trace.jsonl.gz','rb') as stream:
        for line in stream:
            frame=json.loads(line);assert encoded(frame)+b'\n'==line
            if last is None:
                assert frame['kind']=='reset' and frame['state']['time']==0
                assert hashlib.sha256(encoded(frame['state'])).hexdigest()==manifest['initial_state_sha256']
            else:assert frame['kind']=='step' and frame['index']==count and frame['action_time']==last['time'] and frame['state']['time']>last['time']
            last=frame['state'];count+=1;size+=len(line);digest.update(line)
    assert digest.hexdigest()==manifest['trace_sha256'] and count==manifest['frames']==manifest['steps']+1
    assert size==manifest['uncompressed_bytes'] and size<=128*1024**2
    config=read(dest/'initial_config.json')
    assert hashlib.sha256(encoded({k:config[k] for k in ('manager','factory')})).hexdigest()==manifest['config_sha256']
    assert config['factory']['Agent']['Agent_0']['config']['use_override_evasion'] is (row['variant']=='A')
    detail=next(iter(read(dest/'0/validation_results.json')['details'].values()))
    assert detail['step_count']==manifest['steps'] and detail['spentTime']==last['time']
    checked=check_decisions(dest,dict(row,trace=manifest))
    own=row['color'];assets=last['fighters'];fighters=[f'{own}/{own}F{i}' for i in range(1,5)]
    return dict(trace=manifest,decision=decision,own_escort_alive=assets[f'{own}/{own}E']['alive'],
        own_fighters_alive=sum(assets[n]['alive'] for n in fighters),warning_actions=checked.get('warning_actions',0))


def check_anchor(dest,expected):
    assert baseline_check(dest,expected)
    decision=read(Path(dest)/'decision_manifest.json')
    for k,v in expected['decision'].items():assert decision[k]==v,('anchor decision',k)
    return True


def check_pair(a,c):
    a,c=Path(a),Path(c)
    assert (a/'rng_initial.json').read_bytes()==(c/'rng_initial.json').read_bytes()
    assert read(a/'trace_manifest.json')['initial_state_sha256']==read(c/'trace_manifest.json')['initial_state_sha256']
    configs=[read(p/'initial_config.json') for p in (a,c)]
    assert configs[0]['factory']['Agent']['Agent_0']['config']['use_override_evasion'] is True
    assert configs[1]['factory']['Agent']['Agent_0']['config']['use_override_evasion'] is False
    configs[1]['factory']['Agent']['Agent_0']['config']['use_override_evasion']=True
    assert configs[0]==configs[1],'A/C differ beyond evasion override'
    return True
