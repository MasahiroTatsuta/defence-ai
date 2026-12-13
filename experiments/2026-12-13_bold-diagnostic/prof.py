"""LCD腕の速攻型の試合：HGの引き金の時刻、最初の突破役の高度・相手護衛までの距離の推移、最初の突破役が落ちた時刻と直前の相手の高く速い航跡の向き。"""
import glob, json, lzma, math, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'2026-12-13_lcd-exploration/helpers'))
from s1_reference import is_escort_track
D = ROOT/'2026-12-13_lcd-exploration'
def ld(x):
    if not isinstance(x, str): return x
    try: return eval(x, {'__builtins__': {}}, {'True': True, 'False': False, 'None': None, 'inf': math.inf, 'nan': math.nan})
    except Exception: return x
out = open(sys.argv[1], 'w')
for m in sorted(glob.glob(str(D/'runs/*/job01/recovered/files/*/matches/*_G_S_H[SK][23]_*_LCD_normal'))):
    m = Path(m); vr = json.load(open(m/'0/validation_results.json')); d = vr['details']['0']; sc = d['scores'][vr['own']]
    rows = [json.loads(l) for l in lzma.open(m/'s1_legal.jsonl.xz', 'rt')]
    first = None; trig = None; prof = {}; last_t = {}; threat = None
    for r in rows:
        if r.get('kind') != 'deploy': continue
        i = ld(r['input']); t = float(i['t']); dec = ld(r['decision'])
        st = dec.get('strikers') or ()
        if first is None and st: first = st[0]
        hg = ld(dec.get('hg')) if 'hg' in dec else None
        if isinstance(hg, dict) and hg.get('active') and trig is None: trig = hg.get('trigger_time')
        if i['own'] != first: continue
        me = next(f for f in i['friends'] if f['name'] == i['own']); last_t[0] = t
        en = i['enemies'] or []
        esc = [p for p, v in en if is_escort_track(p, v)]
        for T in (60, 120, 180, 240, 300, 360, 420):
            if T not in prof and t >= T:
                prof[T] = dict(alt=round(-me['p'][2]), x=round(me['p'][0]), spd=round(math.hypot(*me['v'])))
        # nearest high-fast enemy (not escort) ahead
        hf = [(math.dist(p, me['p']), p, v) for p, v in en if not is_escort_track(p, v) and -p[2] >= 10500 and math.hypot(*v) >= 400]
        if hf:
            dd, p, v = min(hf)
            rel = (p[0]-me['p'][0], p[1]-me['p'][1])
            # closing speed and lateral offset (relative to own velocity direction)
            vv = me['v']; sp = math.hypot(vv[0], vv[1]) or 1
            along = (rel[0]*vv[0]+rel[1]*vv[1])/sp; lat = (rel[0]*vv[1]-rel[1]*vv[0])/sp
            threat = dict(t=t, d=round(dd), along=round(along), lat=round(lat), alt=round(-p[2]), own_alt=round(-me['p'][2]))
    t_end = float((d.get('diagnostics') or {}).get('spent_time') or 0)
    died = last_t.get(0) is not None and last_t[0] < t_end - 6
    out.write(json.dumps(dict(opp=json.load(open(m/'card.json'))['opponent'], score=sc, t_end=t_end, trig=trig, first=first, died=died, died_t=last_t.get(0) if died else None, prof=prof, last_threat=threat)) + '\n')
out.close()
