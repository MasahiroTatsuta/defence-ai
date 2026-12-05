"""PD（発射後の背向け）が当たる行の見込み：支援機・自機MWSなし・ほかの規則がturnを変えていない（nn_turn==applied_turn）・
自機の弾の飛翔時間が T 秒以内の deploy 行（同じ機体・同じ時刻は1行）。目標が既に真後ろ±22.5°なら変わらないので別に数える。"""
import json,sys,collections,math
recs=json.load(open(sys.argv[1]));T=float(sys.argv[2]) if len(sys.argv)>2 else 15.0
def wrap(a):return (a+180.0)%360.0-180.0
rows=set();already=set();matches=set()
for r in recs:
    matches.add(r['match'])
    if r['striker'] is not False:continue
    for s in r['seq']:
        ft=s['t']-r['launch_t']
        if ft>T or not s['alive'] or 'off_h' not in s:continue
        if s.get('mws') or s.get('nn_turn')!=s.get('applied_turn'):continue
        key=(r['match'],r['shooter'],s['t'])
        if s['off_h']>=157.5:already.add(key)
        else:rows.add(key)
n=len(matches)
print(f'T={T}s team-matches {n}: PD rows that change the heading command {len(rows)/n:.2f}/match, already directly away {len(already-rows)/n:.2f}/match')
