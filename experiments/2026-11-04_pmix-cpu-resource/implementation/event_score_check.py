"""全stream検査後、実物理の弾数差と全Shot/Hitを得点原票へ独立照合。"""
from collections import Counter
import math

def verify(physical,events,result):
    if not physical or physical[0]['kind']!='reset' or physical[-1]['kind']!='step':
        raise ValueError('complete initial/final physical frames required')
    start=physical[0]['state'];end=physical[-1]['state']
    initial=start['fighters'];final=end['fighters']
    if set(initial)!=set(final) or len(initial)!=10:raise ValueError('all ten fighters, including dead, required')
    hits=Counter();shots=Counter();launched={t:0 for t in ('Red','Blue')};seen=set()
    for name,a in initial.items():
        b=final[name];team=a['team']
        if team not in launched or b['team']!=team:raise ValueError('fighter team mismatch')
        x,y=a['remaining_missiles'],b['remaining_missiles']
        if type(x) is not int or type(y) is not int or not 0<=y<=x:raise ValueError('invalid missile inventory')
        launched[team]+=x-y
    for team in launched:
        if sum(a['team']==team for a in initial.values())!=5:raise ValueError('five fighters per team required')
    for row in events:
        when=row['time']
        if type(when) not in (int,float) or not math.isfinite(when) or not start['time']<=when<=end['time']:
            raise ValueError('event outside match interval')
        if row['kind']=='Shot':
            team=row['team']
            if team not in launched or row['missile'] in seen:raise ValueError('duplicate or unknown-team Shot')
            seen.add(row['missile']);shots[team]+=1
        elif row['kind']=='Hit':
            if row['team'] not in launched:raise ValueError('unknown-team Hit')
            hits[row['team']]+=1
        elif row['kind']!='Crash':raise ValueError('unexpected event type')
    d=next(iter(result['details'].values()))['diagnostics']
    if d['spent_time']!=end['time'] or any(d['launched_missiles'][t]!=launched[t] or shots[t]!=launched[t] or d['hit_counts'][t]!=hits[t] for t in launched):
        raise ValueError('official counters differ from full physical/event streams')
    return dict(status='passed',launched_missiles=launched,hit_counts={t:hits[t] for t in launched},shot_counts={t:shots[t] for t in launched},hit_count_not_capped_by_shot_count=True)
