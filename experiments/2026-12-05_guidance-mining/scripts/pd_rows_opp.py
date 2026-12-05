import json,sys,collections
recs=json.load(open(sys.argv[1]));T=15.0
rows=collections.defaultdict(set);matches=collections.defaultdict(set)
for r in recs:
    opp=r['opp'] if r['block']=='G' else 'H'
    matches[opp].add(r['match'])
    if r['striker'] is not False:continue
    for s in r['seq']:
        ft=s['t']-r['launch_t']
        if ft>T or not s['alive'] or 'off_h' not in s or s.get('mws') or s.get('nn_turn')!=s.get('applied_turn') or s['off_h']>=157.5:continue
        rows[opp].add((r['match'],r['shooter'],s['t']))
for k in sorted(matches):print(k,len(matches[k]),'matches',round(len(rows[k])/len(matches[k]),2),'PD rows/match (lower bound: rows seen while the missile is observed)')
