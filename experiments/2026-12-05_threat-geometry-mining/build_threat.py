"""extract_threat.py の出力から、解析用の表を作る（scratchpad/thr/derived）。
- rows60.csv.gz：最寄りの相手戦闘機（相手護衛でない航跡）が60km以内・自機MWSなしの全行に、結果（60/120秒以内の撃墜、30/60秒以内の自機MWSの始まり、30秒以内の発射）を付けたもの
- episodes.csv.gz：機体ごとに、最寄りの相手戦闘機が初めて D km（D＝40・60）以内に入った行（入口）と、その後2行の turn
- teams.csv.gz：陣営試合
結果の打ち切り：試合の終わりまでの残りが窓より短く、その間に出来事が無い行は空（解析で除く）。"""
import csv, glob, gzip, json, math
from collections import defaultdict
from pathlib import Path

THR = Path('/private/tmp/claude-501/s/948434886420/scratchpad/thr')
DER = THR / 'derived'
TURN = [-45, -30, -15, -10, -5, 0, 5, 10, 15, 30, 45]
PITCH = [-45, -30, -15, -10, -5, 0, 5, 10, 15]


def wrap(a):
    return (a + 180.) % 360. - 180.


def opp_type(opp):
    if opp in ('BMF', 'BMR', 'BMA'): return 'BM'
    if opp in ('HS3', 'HK2'): return 'hunter'
    if opp in ('B26', 'A25'): return 'nn3s'
    return 'self'


def event_within(t, end_t, times, w):
    """t より後 w 秒以内に times のどれかがあれば1、無く打ち切りなら None、無ければ0"""
    for s in times:
        if t < s <= t + w:
            return 1
    if end_t is not None and end_t - t < w:
        return None
    return 0


def main():
    DER.mkdir(parents=True, exist_ok=True)
    teams = {}
    for f in sorted(glob.glob(str(THR / 'teams_*.jsonl'))):
        for line in open(f):
            j = json.loads(line)
            if 'error' in j: continue
            teams[(j['dir'], j['card'], j['team'])] = j
    fighters = {}
    for f in sorted(glob.glob(str(THR / 'fighters_*.jsonl'))):
        for line in open(f):
            j = json.loads(line)
            fighters[(j['dir'], j['card'], j['team'], j['f'])] = j
    tid = {k: i for i, k in enumerate(sorted(teams))}
    with gzip.open(DER / 'teams.csv.gz', 'wt', newline='') as fh:
        w = csv.writer(fh); cols = ['tid', 'dir', 'card', 'team', 'var', 'opp', 'otype', 'blk', 'col', 'seed', 'score', 'win', 'end_t', 'hits', 'launched', 'opp_hits', 'opp_launched', 'alive', 'opp_alive']
        w.writerow(cols)
        for k, j in teams.items():
            w.writerow([tid[k], j['dir'], j['card'], j['team'], j['var'], j['opp'], opp_type(j['opp']), j['blk'], j['col'], j['seed'], j['score'], j['win'], j['end_t'],
                        j['hits'], j['launched'], j['opp_hits'], j['opp_launched'], j['alive'], j['opp_alive']])
    rcols = ['tid', 'f', 't', 'role', 'ovr_turn', 'ovr_pitch', 'turn', 'pitch', 'beta', 'away', 'R', 'alt', 'e_alt', 'e_aspect', 'e_spd', 'closing', 'n40', 'ammo', 'spd',
             'dead60', 'dead120', 'mws30', 'mws60', 'fire30', 'tgt_is_thr']
    ecols = ['D', 'tid', 'f', 't', 'role', 'ovr0', 'ovr1', 'ovr2', 'turn0', 'turn1', 'turn2', 'pitch0', 'beta', 'R', 'alt', 'e_alt', 'e_aspect', 'closing', 'ammo', 'n40',
             'dead60', 'dead120', 'mws30', 'mws60']
    n_rows = 0; n_eps = 0
    with gzip.open(DER / 'rows60.csv.gz', 'wt', newline='') as fr, gzip.open(DER / 'episodes.csv.gz', 'wt', newline='') as fe:
        wr = csv.writer(fr); wr.writerow(rcols); we = csv.writer(fe); we.writerow(ecols)
        for f in sorted(glob.glob(str(THR / 'rows_*.csv.gz'))):
            def matches():
                # 1試合の行は続けて書かれているので、試合ごとにまとめて読む（メモリを小さく保つ）
                cur = None; per = defaultdict(list)
                for r in csv.DictReader(gzip.open(f, 'rt')):
                    k = (r['dir'], r['card'], r['team'])
                    if k != cur and per:
                        yield per; per = defaultdict(list)
                    cur = k; per[k + (r['f'],)].append(r)
                if per: yield per
            for key, lst in ((k, v) for per in matches() for k, v in per.items()):
                tk = key[:3]
                if tk not in teams: continue
                fi = fighters.get(key)
                if fi is None: continue
                death = [fi['death_t']] if fi['death_t'] is not None else []
                end_t = fi['end_t']; ms = fi['mws_starts']
                lst.sort(key=lambda r: float(r['t']))
                # 発射（launch_flag）の時刻
                fires = [float(r['t']) for r in lst if r['lf'] == '1']
                ts = [float(r['t']) for r in lst]
                for i, r in enumerate(lst):
                    t = float(r['t']); R = float(r['R'])
                    if R > 60000.: continue
                    beta = float(r['beta']); delta = TURN[int(r['ap_turn'])]
                    away = (abs(wrap(beta - delta)) - abs(beta)) / 45.
                    out = [tid[tk], key[3], t, r['role'], r['ovr_turn'], r['ovr_pitch'], delta, PITCH[int(r['ap_pitch'])], beta, round(away, 4), R, r['alt'], r['e_alt'],
                           r['e_aspect'], r['e_spd'], r['closing'], r['n40'], r['ammo'], r['spd'],
                           event_within(t, end_t, death, 60), event_within(t, end_t, death, 120), event_within(t, end_t, ms, 30), event_within(t, end_t, ms, 60),
                           event_within(t, end_t, [x for x in fires if x > t], 30), r['tgt_is_thr']]
                    wr.writerow(['' if x is None else x for x in out]); n_rows += 1
                for D in (40000., 60000.):
                    idx = next((i for i, r in enumerate(lst) if float(r['R']) <= D), None)
                    if idx is None: continue
                    r = lst[idx]; t = float(r['t'])
                    nxt = []
                    for k in (1, 2):
                        j = idx + k
                        # 次の行が3秒後（MWSの行・100km超の行で途切れていない）ときだけ使う
                        if j < len(lst) and abs(float(lst[j]['t']) - (t + 3. * k)) < .5:
                            nxt.append(lst[j])
                        else:
                            nxt.append(None); break
                    while len(nxt) < 2: nxt.append(None)
                    out = [int(D / 1000), tid[tk], key[3], t, r['role'], r['ovr_turn'],
                           '' if nxt[0] is None else nxt[0]['ovr_turn'], '' if nxt[1] is None else nxt[1]['ovr_turn'],
                           TURN[int(r['ap_turn'])], '' if nxt[0] is None else TURN[int(nxt[0]['ap_turn'])], '' if nxt[1] is None else TURN[int(nxt[1]['ap_turn'])],
                           PITCH[int(r['ap_pitch'])], r['beta'], r['R'], r['alt'], r['e_alt'], r['e_aspect'], r['closing'], r['ammo'], r['n40'],
                           event_within(t, end_t, death, 60), event_within(t, end_t, death, 120), event_within(t, end_t, ms, 30), event_within(t, end_t, ms, 60)]
                    we.writerow(['' if x is None else x for x in out]); n_eps += 1
            print(Path(f).name, n_rows, n_eps, flush=True)


if __name__ == '__main__':
    main()
