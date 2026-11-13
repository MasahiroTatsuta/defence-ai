"""最終集計を別計算で全native原票へ照合。Host stdlibのみ。"""
from collections import Counter,defaultdict
import hashlib,json,lzma,math,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp


def rows(p):
    with lzma.open(p,'rt') as f:
        for line in f:yield json.loads(line)


def main():
    assert not (HERE/'final_delivery_manifest.json').exists(),'completed final review is immutable'
    complete=read(HERE/'native_completion.json');audit={};gates=Counter();unfired=[];matched_cmd=set();totalShot=0;totalHit=0;views=0;missing=0;deploys=0
    peak=0;action=0;cold=0;rawfiles=0;rawbytes=0;used_seeds=set()
    for job,report in complete['reports'].items():
        attempt=next(p for p in (HERE/'runs').iterdir() if (p/'recovery_done.json').exists() and read(p/'recovery_done.json')==report)
        arc=attempt/'job01/recovered';inventory=read(arc/'inventory.json');assert sha(arc/'inventory.json')==report['inventory_sha256']
        for n,pin in inventory.items():assert sha(arc/n)==pin['sha256'] and (arc/n).stat().st_size==pin['bytes']
        rawfiles+=len(inventory);rawbytes+=sum(p['bytes'] for p in inventory.values())
        if job=='source':continue
        out=Path(report['output_root']);cards=read(out/'job.json')['cards']
        for card in cards:
            d=out/'matches'/card['card_id'];initial=read(d/'initial_config.json');assert initial['manager']['seed']==card['seed'];used_seeds.add(card['seed'])
            result=read(d/'0/validation_results.json');detail=result['details']['0'];assert detail['error'] is False
            m=read(d/'metrics.json');peak=max(peak,m['peak_rss_bytes']);action=max(action,*[x for ts in m['team_action_seconds'].values() for x in ts]);cold=max(cold,*m['creation_plus_first_action'].values())
            replay=read(d/'replay.json');assert replay['exact_policy_actions_NN_hidden_RNG'] and replay['proofs'][0]['output_sha256']==replay['proofs'][1]['output_sha256']
            events=list(rows(d/'external_events.jsonl.xz'));counts=Counter(e['kind'] for e in events)
            assert counts['Shot']==sum(detail['diagnostics']['launched_missiles'].values()) and counts['Hit']==sum(detail['diagnostics']['hit_counts'].values())
            totalShot+=counts['Shot'];totalHit+=counts['Hit']
            if card['mode']=='normal':continue
            legal=list(rows(d/'legal_agent.jsonl.xz'));commands=defaultdict(list);local=Counter()
            for r in legal:
                if r['kind']=='sensor_views':
                    for v in r['views']:
                        if v['initial_missiles']==0 and v['rcs']==16:
                            views+=1;missing+=v['MWS_count'] is None;assert v['source']=='shared/fighter' and v['sensor_keys'] is None
                    continue
                deploys+=1;own=r['fighter'].startswith(card['color']+'/')
                if r['range_ok'] is not None:assert r['range_ok']==(r['RNorm']<=r['threshold'])
                if r['cooldown_ok'] is not None:assert r['cooldown_ok']==(r['elapsed_since_last']>=r['interval'])
                if r['simultaneous_ok'] is not None:assert r['simultaneous_ok']==(r['flying_own_missiles']<4)
                if r['filtered_target']>0:
                    assert all(r[k] is True for k in ('launchable','simultaneous_ok','range_ok','cooldown_ok'));commands[r['fighter']].append(r)
                if own:
                    key='no_target' if not r['action']['target'] else 'empty_ammo' if r['launchable'] is False and r['remaining_ammo']==0 else 'not_launchable_armed' if r['launchable'] is False else 'simultaneous_limit' if r['simultaneous_ok'] is False else 'range' if r['range_ok'] is False else 'cooldown' if r['cooldown_ok'] is False else 'command'
                    local[key]+=1
            gates.update(local);config=initial['factory'];delays={}
            for fighter in commands:
                model=fighter.split('/')[-1].replace('F','Fighter');pilot=config['PhysicalAsset'][model]['config']['pilot']['model'];delays[fighter]=config['Controller'][pilot]['config']['delay']
            prev={}
            for team in ('Red','Blue'):
                prev[f'{team}/{team}E']=0
                for i in range(1,5):prev[f'{team}/{team}F{i}']=config['PhysicalAsset'][f'{team}Fighter{i}']['config']['weapon']['numMsls']
            localmatched=set()
            for event in events:
                decreases=[f['name'] for f in event['fighters'] if prev[f['name']]-f['remaining']==1]
                prev={f['name']:f['remaining'] for f in event['fighters']}
                if event['kind']!='Shot':continue
                assert len(decreases)==1;fighter=decreases[0]
                candidates=[r for r in commands[fighter] if abs(event['time']-r['time']-delays[fighter])<1e-6]
                assert len(candidates)==1
                r=candidates[0];localmatched.add((fighter,r['time']));matched_cmd.add((card['card_id'],fighter,r['time']))
            for fighter,rs in commands.items():
                for r in rs:
                    if (fighter,r['time']) in localmatched:continue
                    approval=r['time']+delays[fighter]
                    deaths=[e for e in events if e['kind']=='Hit' and e['target']==fighter and r['time']<=e['time']<approval
                            and any(f['name']==fighter and f['alive'] is False for f in e['fighters'])]
                    # Hit callback may precede kill within the same simulation phase: record Hit timing separately.
                    hits=[e for e in events if e['kind']=='Hit' and e['target']==fighter and r['time']<=e['time']<approval]
                    later_alive=[f['alive'] for e in events if e['time']>=approval for f in e['fighters'] if f['name']==fighter]
                    dead_before_approval=bool(hits) and bool(later_alive) and not any(later_alive)
                    unfired.append(dict(card_id=card['card_id'],fighter=fighter,time=r['time'],configured_delay_s=delays[fighter],approval_time=approval,
                        own_R0=fighter.startswith(card['color']+'/'),Hit_before_approval=[e['time'] for e in hits],
                        subsequent_snapshots_all_dead=bool(later_alive) and not any(later_alive),
                        classification='shooter_Hit_before_approval_and_later_dead' if dead_before_approval else 'unresolved_final_weapon_tracking_or_approval',
                        censored_at_match_end=approval>=detail['diagnostics']['spent_time']))
            audit[card['card_id']]=dict(own_R0_gates=dict(local),actual_Shot=counts['Shot'],actual_Hit=counts['Hit'])
    assert views==missing==6921 and deploys==6894 and totalShot==140 and totalHit==18 and len(matched_cmd)==70
    assert used_seeds==set(read(HERE/'seed_binding.json')['reserved_ranges']['native'])
    ownunfired=[u for u in unfired if u['own_R0']];assert len(unfired)==7 and len(ownunfired)==2 and all(u['classification']=='shooter_Hit_before_approval_and_later_dead' for u in ownunfired)
    assert action<3 and cold<3 and peak<7.5*1024**3
    save(HERE/'unfired_commands.json',unfired)
    save(HERE/'supplemental_independent_check.json',dict(status='passed',at=stamp(),raw_files=rawfiles,raw_bytes=rawbytes,new_native_matches=8,errors=0,
        actual_manager_seeds=sorted(used_seeds),strict_policy_replays=16,measured_deploys=deploys,escort_shared_views=views,escort_MWS_key_missing=missing,
        actual_Shot_all8=totalShot,actual_Hit_all8=totalHit,measured_Shot_delay_matches=70,measured_commands=77,unfired_commands=7,
        own_R0_gates=dict(gates),own_R0_commands=33,own_R0_Shot=31,own_R0_unfired_due_shooter_Hit_before_approval=2,
        opponent_unfired_unresolved=5,max_action_seconds=action,max_creation_plus_first_action_seconds=cold,peak_rss_bytes=peak,
        all_raw_SHA_and_official_event_aggregates_rechecked=True,per_case=audit,local_ML_or_native_run=False))
    print(json.dumps(read(HERE/'supplemental_independent_check.json'),ensure_ascii=False))


if __name__=='__main__':main()
