"""L2設計の記録5：Hブロックの同じseedで色を入れ替えた2戦（Q1が赤／Q1が青、相手W2）は、規則が効く前は同じ試合か（新しい対戦0、判定に使わない）。
相手側の記録は無いので、初期配置（initial_physics）の一致と、終了時刻の一致・Q1の得点の和（ちょうど1.0なら同じ試合を両側から見たもの）を数える。
Gブロックで最後まで同じ試合だった組の割合（pair_identity.json）と比べる。出力 h_pair_identity.json。"""
import json,glob
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];out={}
for d in ('2026-11-24_q1-exploration','2026-11-24_q1-confirmation'):
    c=Counter()
    for rm in sorted(glob.glob(str(ROOT/f'experiments/{d}/runs/*/job01/recovered/files/*/matches/*_H_*_W2_Red_Q1_normal'))):
        bm=rm.replace('_Red_','_Blue_')
        a=json.load(open(rm+'/0/validation_results.json'))['details']['0'];b=json.load(open(bm+'/0/validation_results.json'))['details']['0']
        sa=json.load(open(rm+'/check.json'))['scores']['Red'];sb=json.load(open(bm+'/check.json'))['scores']['Blue']
        c['pairs']+=1
        c['same_initial_physics']+=json.load(open(rm+'/initial_physics.json'))==json.load(open(bm+'/initial_physics.json'))
        same_end=a['diagnostics']['spent_time']==b['diagnostics']['spent_time'];c['same_end_time']+=same_end
        c['score_sum_exactly_1']+=abs(sa+sb-1.0)<1e-12
        c['same_end_and_sum_1']+=same_end and abs(sa+sb-1.0)<1e-12
    out[d]=dict(c)
(Path(__file__).with_name('h_pair_identity.json')).write_text(json.dumps(out,indent=1)+'\n');print(json.dumps(out,indent=1))
