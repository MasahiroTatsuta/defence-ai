"""補助診断：自軍戦闘機の残弾（合法観測 friends[].ammo）の時間変化と、長い試合（300step＝約900秒以上）での残弾。D2追試GブロックD2腕240試合。判定に使わない。"""
import glob, json, lzma, statistics as st
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
bins = defaultdict(list); alive_bins = defaultdict(list); longm = []
for d in sorted(glob.glob(str(ROOT / '2026-11-21_d2-confirmation/runs/*/job01/recovered/files/*/matches/*_G_*_D2_normal'))):
    d = Path(d); v = json.loads((d / '0' / 'validation_results.json').read_text())['details']['0']; card = json.loads((d / 'card.json').read_text())
    snap = {}
    for line in lzma.open(d / 's1_legal.jsonl.xz'):
        r = json.loads(line); t = r['input']['t']
        snap[t] = (sum(f['ammo'] for f in r['input']['friends']), len(r['input']['friends']))
    for t, (a, n) in snap.items():
        bins[int(t // 150) * 150].append(a); alive_bins[int(t // 150) * 150].append(n)
    win = v['scores'][card['color']] > .5
    if v['step_count'] >= 300:
        t900 = min(snap, key=lambda t: abs(t - 900)); longm.append(dict(card=card['card_id'], win=win, steps=v['step_count'], ammo_900=snap[t900][0], alive_900=snap[t900][1], own_alive_end=v['numAlives'][card['color']], opp_alive_end=v['numAlives']['Red' if card['color'] == 'Blue' else 'Blue']))
out = dict(team_ammo_median={str(b): st.median(x) for b, x in sorted(bins.items()) if len(x) >= 20},
           fighters_alive_median={str(b): st.median(x) for b, x in sorted(alive_bins.items()) if len(x) >= 20}, long_matches=longm)
(Path(__file__).parent / 'ammo_result.json').write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n')
print(out['team_ammo_median']); print(out['fighters_alive_median'])
for m in longm: print(m)
