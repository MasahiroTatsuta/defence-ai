"""補助診断：支援機の弾温存（W2案）をD2追試GブロックD2腕240試合の実記録に当てた見込み。判定に使わない。
支援機（S1の突破役でない）で、P1/D2の担当（'engage the assigned incoming track'）でない行のうち、自機の残弾≤K かつ 適用後のtarget k≥1 が護衛と識別できない航跡を指す行（差し替え行）の数と、
その行の直後に自機の残弾が減った数（温存で撃たなくなる見込みの弾数、粗い上限）。
`--exempt-incoming` で、侵入航跡（d2_reference.incoming）を指す行も除く（W2設計案1章の例外込み）。"""
import glob, json, lzma, math, statistics as st, sys, collections
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / '2026-11-22_n1-source/helpers'))
from s1_reference import is_escort_track
from d2_reference import incoming
EXEMPT_INCOMING = '--exempt-incoming' in sys.argv
Ks = (1, 2, 3); rows = {k: [] for k in Ks}; saved = {k: [] for k in Ks}; assigned_zero = []; assigned_rows = []
for d in sorted(glob.glob(str(ROOT / '2026-11-21_d2-confirmation/runs/*/job01/recovered/files/*/matches/*_G_*_D2_normal'))):
    recs = [json.loads(l) for l in lzma.open(Path(d) / 's1_legal.jsonl.xz')]
    cnt = {k: 0 for k in Ks}; sv = {k: 0 for k in Ks}; last = {}; az = 0; ar = 0
    for r in recs:
        inp = r['input']; me = r['fighter']; own = next(f for f in inp['friends'] if f['name'] == inp['own']); a = own['ammo']
        if me in last:
            pa, flag = last[me]
            for k in Ks:
                if flag[k] and a < pa: sv[k] += pa - a
        p1 = r['decision'].get('p1') or {}; reason = p1.get('reason')
        if reason == 'engage the assigned incoming track':
            ar += 1; az += a == 0
        tgt = int(r['applied_action']['target']); en = inp['enemies']
        hit = {k: False for k in Ks}
        if reason not in ('striker', 'engage the assigned incoming track') and tgt >= 1 and tgt <= min(len(en), 5):
            p, v = en[tgt - 1]
            if not is_escort_track(tuple(p), tuple(v)) and not (EXEMPT_INCOMING and incoming(p, v, inp['escort']['p'])):
                for k in Ks:
                    if a <= k: hit[k] = True; cnt[k] += 1
        last[me] = (a, hit)
    for k in Ks: rows[k].append(cnt[k]); saved[k].append(sv[k])
    assigned_zero.append(az); assigned_rows.append(ar)
out = {f'K={k}': dict(rows_per_match_mean=round(st.mean(rows[k]), 1), rows_median=st.median(rows[k]), zero_row_matches=sum(x == 0 for x in rows[k]),
                      shots_after_rows_per_match_mean=round(st.mean(saved[k]), 2)) for k in Ks}
out['assigned_rows_per_match_mean'] = round(st.mean(assigned_rows), 1); out['assigned_rows_with_zero_ammo_per_match_mean'] = round(st.mean(assigned_zero), 1)
(Path(__file__).parent / ('reserve_projection_exempt_incoming.json' if EXEMPT_INCOMING else 'reserve_projection.json')).write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n')
print(json.dumps(out, ensure_ascii=False, indent=1))
