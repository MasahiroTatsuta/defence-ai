import json, collections
rows = [json.loads(l) for l in open('threat.jsonl')]
def q(xs):
    xs = sorted(x for x in xs if x is not None)
    return [xs[int(len(xs)*f)] for f in (.1, .25, .5, .75, .9)] if xs else None
for R, C in ((30000, 0.0), (40000, 0.0), (40000, 0.3), (50000, 0.0), (60000, 0.0)):
    pre = []; frac_climb = []; frac_all = []; deaths = 0; pre_threat = 0
    for r in rows:
        for me, s in r['seq'].items():
            thr = [x for x in s if x[2] and x[2][0] <= R and x[2][3] > C]
            # 落ちた突破役：落ちる前30秒に脅威の行があったか
            if me in r['dead'] and r['dead'][me] <= r['hg_trigger'] + 120:
                deaths += 1
                w = [x for x in s if r['dead'][me] - 30 <= x[0] <= r['dead'][me]]
                if any(x[2] and x[2][0] <= R and x[2][3] > C for x in w): pre_threat += 1
            # HR(a) が当たった行のうち、脅威の行の割合（一時停止で上昇が止まる割合）
            h = [x for x in s if x[4]]
            if h: frac_climb.append(sum(1 for x in h if x[2] and x[2][0] <= R and x[2][3] > C) / len(h))
    print(f'R={R/1000:.0f}km cos>{C}: striker deaths within 120s of trigger {deaths}, with a threat in the 30s before death {pre_threat} ({pre_threat/deaths:.2f}); '
          f'share of HR(a) rows that would pause q10-90 {[round(x,2) for x in q(frac_climb)]}, mean {sum(frac_climb)/len(frac_climb):.2f}')
