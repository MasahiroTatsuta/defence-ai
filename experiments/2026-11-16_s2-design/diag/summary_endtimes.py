import json,statistics as st,collections
M=json.load(open('matches.json'))
def med(x):
    x=[v for v in x if v is not None];return (round(st.median(x)),len(x)) if x else (None,0)
def q(x,p):
    x=sorted(v for v in x if v is not None)
    return round(x[int(p*(len(x)-1))]) if x else None
print('calib steps*3 vs t_end:',collections.Counter(round(m['steps']*3-m['t_end']) for m in M).most_common(5))
print('end reasons',collections.Counter((m['variant'],m['end']) for m in M))
for m in M:
    if m['end']!='ELIMINATION':print(m['card'],m['end'],m['steps'],m['t_end'],m['S'])
for var in ('R0','S1a','S1b'):
    for res,name in ((1,'win'),(0,'loss')):
        mm=[m for m in M if m['variant']==var and (m['S']>0.5)==bool(res) and m['S']!=0.5]
        if not mm:continue
        te=[m['t_end'] for m in mm]
        print(f"{var} {name} n={len(mm)} t_end med={med(te)[0]} q10={q(te,.1)} q25={q(te,.25)} q75={q(te,.75)} q90={q(te,.9)} min={min(te)} | reach40 n={sum(m['reach']['40'] is not None for m in mm)} med={med([m['reach']['40'] for m in mm])[0]} | reach100 med={med([m['reach']['100'] for m in mm])} reach60={med([m['reach']['60'] for m in mm])} reach20={med([m['reach']['20'] for m in mm])} | min_dist med={med([m['min_dist'] for m in mm])[0]} | first_track med={med([m['first_track'] for m in mm])[0]} | alive_end {st.mean(m['alive_end'] for m in mm):.2f} opp_alive {st.mean(m['alive_opp'] for m in mm):.2f}")
