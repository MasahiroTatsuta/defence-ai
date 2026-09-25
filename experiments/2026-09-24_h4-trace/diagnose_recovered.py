"""保存版4の診断。反復0だけを解析し、3秒間隔の観測と因果仮説を区別する。"""
from collections import Counter
import gzip
import json
import math
from pathlib import Path

from recover_failure import read,sha

HERE=Path(__file__).resolve().parent
ARCHIVE=HERE/'recovered/h4_trace_20260924T155830Z_7bb3a2'


def distance(a,b):return math.dist(a['pos'],b['pos'])/1000

def mws(asset):
    obs=asset['mws']
    return None if obs is None or 'track' not in obs else len(obs['track'])


def situation(state,own,attacker=None):
    assets=state['fighters'];escort=assets[f'{own}/{own}E']
    friends={k:v for k,v in assets.items() if k.startswith(f'{own}/{own}F') and v['alive']}
    return dict(time=state['time'],escort_alive=escort['alive'],
        friendly_fighters={k:dict(escort_distance_km=distance(v,escort),mws_tracks=mws(v),
            remaining_missiles=v['remaining_missiles'],
            attacker_distance_km=distance(v,assets[attacker]) if attacker else None) for k,v in friends.items()},
        escort_mws_tracks=mws(escort))


def diagnose(row):
    directory=ARCHIVE/row['directory']
    with gzip.open(directory/'trace.jsonl.gz','rt') as stream:frames=[json.loads(line) for line in stream]
    own=row['color'];enemy='Blue' if own=='Red' else 'Red'
    assets=frames[0]['state']['fighters']
    own_names=[k for k in assets if k.startswith(f'{own}/{own}F')]
    first_launches={};deaths=[];warnings={k:Counter() for k in own_names};warning_runs={k:[] for k in own_names}
    warning_started={k:None for k in own_names}
    escort_attacks=[]
    for previous,frame in zip(frames,frames[1:]):
        pre,state=previous['state'],frame['state'];t=state['time'];dt=t-pre['time']
        assert dt==3 and frame['action_time']==pre['time']
        decisions={k:v for group in state['decisions'].values() for k,v in group.items()}
        for name in own_names:
            if not pre['fighters'][name]['alive']:continue
            count=mws(pre['fighters'][name]);assert count is not None
            mode=decisions[name]['Horizontal'][0]
            # 実コードはMWSあり=>Az_NED、なし=>Az_BODY（dstAz_relative=true）。
            assert (mode=='Az_NED')==(count>0),(row['directory'],t,name,count,mode)
            warnings[name]['alive_action_samples']+=1
            if count>0:
                warnings[name]['warning_action_samples']+=1
                if warning_started[name] is None:warning_started[name]=pre['time']
            elif warning_started[name] is not None:
                warning_runs[name].append([warning_started[name],pre['time']]);warning_started[name]=None
        for name,asset in state['fighters'].items():
            if pre['fighters'][name]['alive'] and not asset['alive']:
                deaths.append(dict(asset=name,observed_time=t,interval_start=pre['time']))
                if name in warning_started and warning_started[name] is not None:
                    warning_runs[name].append([warning_started[name],t]);warning_started[name]=None
        for name,missile in state['missiles'].items():
            if name in first_launches:continue
            target=missile['target'];truth=target.get('truth') if target else None
            launcher=name.rsplit('/Missile',1)[0];launch_time=missile['launched_time']['value']
            assert pre['time']<=launch_time<=t
            first_launches[name]=dict(missile=name,launcher=launcher,team=missile['team'],
                recorded_launch_time=launch_time,first_observed_time=t,first_observed_target=truth)
            if truth==f'{own}/{own}E':
                escort_attacks.append(dict(**first_launches[name],situation=situation(state,own,launcher)))
    for name,start in warning_started.items():
        if start is not None:warning_runs[name].append([start,frames[-1]['state']['time']])
    for name,c in warnings.items():
        assert sum(b-a for a,b in warning_runs[name])==3*c['warning_action_samples']
    own_shots=[x for x in first_launches.values() if x['team']==own]
    # 全員の残弾減少と初出ミサイル数を照合（死後もassetのログは存在）。
    for team in (own,enemy):
        spent=sum(a['remaining_missiles']-frames[-1]['state']['fighters'][k]['remaining_missiles']
            for k,a in assets.items() if a['team']==team)
        assert spent==sum(x['team']==team for x in first_launches.values())
    final=frames[-1]['state'];death=next((d for d in deaths if d['asset']==f'{own}/{own}E'),None)
    attacker_names={a['launcher'] for a in escort_attacks}
    return dict(seed=row['seed'],color=own,outcome=row['outcome'],score=row['score'],end_reason=row['end_reason'],
        simulation_seconds=final['time'],own_escort_alive=final['fighters'][f'{own}/{own}E']['alive'],
        own_fighters_alive=sum(final['fighters'][n]['alive'] for n in own_names),
        deaths=deaths,own_escort_death=death,own_launch_count=len(own_shots),
        own_targets_at_first_observation=dict(Counter(x['first_observed_target'] for x in own_shots)),
        opponent_attacks_on_own_escort=escort_attacks,
        own_launches_at_escort_attackers=[x for x in own_shots if x['first_observed_target'] in attacker_names],
        own_mws_samples={k:dict(v) for k,v in warnings.items()},own_warning_intervals=warning_runs,
        loss_timeline=[situation(f['state'],own) for f in frames
            if row['outcome']=='loss' and f['state']['time'] in (0,300,423,600,885,957)],
        own_escort_death_previous_snapshot=situation(frames[-2]['state'],own) if death and death['observed_time']==final['time'] else None,
        final_situation=situation(final,own),trace_sha256=sha(directory/'trace.jsonl.gz'))


def main():
    summary=read(ARCHIVE/'summary.json')
    rows=[diagnose(row) for row in summary['matches'] if row['repeat']==0]
    assert len(rows)==4
    data=dict(run=ARCHIVE.name,conditions=rows,analysis_script_sha256=sha(Path(__file__)),
        method='反復0のみ。3秒間隔の真値。MWSは行動前snapshotと直後decisionを照合。死後decisionを集計しない。',
        limitations=['観測した死亡時刻の精度は3秒。ミサイル標的は初出時のtruthで、後の変更/命中を断定しない。',
            'MWS区間は3秒サンプルを保持する集計で連続検出時間の厳密値ではない。',
            '距離は同時刻の3次元直線距離。射程/到達可否/遮蔽/方策が認識した脅威とは異なる。',
            '護衛喪失と回避の因果、回避を弱めた反実仮想は未検証。全4条件を性能採否に使わない。'])
    (HERE/'diagnosis_v4.json').write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    for row in rows:
        print(json.dumps({k:v for k,v in row.items() if k not in ('own_warning_intervals','own_mws_samples','final_situation')},ensure_ascii=False))


if __name__=='__main__':main()
