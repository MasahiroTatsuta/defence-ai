import json,sys,collections,math
recs=json.load(open(sys.argv[1]))
def mid(seq):
    out=[]
    for s in seq:
        if s['mode']=='SELF':break
        out.append(s)
    return out
matches=collections.defaultdict(lambda:dict(n=0,elig=0,elig_nn=0,hits=0))
elig_rows=collections.Counter()
for r in recs:
    k=(r['match']);mm=matches[k];mm['n']+=1
    if r['gone'] and r['hit']:mm['hits']+=1
    m=mid(r['seq'])
    # 規則が効く場面：撃った機体が生きていて、MWSが無く、旋回がNNのまま（他の規則が介入していない）で、目標が機首から60°超
    hit_rows=[s for s in m if s['alive'] and 'off_h' in s and not s.get('mws') and s.get('nn_turn')==s.get('applied_turn') and s['off_h']>60]
    rows_nn=[s for s in m if s['alive'] and 'off_h' in s and not s.get('mws') and s.get('nn_turn')==s.get('applied_turn')]
    if hit_rows:mm['elig']+=1
    elig_rows['mid_obs']+=len(m);elig_rows['nn_noMWS_obs']+=len(rows_nn);elig_rows['would_change_obs']+=len(hit_rows)
    elig_rows['striker_change' if r['striker'] else 'support_change']+=len(hit_rows)
nm=len(matches)
print('team-matches',nm,'missiles/match',round(sum(v['n'] for v in matches.values())/nm,2),'inferred hits/match (gone only)',round(sum(v['hits'] for v in matches.values())/nm,2))
print('missiles per match with at least one mid-course obs where the rule would act:',round(sum(v['elig'] for v in matches.values())/nm,2))
print(dict(elig_rows),'rows per match the rule would change:',round(elig_rows['would_change_obs']/nm,2))
