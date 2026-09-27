"""現行A全40戦で、護衛向け最初の敵弾と、その発射前に利用できた判断情報を診断。"""
from collections import Counter
import csv
import gzip
import hashlib
import json
import math
from pathlib import Path
import statistics

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
ARCHIVE=ROOT/'experiments/2026-09-26_evasion-confirmation/recovered/evasion_confirm_20260926T120911Z_cc2803'


def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def frames(p):
    with gzip.open(p,'rt') as f:return [json.loads(line) for line in f]


def gate_reason(record):
    g=record['gates']
    if not g['target_requested']:return 'not_requested'
    for k in ('track_available','launchable','simultaneous_ok','range_ok','interval_ok'):
        if g.get(k) is False:return k
    assert g['fire_accepted']
    return 'accepted'


def diagnose(row):
    dest=ARCHIVE/row['directory'];physical=frames(dest/'trace.jsonl.gz');records=frames(dest/'decisions.jsonl.gz')
    assert len(physical)==len(records)+1
    own=row['color'];escort=f'{own}/{own}E';enemy='Blue' if own=='Red' else 'Red'
    own_names=[f'{own}/{own}F{i}' for i in range(1,5)]
    states={p['state']['time']:p['state'] for p in physical}
    for i,r in enumerate(records):assert r['time']==physical[i]['state']['time']==physical[i+1]['action_time']
    initial,final=physical[0]['state'],physical[-1]['state'];launches={};deaths=[]
    for previous,frame in zip(physical,physical[1:]):
        pre,state=previous['state'],frame['state']
        for name,asset in state['fighters'].items():
            if pre['fighters'][name]['alive'] and not asset['alive']:
                deaths.append(dict(asset=name,interval_start=pre['time'],observed_time=state['time']))
        for name,m in state['missiles'].items():
            if name in launches:continue
            t=m['launched_time']['value'];assert pre['time']<=t<=state['time']
            launches[name]=dict(name=name,launcher=name.rsplit('/Missile',1)[0],team=m['team'],
                launch_time=t,first_observed_time=state['time'],first_target=m['target'].get('truth') if m['target'] else None)
    for team in (own,enemy):
        spent=sum(a['remaining_missiles']-final['fighters'][n]['remaining_missiles'] for n,a in initial['fighters'].items() if a['team']==team)
        assert spent==sum(m['team']==team for m in launches.values())
    attacks=sorted((m for m in launches.values() if m['first_target']==escort and m['team']==enemy),key=lambda m:(m['launch_time'],m['name']))
    own_shots=[m for m in launches.values() if m['team']==own]
    all_gate_counts=Counter(gate_reason(r) for f in records for r in f['agents'].values())
    threshold_max=max(read(dest/'initial_config.json')['factory']['Agent']['Agent_0']['config']['shotThresholdTable'])
    assert threshold_max==0.5
    unlocks=[]
    for frame in records:
        for r in frame['agents'].values():
            if gate_reason(r)=='range_ok' and r['gates']['r_norm']<=threshold_max:
                assert r['selected_target'] and 'interval_ok' not in r['gates']
                unlocks.append(dict(time=frame['time'],parent=r['observation']['parent'],target=r['selected_target']['truth'],
                    r_norm=r['gates']['r_norm'],chosen_threshold=r['gate_limits']['shot_threshold'],mws_count=r['observation']['mws_count']))
    requests_by_target=Counter(r['selected_target']['truth'] for f in records for r in f['agents'].values() if r['selected_target'])
    # 発射者ごとの最初の護衛向け敵弾。同一機の連射を独立ケースと数えない。
    distinct={}
    for attack in attacks:distinct.setdefault(attack['launcher'],attack)
    threat_records=[]
    for attacker,attack in distinct.items():
        launch_time=attack['launch_time'];eligible=[f for f in records if f['time']<=launch_time]
        assert eligible;current=eligible[-1];t=current['time'];state=states[t]
        assert 0<=launch_time-t<3
        alive={n:state['fighters'][n] for n in own_names if state['fighters'][n]['alive']}
        assert {r['observation']['parent'] for r in current['agents'].values()}==set(alive)
        selected=[];seen_times=[];gates=Counter();ever_gates=Counter();range_samples=[];last120_all=Counter();last120_targets=Counter()
        for f in eligible:
            seen=False
            for r in f['agents'].values():
                tracks={tr['truth'] for tr in r['observation']['enemy_tracks']}
                seen|=attacker in tracks
                selected_target=r['selected_target']['truth'] if r['selected_target'] else None
                if selected_target==attacker:
                    selected.append(dict(time=f['time'],parent=r['observation']['parent'],reason=gate_reason(r)))
                    ever_gates[gate_reason(r)]+=1
                    if 'r_norm' in r['gates']:
                        range_samples.append(dict(time=f['time'],r_norm=r['gates']['r_norm'],threshold=r['gate_limits']['shot_threshold'],reason=gate_reason(r)))
                    if f['time']>=t-120:gates[gate_reason(r)]+=1
                if f['time']>=t-120:
                    last120_all[gate_reason(r)]+=1
                    if selected_target:last120_targets[selected_target]+=1
            if seen:seen_times.append(f['time'])
        current_views=[]
        for r in current['agents'].values():
            ob=r['observation'];n=ob['parent'];f=alive[n]
            current_views.append(dict(parent=n,attacker_tracked=attacker in {tr['truth'] for tr in ob['enemy_tracks']},
                observed_targets=[tr['truth'] for tr in ob['enemy_tracks']],mws_count=ob['mws_count'],
                selected_target=r['selected_target']['truth'] if r['selected_target'] else None,
                gate_reason=gate_reason(r),escort_distance_km=math.dist(f['pos'],state['fighters'][escort]['pos'])/1000,
                attacker_distance_km=math.dist(f['pos'],state['fighters'][attacker]['pos'])/1000,
                remaining_missiles=f['remaining_missiles']))
        now_seen=any(v['attacker_tracked'] for v in current_views)
        recent=[s for s in selected if s['time']>=t-120]
        category=('unobserved_before_attack' if not seen_times else 'previously_observed_now_absent') if not now_seen else (
            'observed_no_selection_120s' if not recent else 'observed_fire_command_120s' if gates['accepted'] else 'observed_selection_blocked_120s')
        own_prior=[m for m in own_shots if m['launch_time']<=launch_time and m['first_target']==attacker]
        live_own_missiles=[n for n,m in state['missiles'].items() if m['team']==own and m['alive'] and m['target'] and m['target'].get('truth')==attacker]
        last_seen=seen_times[-1] if seen_times else None
        last_seen_records=next((f for f in reversed(eligible) if f['time']==last_seen),None)
        last_seen_views=[]
        if last_seen_records:
            for r in last_seen_records['agents'].values():
                for tr in r['observation']['enemy_tracks']:
                    if tr['truth']!=attacker:continue
                    ob=r['observation'];ep=ob['friends'][escort]['pos']
                    last_seen_views.append(dict(parent=ob['parent'],mws_count=ob['mws_count'],
                        selected=r['selected_target'] is not None and r['selected_target']['truth']==attacker,
                        gate_reason=gate_reason(r),track_time=tr['time']['value'],
                        observed_attacker_to_escort_km=math.dist(tr['pos'],ep)/1000))
        union={x for v in current_views for x in v['observed_targets']}
        threat_records.append(dict(**attack,attacker=attacker,pre_action_time=t,category=category,
            attacker_tracked_now=now_seen,attacker_observed_ever_before=bool(seen_times),
            first_seen_time=seen_times[0] if seen_times else None,last_seen_time=last_seen,
            seconds_since_last_seen=t-last_seen if last_seen is not None else None,
            selected_ever_before=len(selected),selected_120s=len(recent),attacker_gate_counts_120s=dict(gates),
            attacker_gate_counts_ever=dict(ever_gates),attacker_range_samples=range_samples,last_seen_views=last_seen_views,
            all_gate_counts_120s=dict(last120_all),selected_targets_120s=dict(last120_targets),
            observed_targets_now=sorted(union),only_enemy_escort_now=union=={f'{enemy}/{enemy}E'},
            any_fighter_mws=any(v['mws_count']>0 for v in current_views),
            closest_escort_distance_km=min((v['escort_distance_km'] for v in current_views),default=None),
            closest_attacker_distance_km=min((v['attacker_distance_km'] for v in current_views),default=None),
            living_fighters=len(alive),remaining_missiles=sum(v['remaining_missiles'] for v in current_views),
            own_prior_launches_at_attacker=len(own_prior),own_live_missiles_at_attacker=len(live_own_missiles),views=current_views))
    return dict(seed=row['seed'],color=own,outcome=row['outcome'],score=row['score'],directory=row['directory'],
        end_time=final['time'],own_escort_alive=final['fighters'][escort]['alive'],
        own_fighters_alive=sum(final['fighters'][n]['alive'] for n in own_names),deaths=deaths,
        all_gate_counts=dict(all_gate_counts),selected_targets=dict(requests_by_target),own_launches=own_shots,
        maximum_threshold_gate_candidates=unlocks,
        escort_attack_missiles=len(attacks),distinct_escort_attackers=len(threat_records),attacker_diagnostics=threat_records,
        first_attack=threat_records[0] if threat_records else None)


def summarize(rows):
    first=[r['first_attack'] for r in rows if r['first_attack'] is not None]
    values=lambda key:[a[key] for a in first if a[key] is not None]
    dist={}
    for key in ('closest_escort_distance_km','closest_attacker_distance_km','seconds_since_last_seen'):
        x=values(key);dist[key]=dict(n=len(x),min=min(x),median=statistics.median(x),max=max(x)) if x else dict(n=0)
    return dict(matches=len(rows),with_escort_attack=len(first),without_observed_escort_attack=len(rows)-len(first),
        maximum_threshold_gate_candidates=sum(len(r['maximum_threshold_gate_candidates']) for r in rows),
        matches_with_threshold_gate_candidates=sum(bool(r['maximum_threshold_gate_candidates']) for r in rows),
        first_attack_categories=dict(Counter(a['category'] for a in first)),
        attacker_absent_now=sum(not a['attacker_tracked_now'] for a in first),
        attacker_never_observed=sum(not a['attacker_observed_ever_before'] for a in first),
        no_fighter_mws=sum(not a['any_fighter_mws'] for a in first),
        only_enemy_escort_tracked=sum(a['only_enemy_escort_now'] for a in first),
        no_prior_shots_at_attacker=sum(a['own_prior_launches_at_attacker']==0 for a in first),
        own_missile_tracking_attacker=sum(a['own_live_missiles_at_attacker']>0 for a in first),
        all_fighters_farther_than_100km_from_escort=sum(a['closest_escort_distance_km'] is not None and a['closest_escort_distance_km']>100 for a in first),
        distances=dist)


def main():
    ledger=read(ARCHIVE/'recovery.json')
    for name,h in ledger['sha256'].items():assert sha(ARCHIVE/name)==h,name
    source_rows=[r for r in read(ARCHIVE/'summary.json')['matches'] if r['phase']=='evaluation' and r['variant']=='A']
    assert len(source_rows)==40 and len({(r['seed'],r['color']) for r in source_rows})==40
    rows=[]
    for i,r in enumerate(source_rows,1):
        d=diagnose(r)
        assert (d['own_escort_alive'],d['own_fighters_alive'])==(r['own_escort_alive'],r['own_fighters_alive'])
        rows.append(d)
        if i%10==0:print('解析:',i,'/40',flush=True)
    groups={o:summarize([r for r in rows if r['outcome']==o]) for o in ('loss','win','draw')}
    result=dict(source_run=ARCHIVE.name,source_version=6,baseline_commit='062eeac',source_original_hashes=len(ledger['sha256']),
        method='現行A本比較40戦のみ。主分類は各試合で最初に初出標的が自軍護衛となった敵弾の発射者。発射時刻以前の最後の行動観測を使用。120秒窓は診断用。',
        groups=groups,matches=rows,limitations=[
            '初出時の標的による分類で、命中先・撃墜原因・途中の標的変更は確定しない。死亡時刻は3秒区間。',
            '航跡はAgentが記録したenemy_tracks。生センサーやレーダーの視野判定を記録していない。',
            '味方と攻撃機の距離はシミュレータ真値による診断で、射程・可視性・方策入力と同じではない。',
            '発射前120秒窓と100km区分は事後診断の記述用。採用基準や最適戦術の閾値ではない。',
            '各試合1つの最初の攻撃を主集計。全発射者の詳細は保存するが、連射を独立標本としない。',
            '勝利条件との比較は因果証明や独立検定ではない。攻撃を受けずに終わった勝利もある。'])
    (HERE/'analysis.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    headers=['seed','color','outcome','end_time','own_fighters_alive','attacker','launch_time','category','seconds_since_last_seen',
        'closest_escort_distance_km','closest_attacker_distance_km','any_fighter_mws','only_enemy_escort_now','own_prior_launches_at_attacker','own_live_missiles_at_attacker']
    with (HERE/'first_attacks.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=headers);writer.writeheader()
        for r in rows:
            flat={**r,**(r['first_attack'] or {})};writer.writerow({k:flat.get(k) for k in headers})
    print(json.dumps(groups,ensure_ascii=False,indent=2))


if __name__=='__main__':main()
