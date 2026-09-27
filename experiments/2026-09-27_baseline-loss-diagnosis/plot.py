"""保存データだけから、航跡消失時間と最初の護衛攻撃時の距離を図示。"""
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

HERE=Path(__file__).resolve().parent
rows=json.loads((HERE/'analysis.json').read_text())['matches']
seen=sorted([r for r in rows if r['outcome']=='loss' and r['first_attack']['seconds_since_last_seen'] is not None],
    key=lambda r:r['first_attack']['seconds_since_last_seen'])
fig,(a,b)=plt.subplots(1,2,figsize=(12,6),layout='constrained')
a.barh(range(len(seen)),[r['first_attack']['seconds_since_last_seen'] for r in seen],color='#ae3544')
a.set_yticks(range(len(seen)),[f"{r['seed']} / {r['color']}" for r in seen],fontsize=8)
a.set_xlabel('Seconds since attacker was last observed')
a.set_title('13 losses: attacker previously observed\n9 other losses: attacker never observed before launch',fontsize=10)
a.grid(axis='x',alpha=.2);a.set_axisbelow(True)
for outcome,label,color,marker in [('loss','Loss (22)','#ae3544','x'),('win','Win with escort attack (2)','#166a8f','o')]:
    selected=[r['first_attack'] for r in rows if r['outcome']==outcome and r['first_attack']]
    b.scatter([r['closest_escort_distance_km'] for r in selected],
        [r['closest_attacker_distance_km'] for r in selected],label=label,c=color,marker=marker,s=48)
b.set_xlabel('Nearest friendly fighter to own escort (km)')
b.set_ylabel('Nearest friendly fighter to attacker (km)')
b.set_title('At last action observation before first escort-directed launch\n15 wins and 1 draw had no such observed launch',fontsize=10)
b.legend(fontsize=8);b.grid(alpha=.2)
fig.suptitle('Baseline A: 40 held-out matches — descriptive diagnosis',fontsize=13)
fig.savefig(HERE/'first_attack_diagnosis.svg');fig.savefig(HERE/'first_attack_diagnosis.png',dpi=160)
plt.close(fig)
