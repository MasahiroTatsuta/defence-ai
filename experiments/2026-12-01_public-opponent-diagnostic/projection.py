"""S3の見込み（新しい対戦0）：Q2探索のQ2腕（G・H、360試合）の合法記録 s1_legal で、
- 突破役がS1の介入中（mode が STRIKE/SEARCH、intervenes）の行数＝S3の高度保持が当たる行（1試合あたり）、そのときの突破役の高度、
- 突破役の自機MWS中の行（R0の回避を保つ行）、
- E1が止めた行（相手護衛の航跡まで40km超）のうち60km以内の行（高い突破役なら撃てるようになる距離帯。Q2では低空なので参考値）。
出力 projection.json。"""
import json, lzma, statistics
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]


def main():
    per = {'G': [], 'H': []}; alts = []
    for m in sorted((ROOT / 'experiments/2026-11-30_q2-exploration').glob('runs/*/job01/recovered/files/*/matches/*_Q2_*')):
        card = json.loads((m / 'card.json').read_text())
        if card['variant'] != 'Q2': continue
        hold = relax = mws = 0
        for line in lzma.open(m / 's1_legal.jsonl.xz'):
            r = json.loads(line)
            if r['kind'] != 'deploy' or not r.get('S1'): continue
            dec = r['decision']; inp = r['input']; own = inp['own']
            if own not in (dec.get('strikers') or []): continue
            if dec.get('mode') in ('STRIKE', 'SEARCH') and dec.get('intervenes'):
                hold += 1
                if float(inp['t']) >= 180: alts.append(-next(f for f in inp['friends'] if f['name'] == own)['p'][2])
            elif dec.get('mode') == 'R0_EVADE':
                mws += 1
            e = dec.get('e1') or {}
            if e.get('applied') and e.get('range') is not None and e['range'] <= 60000: relax += 1
        per[card['block']].append(dict(hold=hold, relax=relax, mws=mws))
    out = {b: dict(matches=len(x), hold_rows_mean=statistics.mean(p['hold'] for p in x), hold_rows_median=statistics.median(p['hold'] for p in x),
                   hold_rows_min=min(p['hold'] for p in x), striker_mws_rows_mean=statistics.mean(p['mws'] for p in x),
                   e1_blocked_40_60km_rows_mean=statistics.mean(p['relax'] for p in x)) for b, x in per.items()}
    out['striker_altitude_median_after_180s_Q2'] = statistics.median(alts)
    Path(__file__).with_name('projection.json').write_text(json.dumps(out, indent=1) + '\n'); print(out)


if __name__ == '__main__':
    main()
