"""反復0の12条件を診断。成績/損失/実発射と観測した射撃条件を分けて集計。"""
from collections import Counter, defaultdict
import gzip
import hashlib
import json
import math
from pathlib import Path

HERE=Path(__file__).resolve().parent
ARCHIVE=HERE/'recovered/guard_compare_20260925T094145Z_e8ae40'


def load(path):return json.loads(path.read_text())
def lines(path):
    with gzip.open(path,'rt') as stream:return [json.loads(line) for line in stream]


def shot_summary(records):
    counts=Counter();targets=defaultdict(Counter);ranges=defaultdict(list);seen=defaultdict(list)
    for frame in records:
        for r in frame['agents'].values():
            counts['actions']+=1;g=r['gates'];obs=r['observation']
            for track in obs['enemy_tracks']:seen[track['truth']].append(frame['time'])
            if not g['target_requested']:
                counts['not_requested']+=1;continue
            target=r['selected_target']['truth'] if r['selected_target'] else 'MISSING'
            failed=next((k for k in ('track_available','launchable','simultaneous_ok','range_ok','interval_ok') if g.get(k) is False),None)
            reason=failed or 'accepted'
            assert (failed is None)==g['fire_accepted']
            counts['requested']+=1;counts[reason]+=1;targets[target][reason]+=1
            if 'r_norm' in g:ranges[target].append((g['r_norm'],r['gate_limits']['shot_threshold']))
    return dict(counts=dict(counts),targets={k:dict(v) for k,v in targets.items()},
        ranges={k:dict(samples=len(v),r_norm_min=min(r for r,t in v),r_norm_max=max(r for r,t in v),
            threshold_min=min(t for r,t in v),threshold_max=max(t for r,t in v),minimum_excess=min(r-t for r,t in v)) for k,v in ranges.items()},
        tracked_targets={k:dict(agent_samples=len(v),first=min(v),last=max(v)) for k,v in seen.items()})


def diagnose(row):
    dest=ARCHIVE/row['directory'];frames=lines(dest/'trace.jsonl.gz');records=lines(dest/'decisions.jsonl.gz')
    own=row['color'];enemy='Blue' if own=='Red' else 'Red';escort=f'{own}/{own}E'
    initial=frames[0]['state'];final=frames[-1]['state'];fighters=[n for n in initial['fighters'] if n.startswith(f'{own}/{own}F')]
    launches={};deaths=[];attacks=[]
    def situation(state):
        e=state['fighters'][escort]
        return dict(time=state['time'],escort_alive=e['alive'],fighters={n:dict(
            escort_distance_km=math.dist(state['fighters'][n]['pos'],e['pos'])/1000,
            remaining_missiles=state['fighters'][n]['remaining_missiles']) for n in fighters if state['fighters'][n]['alive']})
    for previous,frame in zip(frames,frames[1:]):
        state=frame['state'];pre=previous['state']
        for name,f in state['fighters'].items():
            if pre['fighters'][name]['alive'] and not f['alive']:
                deaths.append(dict(asset=name,observed_time=state['time'],interval_start=pre['time']))
        for name,m in state['missiles'].items():
            if name in launches:continue
            target=m['target'].get('truth') if m['target'] else None
            launches[name]=dict(launcher=name.rsplit('/Missile',1)[0],team=m['team'],target=target,
                launch_time=m['launched_time']['value'],first_observed=state['time'])
            if target==escort:attacks.append(dict(**launches[name],situation=situation(state)))
    for team in (own,enemy):
        spent=sum(a['remaining_missiles']-final['fighters'][k]['remaining_missiles'] for k,a in initial['fighters'].items() if a['team']==team)
        assert spent==sum(m['team']==team for m in launches.values())
    own_shots=[m for m in launches.values() if m['team']==own]
    all_shots=shot_summary(records)
    # Fire指令は実発射の保証ではない。実弾数は上の残弾差で独立照合する。
    # 担当は警報中も保持。担当期間と実際の帰投適用を区別。
    episodes=[];active=None
    for frame in records:
        rs=list(frame['agents'].values());plan=rs[0]['guard'] if rs else None
        owner=plan['owner'] if plan else None
        if active and active['owner']!=owner:
            active['release_time']=frame['time'];episodes.append(active);active=None
        if owner:
            if active is None:active=dict(owner=owner,start=frame['time'],start_distance_km=plan['distances'][owner]/1000,
                minimum_distance_km=plan['distances'][owner]/1000,return_actions=0,changed_actions=0,mws_priority_actions=0)
            distance=plan['distances'][owner]/1000
            active['minimum_distance_km']=min(active['minimum_distance_km'],distance)
            active['last_time']=frame['time'];active['last_distance_km']=distance
            active['return_actions']+=sum(r['reason']=='return_to_escort' for r in rs)
            active['changed_actions']+=sum(r['changed'] for r in rs)
            active['mws_priority_actions']+=sum(r['reason']=='mws_priority' for r in rs)
    if active:active['release_time']=None;episodes.append(active)
    return dict(variant=row['variant'],seed=row['seed'],color=own,outcome=row['outcome'],score=row['score'],
        end_reason=row['end_reason'],simulation_seconds=final['time'],own_escort_alive=final['fighters'][escort]['alive'],
        own_fighters_alive=sum(final['fighters'][n]['alive'] for n in fighters),
        own_fighter_losses=sum(not final['fighters'][n]['alive'] for n in fighters),deaths=deaths,
        own_launch_count=len(own_shots),fire_command_count=all_shots['counts'].get('accepted',0),own_launches=own_shots,
        own_targets=dict(Counter(m['target'] for m in own_shots)),attacks_on_own_escort=attacks,
        all_shot_gates=all_shots,after_429_shot_gates=shot_summary([r for r in records if r['time']>=429]),
        guard_episodes=episodes,final_situation=situation(final))


def main():
    recovery=load(ARCHIVE/'recovery.json')
    for name,h in recovery['sha256'].items():assert hashlib.sha256((ARCHIVE/name).read_bytes()).hexdigest()==h,name
    rows=[diagnose(r) for r in load(ARCHIVE/'summary.json')['matches'] if r['repeat']==0]
    variants={v:dict(mean=sum(r['score'] for r in rows if r['variant']==v)/4,
        outcomes=dict(Counter(r['outcome'] for r in rows if r['variant']==v)),
        own_fighter_losses=sum(r['own_fighter_losses'] for r in rows if r['variant']==v),
        escort_losses=sum(not r['own_escort_alive'] for r in rows if r['variant']==v)) for v in 'ABC'}
    data=dict(run=ARCHIVE.name,kaggle_version=5,variants=variants,conditions=rows,
        limitations=['4 seed/陣営条件×3案。反復0だけを解析し、24独立標本としない。SE/採用根拠や既存160戦への合算に使わない。',
            '死亡時刻は3秒サンプルの区間。実弾標的は初出時、命中先や撃墜原因は断定しない。',
            '射撃条件は実際に評価した値だけ。後続条件の未評価を失敗と扱わない。',
            'Fire指令数と実発射数は一致しない。実発射数は残弾差で照合し、指令だけを発射成功と扱わない。',
            'Cは回避上書きOFF。警報情報の削除や学習方策自体の回避禁止ではない。',
            '同じ乱数seedでも介入後は状態と乱数消費が分岐する。個々の戦闘機犠牲が勝因とは断定しない。'])
    (HERE/'diagnosis_v5.json').write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print(json.dumps(variants,ensure_ascii=False,indent=2))
    for r in rows:print(r['variant'],r['seed'],r['color'],r['outcome'],round(r['score'],6),r['own_fighters_alive'],r['own_escort_alive'],r['own_launch_count'])


if __name__=='__main__':main()
