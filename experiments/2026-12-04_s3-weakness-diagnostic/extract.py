"""S3系統の弱さの診断（新しい対戦0、判定に使わない）：手元の原票の合法入力trace（s1_legal.jsonl.xz）を、機体ごとの短い行に縮める。
使うのは、こちらの合法入力（自機・味方の位置・速度・残弾、自軍護衛、観測航跡の位置・速度、自機MWS）と、こちらの判断の記録（mode・strikers・各規則の差し替え）だけ。
相手の真値・内部オブジェクトは読まない（結果は validation_results.json の公式の値と match.log の winner 行）。
出力：/private/tmp/.../s3weak/<dataset>.jsonl.gz（1試合1行）。xzは1行ずつstreamで読む。
使い方：nice -n 10 python3 -B extract.py <dataset名> <runsのdir> [...]"""
import gzip, json, lzma, math, os, re, sys
from pathlib import Path

OUT = Path('/private/tmp/claude-501/s/948434886420/scratchpad/s3weak')
# 相手護衛の航跡の判定（s1_reference.is_escort_track と同じ値：公開ルールの周回 x=+120km、高度10,000m、水平速度180〜330m/s）
ESC_X = (105000., 155000.); ESC_ALT = 10000.; ESC_TOL = 500.; ESC_SP = (180., 330.)


def is_escort_track(p, v):
    sp = math.hypot(v[0], v[1])
    return ESC_X[0] <= p[0] <= ESC_X[1] and abs(-p[2] - ESC_ALT) <= ESC_TOL and ESC_SP[0] <= sp <= ESC_SP[1]


def track_geom(op, ov, p, v):
    """自機(op,ov)から航跡(p,v)：3次元距離、航跡の高度、接近速度（正＝近づく）、自機の進行方向から見た方位のずれ（度）。"""
    d = [p[i] - op[i] for i in range(3)]
    r = math.sqrt(sum(x * x for x in d))
    rv = [v[i] - ov[i] for i in range(3)]
    closing = -sum(d[i] * rv[i] for i in range(3)) / r if r > 1e-6 else 0.
    hs = math.hypot(ov[0], ov[1])
    off = None
    if hs > 1e-6 and math.hypot(d[0], d[1]) > 1e-6:
        a = math.atan2(d[1], d[0]) - math.atan2(ov[1], ov[0])
        off = abs(math.degrees((a + math.pi) % (2 * math.pi) - math.pi))
    return r, -p[2], closing, off


def outcome(match_dir, color):
    w = None
    try:
        for line in open(match_dir / 'match.log', errors='replace'):
            m = re.match(r'winner=\s*(\S*)', line.strip())
            if m: w = m.group(1)
    except FileNotFoundError:
        pass
    res = dict(winner=w)
    try:
        d = json.load(open(match_dir / '0' / 'validation_results.json'))['details']['0']
        other = 'Red' if color == 'Blue' else 'Blue'
        res.update(own_score=d['scores'][color], end_reason=d['endReason'], step_count=d['step_count'],
                   alive_own=d['numAlives'][color], alive_opp=d['numAlives'][other])
    except Exception as e:
        res['result_error'] = repr(e)[:200]
    if w in ('Red', 'Blue'): res['win'] = 1.0 if w == color else 0.0
    elif w is not None: res['win'] = 0.5
    return res


def compact_row(r):
    i = r['input']; d = r.get('decision') or {}; own = i['own']
    me = next(f for f in i['friends'] if f['name'] == own)
    op, ov = me['p'], me['v']
    nearest = None; n40 = n60 = n80 = 0; esc = None; above = 0
    for p, v in i['enemies']:
        rr, alt, cl, off = track_geom(op, ov, p, v)
        if is_escort_track(p, v):
            if esc is None or rr < esc[0]: esc = (rr, alt)
            continue
        if rr <= 40000: n40 += 1
        if rr <= 60000: n60 += 1
        if rr <= 80000: n80 += 1
        if nearest is None or rr < nearest[0]: nearest = (rr, alt, cl, off, math.sqrt(sum(x * x for x in v)))
    aa = r.get('applied_action') or {}; nn = r.get('nn_action') or {}
    tgt = int(aa.get('target', 0)); tinfo = None
    if 0 < tgt <= len(i['enemies']):
        p, v = i['enemies'][tgt - 1]
        rr, alt, cl, off = track_geom(op, ov, p, v)
        tinfo = (round(rr), round(alt), round(cl, 1), 1 if is_escort_track(p, v) else 0)
    s3 = d.get('s3') or {}; g2 = d.get('g2') or {}; l1 = d.get('l1') or {}
    return dict(
        t=i['t'], x=round(op[0]), y=round(op[1]), alt=round(-op[2]), spd=round(math.sqrt(sum(x * x for x in ov)), 1),
        vz=round(-ov[2], 1), ammo=me['ammo'], mws=1 if i.get('own_mws') else 0, nmws=len(r.get('mws_directions') or []),
        mode=d.get('mode'), striker=1 if own in (d.get('strikers') or []) else 0,
        s3=1 if s3.get('applied') else 0, g2=1 if g2.get('applied') else 0, guard=1 if l1.get('guard') == own else 0,
        pitch=aa.get('pitch'), nn_pitch=nn.get('pitch'), turn=aa.get('turn'), tgt=tgt, nn_tgt=nn.get('target'),
        thr=aa.get('shotThreshold'), itv=aa.get('shotInterval'),
        near=None if nearest is None else (round(nearest[0]), round(nearest[1]), round(nearest[2], 1),
                                           None if nearest[3] is None else round(nearest[3], 1), round(nearest[4], 1)),
        n40=n40, n60=n60, n80=n80, esc=None if esc is None else (round(esc[0]), round(esc[1])), tinfo=tinfo,
        nfr=len(i['friends']), ntr=len(i['enemies']))


def match_summary(dataset, match_dir):
    card = json.load(open(match_dir / 'card.json'))
    color = card['color']
    fighters = {}; seen_friends = {}
    with lzma.open(match_dir / 's1_legal.jsonl.xz', 'rt') as fh:
        for line in fh:
            r = json.loads(line)
            if r.get('kind') != 'deploy' or r.get('team') != color: continue
            row = compact_row(r)
            fighters.setdefault(r['input']['own'], []).append(row)
            t = row['t']
            for f in r['input']['friends']:
                seen_friends[f['name']] = max(seen_friends.get(f['name'], -1), t)
    for k in fighters: fighters[k].sort(key=lambda z: z['t'])
    end_t = max((rows[-1]['t'] for rows in fighters.values()), default=None)
    return dict(dataset=dataset, card_id=card['card_id'], arm=card.get('variant'), opponent=card.get('opponent'), color=color,
                block=card.get('block'), seed=card.get('seed'), phase=card.get('phase'), unit=card.get('unit'),
                path=str(match_dir), end_t=end_t, last_seen=seen_friends, **outcome(match_dir, color), fighters=fighters)


def main():
    dataset = sys.argv[1]; roots = [Path(x) for x in sys.argv[2:]]
    OUT.mkdir(parents=True, exist_ok=True)
    dirs = sorted({p.parent for root in roots for p in root.rglob('s1_legal.jsonl.xz')})
    seen = set(); n = 0; dup = 0; err = 0
    with gzip.open(OUT / f'{dataset}.jsonl.gz', 'wt') as out:
        for md in dirs:
            try:
                cid = json.load(open(md / 'card.json'))['card_id']
            except Exception:
                err += 1; continue
            if cid in seen: dup += 1; continue
            seen.add(cid)
            try:
                out.write(json.dumps(match_summary(dataset, md), separators=(',', ':')) + '\n'); n += 1
            except Exception as e:
                err += 1; print('ERR', md, repr(e)[:300], flush=True)
    print(json.dumps(dict(dataset=dataset, matches=n, duplicates_skipped=dup, errors=err)), flush=True)


if __name__ == '__main__':
    main()
