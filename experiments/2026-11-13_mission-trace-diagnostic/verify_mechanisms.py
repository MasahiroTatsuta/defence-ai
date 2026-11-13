#!/usr/bin/env python3
"""遅延推定を固定1〜5秒の別式で照合し、配布参照・可視化データも監査。"""
import base64
import csv
import gzip
import hashlib
import itertools
import json
import lzma
from collections import Counter
from pathlib import Path
import re
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
def read(p):return json.loads(p.read_bytes())
def sha(b):return hashlib.sha256(b).hexdigest()


def main():
    ref=read(HERE/'distribution_reference_pins.json');p=ROOT/ref['zip_path'];assert sha(p.read_bytes())==ref['zip_sha256']
    with zipfile.ZipFile(p) as z:
        for name,pin in ref['members'].items():assert sha(z.read(name))==pin['sha256']==sha((HERE/pin['reference']).read_bytes())
    code=(HERE/'distribution_reference/Fighter.cpp').read_text()
    block=code.split('void SensorDataSanitizer::perceive(bool inReset){',1)[1].split('void OtherDataSharer::',1)[0]
    branch='if(e.value().at("sensor").contains("radar")){'
    assert block.count('sf[e.key()]["sensor"]=e.value()["sensor"];')==1
    start=block.index(branch)+len(branch);depth=1;end=start
    while depth:
        if block[end]=='{':depth+=1
        elif block[end]=='}':depth-=1
        end+=1
    assert 'sf[e.key()]["sensor"]=e.value()["sensor"];' in block[start:end]
    other=code.split('void OtherDataSanitizer::perceive(bool inReset){',1)[1].split('void OtherDataSanitizer::control()',1)[0]
    assert '"sensor"' not in other
    assert 'bool launchFlag=p->commands["weapon"]["launch"].get<bool>() && trackingInfo.first;' in code
    controls={}
    for r in read(HERE/'case_sources.json'):
        cfg=read(ROOT/r['case_path']/'initial_config.json')['factory'];d={}
        escort=cfg['PhysicalAsset']['r8_contest_models.R8ContestOpenEscorted']['config']
        assert set(escort['sensor'])=={'mws'} and escort['weapon']['numMsls']==0
        assert escort['controller']['sensorDataSanitizer']=='SensorDataSanitizer'
        for team in ('Red','Blue'):
            for i in range(1,5):
                model=cfg['PhysicalAsset'][f'{team}Fighter{i}']['config']['pilot']['model']
                delay=cfg['Controller'][model]['config']['delay'];assert delay in (1,2,3,4,5)
                d[team,i]=delay
        controls[r['card_id']]=d
    intervals={(r['card_id'],r['module'],r['agent'],int(r['t'])):r for r in read(HERE/'command_delay_intervals.json')}
    matched=0;commands=0;left=0;censored=0;lag_hist=Counter();frames=Counter();escort_mws=0
    with lzma.open(HERE/'all_agent_calls.csv.xz','rt') as f:
        for (card,module,agent),it in itertools.groupby(csv.DictReader(f),key=lambda r:(r['card_id'],r['module'],r['agent'])):
            rows=list(it);team=agent.split('_')[0];num=int(agent.split(':')[0].split('_')[-1]);delay=controls[card][team,num]
            # Independent expected observation lag: control at 3s boundary precedes next perception.
            lag=delay//3
            for i,r in enumerate(rows):
                escort_mws+=int(r['escort_mws']);frames[card,module]=max(frames[card,module],i+1)
                if r['ammo_drop_next']=='1':
                    assert i>=lag and int(rows[i-lag]['filtered_target'])>0
                    matched+=1;lag_hist[str(delay)+':'+str(lag)]+=1
                if r['filtered_target'] not in ('','0'):
                    commands+=1;proof=intervals.pop((card,module,agent,int(r['t'])))
                    assert proof['configured_delay_s']==delay
                    if i+lag>=len(rows)-1:
                        assert proof['status']=='tail_censored';censored+=1
                    elif rows[i+lag]['ammo_drop_next']=='1':assert proof['status']=='unique_observation_interval'
                    else:assert proof['status']=='no_drop_in_expected_interval';left+=1
    assert not intervals and matched==3008 and commands==3239 and left==205 and censored==26 and escort_mws==0
    build=read(HERE/'viewer_build.json');html=(HERE/'mission_viewer.html').read_bytes();assert sha(html)==build['html_sha256']
    payload=re.search(rb'<script id="packed" type="application/octet-stream">([^<]+)</script>',html).group(1)
    packed=base64.b64decode(payload);raw=gzip.decompress(packed);assert sha(raw)==build['uncompressed_payload_sha256']
    data=json.loads(raw);assert len(data)==320 and sum(len(v['frames']) for v in data.values())==build['frames']==83332
    counts=0
    with lzma.open(HERE/'all_team_frames.jsonl.xz','rt') as f:
        for line in f:
            r=json.loads(line);v=data[r['card_id']+'|'+r['module']]['frames'][r['t']//3];counts+=1
            assert v[0]==r['t'] and len(v[2])==len(r['fighters']) and len(v[3])==len(r['observed_enemies'])
            assert v[1]==([round(x/1000,2) for x in r['escort_pos']] if r['escort_pos'] else None)
            for a,b in zip(v[2],r['fighters']):assert a[1:4]==[round(x/1000,2) for x in b['p']] and a[4:]==[b['a'],b['s'],b['f'],b['m']]
    assert counts==83332==sum(frames.values())
    result=dict(status='passed',distribution_members_verified=len(ref['members']),radar_conditional_sensor_copy_source_confirmed=True,
        native_direct_shared_sensor_probe_executed=False,escort_MWS_tensor_rows=escort_mws,commands=commands,
        uniquely_matched_ammo_decrements=matched,unexplained_in_expected_interval=left,censored_commands=censored,
        observation_lag_by_hidden_config=dict(lag_hist),configured_delay_not_an_Agent_input=True,
        viewer_team_views=320,viewer_frames_checked=counts,new_GPU_seconds=0,new_matches=0)
    encoded=json.dumps(result,ensure_ascii=False,indent=2)+'\n'
    if (HERE/'completion.json').exists():assert (HERE/'supplemental_independent_check.json').read_text()==encoded
    else:(HERE/'supplemental_independent_check.json').write_text(encoded)
    print(json.dumps(result,ensure_ascii=False))


if __name__=='__main__':main()
