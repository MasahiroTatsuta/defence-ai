"""補助診断：P1/D2の迎撃担当（侵入航跡への担当）が出た行で、担当機の残弾はあるか。役割別の残弾の時間変化。D2追試GブロックD2腕240試合。判定に使わない。"""
import glob, json, lzma, statistics as st, collections
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
role_ammo = defaultdict(lambda: defaultdict(list)); asg = defaultdict(list); reasons = collections.Counter(); first_asg = []
shots = collections.Counter()
for d in sorted(glob.glob(str(ROOT / '2026-11-21_d2-confirmation/runs/*/job01/recovered/files/*/matches/*_G_*_D2_normal'))):
    d = Path(d); prev = {}; seen_first = set()
    for line in lzma.open(d / 's1_legal.jsonl.xz'):
        r = json.loads(line); inp = r['input']; t = inp['t']; me = r['fighter']
        own = next(f for f in inp['friends'] if f['name'] == inp['own']); a = own['ammo']
        p1 = r['decision'].get('p1') or {}; reason = p1.get('reason'); reasons[reason] += 1
        role = 'striker' if reason == 'striker' else ('support_assigned' if p1.get('track_index') is not None else 'support_other')
        role_ammo[role][int(t // 150) * 150].append(a)
        if role == 'support_assigned':
            asg[int(t // 300) * 300].append(a)
        if me in prev and a < prev[me][0]:
            shots[(prev[me][1], int(prev[me][2] // 300) * 300)] += prev[me][0] - a
        prev[me] = (a, role, t)
out = dict(p1_reasons=dict(reasons.most_common()),
           ammo_by_role={k: {str(b): dict(n=len(v), median=st.median(v), zero_share=round(sum(x == 0 for x in v) / len(v), 3)) for b, v in sorted(bs.items()) if len(v) >= 20} for k, bs in role_ammo.items()},
           assigned_rows_ammo={str(b): dict(n=len(v), zero_share=round(sum(x == 0 for x in v) / len(v), 3), median=st.median(v)) for b, v in sorted(asg.items())},
           shots_by_role_and_time={f'{k[0]}@{k[1]}': v for k, v in sorted(shots.items())})
(Path(__file__).parent / 'assign_ammo_result.json').write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n')
print(json.dumps(out, ensure_ascii=False, indent=1))
