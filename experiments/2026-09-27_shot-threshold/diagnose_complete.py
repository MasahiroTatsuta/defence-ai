"""反復0の8試合だけを保存ログで診断。真値IDは解析に限定し方策には使わない。"""
from collections import Counter
import importlib.util
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
spec=importlib.util.spec_from_file_location('baseline_loss_diagnosis',ROOT/'experiments/2026-09-27_baseline-loss-diagnosis/analyze.py')
diag=importlib.util.module_from_spec(spec);spec.loader.exec_module(diag)


def main(raw):
    ledger=json.loads((raw/'recovery.json').read_text())
    for n,h in ledger['sha256'].items():assert diag.sha(raw/n)==h,n
    diag.ARCHIVE=raw
    records=[];brief=[]
    for row in json.loads((raw/'summary.json').read_text())['matches']:
        if row['repeat']!=0:continue
        d=diag.diagnose(row);d['variant']=row['variant']
        assert len(d['own_launches'])==row['own_missiles_fired']
        assert d['own_escort_alive']==row['own_escort_alive'] and d['own_fighters_alive']==row['own_fighters_alive']
        assert d['all_gate_counts']['accepted']==row['own_fire_commands']
        records.append(d)
        attack=d['first_attack']
        b=dict(seed=row['seed'],color=row['color'],variant=row['variant'],outcome=row['outcome'],end_time=d['end_time'],
            missiles_by_first_target=dict(Counter(m['first_target'] for m in d['own_launches'])),
            firing_times=[m['launch_time'] for m in d['own_launches']],gates=d['all_gate_counts'],
            first_escort_attack={k:attack[k] for k in ('attacker','launch_time','pre_action_time','category','remaining_missiles',
                'attacker_tracked_now','any_fighter_mws','own_prior_launches_at_attacker','closest_escort_distance_km')} if attack else None)
        brief.append(b)
    output=dict(source_run=raw.name,unique_conditions_per_variant=4,includes_repeats=False,matches=records,brief=brief,
        note='弾の初出標的と命中を区別。真値位置/機体名は診断専用。弾切れと敗戦の同時発生だけでは因果を断定しない。')
    (raw/'shot_diagnosis.json').write_text(json.dumps(output,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print(json.dumps(brief,ensure_ascii=False,indent=2))


if __name__=='__main__':main(Path(sys.argv[1]))
