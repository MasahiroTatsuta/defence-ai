"""次の規則案のための診断（新しい対戦0、判定に使わない）。W1独立追試のGブロックW1腕（240試合）の合法記録（s1_legal）だけを読む。
- 「侵入航跡が無い支援機」（P1の理由 'no incoming track'）の高度・速さ・自軍護衛からの距離の時間変化
- 各試合で最初に支援機の担当（P1の理由が 'no incoming track'/'striker' 以外）が出た時刻と、そのときの支援機と自軍護衛の距離
- 試合結果と、t=300秒前後の支援機の自軍護衛からの距離（観察の相関のみ、因果ではない）"""
import glob, json, lzma, math, statistics as st
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main():
    files = sorted(glob.glob(str(ROOT / '2026-11-20_w1-confirmation/runs/*/job01/recovered/files/*/matches/*_G_*_W1_normal')))
    series = defaultdict(lambda: defaultdict(list)); first = []; near300 = []
    for d in files:
        d = Path(d); check = json.loads((d / 'check.json').read_text()); seen = None; at300 = []; team = None
        for line in lzma.open(d / 's1_legal.jsonl.xz'):
            r = json.loads(line); d1 = r['decision']; inp = r['input']; t = inp['t']; team = r['team']
            reason = d1['p1']['reason']
            own = next(x for x in inp['friends'] if x['name'] == inp['own']); esc = inp['escort']
            dist = math.dist(own['p'][:2], esc['p'][:2]) / 1000; alt = -own['p'][2]; v = math.hypot(*own['v'][:2])
            role = 'striker' if reason == 'striker' else ('support_no_incoming' if reason == 'no incoming track' else 'support_incoming')
            b = int(t // 60) * 60
            series[role][b].append((alt, v, dist))
            if role == 'support_incoming' and seen is None:
                seen = dict(t=t, reason=reason, support_to_own_escort_km=dist)
            if role != 'striker' and 290 <= t <= 310:
                at300.append(dist)
        score = check['scores'][team]
        if seen: first.append(seen)
        if at300: near300.append((st.mean(at300), score))
    out = dict(matches=len(files), series={})
    for role, bins in series.items():
        out['series'][role] = {str(b): dict(rows=len(v), altitude_m_median=round(st.median(x[0] for x in v)), speed_mps_median=round(st.median(x[1] for x in v)),
                                            to_own_escort_km_median=round(st.median(x[2] for x in v), 1)) for b, v in sorted(bins.items()) if len(v) >= 20}
    out['first_support_assignment'] = dict(matches=len(first), t_median=st.median(x['t'] for x in first),
                                           support_to_own_escort_km_median=round(st.median(x['support_to_own_escort_km'] for x in first), 1),
                                           reasons={k: sum(x['reason'] == k for x in first) for k in {x['reason'] for x in first}})
    near300.sort(); h = len(near300) // 2
    out['score_by_support_distance_at_300s'] = dict(closer_half=dict(matches=h, mean_distance_km=round(st.mean(x[0] for x in near300[:h]), 1), mean_score=round(st.mean(x[1] for x in near300[:h]), 4)),
                                                    farther_half=dict(matches=len(near300) - h, mean_distance_km=round(st.mean(x[0] for x in near300[h:]), 1), mean_score=round(st.mean(x[1] for x in near300[h:]), 4)),
                                                    note='observational only (confounded by the opponent and the match state); not a causal estimate')
    (Path(__file__).parent / 'result.json').write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n')
    print(json.dumps({k: v for k, v in out.items() if k != 'series'}, ensure_ascii=False, indent=1))
    for role in out['series']:
        print(role, {b: (x['altitude_m_median'], x['speed_mps_median'], x['to_own_escort_km_median']) for b, x in list(out['series'][role].items())[::2]})


if __name__ == '__main__':
    main()
