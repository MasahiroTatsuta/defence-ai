"""行の表（extract.py の rows_*.csv.gz）から、解析用の小さい表を作る（新しい対戦0、判定に使わない）。
1試合ずつ stream で読む（1試合の行は連続して書かれている）。出力は scratchpad/rtm/derived/<dir>_*.csv.gz と rand_<dir>.json。

- shots：自機の残弾が次の行で減った事象（減った数だけ1発ずつ）。発射の指令行は、減る前の行から遡って最も近い launch_flag の行（15秒以内、
  11/24 shot-diagnostic と同じ）。指令行の RNorm・射撃閾値・間隔・標的の種別・役割など。
- opp：射撃の機会の行（標的が規則で差し替えられていない、k≥1、RNorm が分かる行）。閾値≥RNorm かどうかと、指令・発射の有無。
- mws：自機MWS区間（同じ機体で own_mws が真の行が3秒間隔で続く範囲）。最初の3行の turn・pitch（NNのまま）と、区間の後の撃墜。
- idle：待機中の支援機（突破役・守り役・P1担当でなく、turn・pitch が規則で差し替えられていない、自機MWSなし）の行のうち、直前10行
  （30秒）も同じ条件で続いた行（5行おき）。直前10行の pitch の和（度）と |turn| の和、30秒前からの高度・位置の変化、その後の撃墜。
- rand：NNのまま使われた行での、成分ごとの選択の度数（全体と層ごと）。
撃墜：機体の最後の行の時刻 t_last が、試合の終了時刻（spent_time）より6秒以上前なら t_last+3 に撃墜とする（記録の行は生存機だけ）。"""
import csv, gzip, json, math, sys
from collections import Counter, defaultdict
from pathlib import Path

RTM = Path('/private/tmp/claude-501/s/948434886420/scratchpad/rtm')
DER = RTM / 'derived'
TURN_DEG = [-45, -30, -15, -10, -5, 0, 5, 10, 15, 30, 45]
PITCH_DEG = [-45, -30, -15, -10, -5, 0, 5, 10, 15]
ST = [0., .1, .2, .3, .4, .5]
SI = [5, 10, 20, 40, 80]


def num(x):
    if x == '' or x is None:
        return None
    return float(x)


def b(x):
    return x == '1'


def teams_of(d):
    out = {}
    for line in open(RTM / f'teams_{d}.jsonl'):
        j = json.loads(line)
        out[int(j['mid'])] = j
    return out


def iter_matches(d):
    with gzip.open(RTM / f'rows_{d}.csv.gz', 'rt', newline='') as fh:
        rd = csv.DictReader(fh)
        cur = None; buf = []
        for r in rd:
            mid = int(r['mid'])
            if cur is not None and mid != cur:
                yield cur, buf
                buf = []
            cur = mid; buf.append(r)
        if buf:
            yield cur, buf


SHOT_COLS = ['mid', 'var', 'opp', 'blk', 'col', 'f', 't', 'role', 'mode', 'alt', 'spd', 'ammo_before', 'mws', 'n', 'flag', 'lag',
             'tg', 'ntr', 'tg_esc', 'tg_r', 'tg_c', 'tg_alt', 'tg_rn', 'tg_rne', 'st', 'si', 'tgt_ovr', 'same_track_recent']
OPP_COLS = ['mid', 'var', 'f', 't', 'role', 'alt', 'ammo', 'tg_esc', 'tg_r', 'tg_c', 'tg_rn', 'tg_rne', 'rne_min', 'st', 'eligible', 'lf', 'shot_next']
MWS_COLS = ['mid', 'var', 'opp', 'blk', 'f', 't0', 'role0', 'len_rows', 'alt0', 'spd0', 'vz0', 'nmws0', 'rel0', 'ammo0', 'nfr0',
            'turn1', 'turn2', 'turn3', 'pitch1', 'pitch2', 'pitch3', 'ovr_any', 'alt_after', 'death_t', 'end_t', 'dead30', 'dead60', 'dead120', 'censored60']
IDLE_COLS = ['mid', 'var', 'opp', 'blk', 'f', 't', 'alt', 'alt_before', 'x', 'x_before', 'own_esc_d', 'esc_d_before', 'ammo', 'ntr', 'd1',
             'pitch_sum', 'turn_abs_sum', 'turn_sum', 'pitch_last', 'death_t', 'end_t', 'dead60', 'dead120', 'cens120', 'shots_next60']


def role_of(r):
    if b(r['strk']):
        return 'striker'
    if b(r['guard']):
        return 'guard'
    return 'support'


def build(d):
    DER.mkdir(parents=True, exist_ok=True)
    teams = teams_of(d)
    fs = {k: gzip.open(DER / f'{d}_{k}.csv.gz', 'wt', newline='') for k in ('shots', 'opp', 'mws', 'idle', 'fighters')}
    ws = {k: csv.writer(v) for k, v in fs.items()}
    ws['shots'].writerow(SHOT_COLS); ws['opp'].writerow(OPP_COLS); ws['mws'].writerow(MWS_COLS); ws['idle'].writerow(IDLE_COLS)
    ws['fighters'].writerow(['mid', 'var', 'f', 't_first', 't_last', 'death_t', 'end_t', 'ammo_first', 'ammo_last', 'striker_rows', 'guard_rows'])
    rand = defaultdict(Counter)
    team_shots = {}
    for mid, rows in iter_matches(d):
        tm = teams.get(mid) or {}
        end_t = tm.get('spent') or max(float(r['t']) for r in rows) + 3.
        by = defaultdict(list)
        for r in rows:
            by[r['f']].append(r)
        nshots = 0
        for fname, rs in by.items():
            rs.sort(key=lambda r: float(r['t']))
            t_last = float(rs[-1]['t'])
            death_t = t_last + 3. if t_last < end_t - 6. else None
            T = [float(r['t']) for r in rs]
            A = [int(float(r['ammo'])) for r in rs]
            ws['fighters'].writerow([mid, rs[0]['var'], fname, T[0], t_last, death_t if death_t is not None else '', end_t, A[0], A[-1],
                                     sum(r['strk'] == '1' for r in rs), sum(r['guard'] == '1' for r in rs)])
            # ---- shots ----
            last_shot_track = {}
            for i in range(len(rs) - 1):
                n = A[i] - A[i + 1]
                if n <= 0:
                    continue
                back = [j for j in range(max(0, i - 5), i + 1) if rs[j]['lf'] == '1' and T[i] - T[j] <= 15.]
                j = back[-1] if back else i
                r = rs[j]
                tg = int(r['ap_tgt'])
                key = (r['tg_r'], r['tg_alt'])
                ws['shots'].writerows([[mid, r['var'], r['opp'], r['blk'], r['col'], fname, r['t'], role_of(r), r['mode'], r['alt'], r['spd'], A[i],
                                        r['mws'], n, int(bool(back)), (T[i] - T[j]) if back else '', tg, r['ntr'], r['tg_esc'], r['tg_r'], r['tg_c'],
                                        r['tg_alt'], r['tg_rn'], r['tg_rne'], r['nn_st'], r['nn_si'], r['ovr_tgt'], '']] * n)
                nshots += n
            # ---- shot opportunities ----
            for i, r in enumerate(rs):
                if r['ovr_tgt'] == '1' or r['ap_tgt'] in ('0', '') or r['tg_rn'] == '':
                    continue
                rn = float(r['tg_rn'])
                if rn > .6:
                    continue
                st = ST[int(r['nn_st'])]
                shot_next = int(i + 1 < len(rs) and A[i] - A[i + 1] > 0)
                ws['opp'].writerow([mid, r['var'], fname, r['t'], role_of(r), r['alt'], r['ammo'], r['tg_esc'], r['tg_r'], r['tg_c'], r['tg_rn'],
                                    r['tg_rne'], r['rne_min'], st, int(st >= rn), r['lf'], shot_next])
            # ---- randomization counters (NNのまま使われた成分) ----
            for r in rs:
                mws = r['mws'] == '1'
                tb = min(int(float(r['t']) // 150), 5)
                ab = 0 if float(r['alt']) < 4000 else (1 if float(r['alt']) < 8000 else 2)
                role = role_of(r)
                strata = [('all',), ('mws', mws), ('role', role), ('tbin', tb), ('alt', ab), ('mode', r['mode'])]
                dims = []
                if r['ovr_turn'] != '1':
                    dims.append(('turn', r['nn_turn']))
                if r['ovr_pitch'] != '1':
                    dims.append(('pitch', r['nn_pitch']))
                dims.append(('si', r['nn_si'])); dims.append(('st', r['nn_st']))
                if r['ovr_tgt'] != '1':
                    ntr = int(r['ntr'])
                    dims.append((f'tgt_n{min(ntr, 3)}', r['nn_tgt']))
                for dim, v in dims:
                    for s in strata:
                        rand[(dim,) + s][v] += 1
            # ---- MWS episodes ----
            i = 0
            while i < len(rs):
                if rs[i]['mws'] != '1':
                    i += 1; continue
                j = i
                while j + 1 < len(rs) and rs[j + 1]['mws'] == '1' and T[j + 1] - T[j] <= 3.5:
                    j += 1
                ep = rs[i:j + 1]; t0 = T[i]
                tr = [TURN_DEG[int(x['nn_turn'])] if x['ovr_turn'] != '1' else None for x in ep[:3]]
                pr = [PITCH_DEG[int(x['nn_pitch'])] if x['ovr_pitch'] != '1' else None for x in ep[:3]]
                ovr_any = int(any(x['ovr_turn'] == '1' or x['ovr_pitch'] == '1' for x in ep))
                alt_after = None
                for k in range(j + 1, len(rs)):
                    if T[k] >= T[j] + 15:
                        alt_after = rs[k]['alt']; break
                dead = lambda h: int(death_t is not None and death_t <= t0 + h)
                cens60 = int(death_t is None and end_t < t0 + 60)
                r0 = rs[i]
                ws['mws'].writerow([mid, r0['var'], r0['opp'], r0['blk'], fname, t0, role_of(r0), len(ep), r0['alt'], r0['spd'], r0['vz'], r0['nmws'],
                                    r0['mws_rel'], r0['ammo'], r0['nfr'],
                                    *(x if x is not None else '' for x in (tr + [None] * 3)[:3]),
                                    *(x if x is not None else '' for x in (pr + [None] * 3)[:3]),
                                    ovr_any, alt_after if alt_after is not None else '', death_t if death_t is not None else '', end_t,
                                    dead(30), dead(60), dead(120), cens60])
                i = j + 1
            # ---- idle supports ----
            def idle(r):
                return (role_of(r) == 'support' and r['p1'] != '1' and r['ovr_turn'] != '1' and r['ovr_pitch'] != '1' and r['mws'] != '1'
                        and r['mode'] == 'R0_SUPPORT')
            run = 0
            for i, r in enumerate(rs):
                if idle(r):
                    run = run + 1 if (i > 0 and run > 0 and T[i] - T[i - 1] <= 3.5) else 1
                else:
                    run = 0
                if run >= 11 and (run - 11) % 5 == 0:
                    prev = rs[i - 10:i]
                    psum = sum(PITCH_DEG[int(x['nn_pitch'])] for x in prev)
                    tabs = sum(abs(TURN_DEG[int(x['nn_turn'])]) for x in prev)
                    tsum = sum(TURN_DEG[int(x['nn_turn'])] for x in prev)
                    t0 = T[i]
                    shots60 = sum(max(0, A[k] - A[k + 1]) for k in range(i, len(rs) - 1) if T[k] < t0 + 60)
                    ws['idle'].writerow([mid, r['var'], r['opp'], r['blk'], fname, t0, r['alt'], prev[0]['alt'], r['x'], prev[0]['x'], r['own_esc_d'],
                                         prev[0]['own_esc_d'], r['ammo'], r['ntr'], r['d1'], psum, tabs, tsum, PITCH_DEG[int(prev[-1]['nn_pitch'])],
                                         death_t if death_t is not None else '', end_t,
                                         int(death_t is not None and death_t <= t0 + 60), int(death_t is not None and death_t <= t0 + 120),
                                         int(death_t is None and end_t < t0 + 120), shots60])
        team_shots[mid] = nshots
    for v in fs.values():
        v.close()
    (DER / f'rand_{d}.json').write_text(json.dumps({'|'.join(map(str, k)): dict(v) for k, v in rand.items()}))
    (DER / f'teamshots_{d}.json').write_text(json.dumps(team_shots))
    print(d, len(team_shots), flush=True)


if __name__ == '__main__':
    for d in sys.argv[1:]:
        build(d)
