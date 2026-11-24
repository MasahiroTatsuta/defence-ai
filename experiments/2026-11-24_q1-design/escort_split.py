"""補助診断：支援機の発射を「相手護衛と識別できる航跡か」と接近速度で分けた推定命中率（判定に使わない）。
発射の数え方・推定は ../2026-11-24_shot-diagnostic/shots.py と同じ（その関数をそのまま使い、記録に護衛の識別を1項目足すだけ）。"""
import json, sys, types
from pathlib import Path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / '2026-11-23_w2-exploration/helpers'))
from s1_reference import is_escort_track
src = (HERE.parent / '2026-11-24_shot-diagnostic/shots.py').read_text()
old = 'rec.update(range=rng,'
assert src.count(old) == 1
mod = types.ModuleType('shots_q1'); mod.__file__ = str(HERE.parent / '2026-11-24_shot-diagnostic/shots.py'); mod.__dict__['is_escort_track'] = is_escort_track
exec(compile(src.replace(old, 'rec.update(escort=is_escort_track(tuple(p),tuple(v)),' + 'range=rng,'), 'shots.py', 'exec'), mod.__dict__)
teams = [t for d, m in mod.matches() for t in mod.shots(m) if t['flag_minus_official'] == 0]
# key: 0 は「狙いなし」。役割ごとに3区分（離れていく／300未満／300以上）
k2 = lambda s: 0 if 'range' not in s else (1 if s['striker'] else 2 + int(s['escort'])) * 3 + (0 if s['closing'] < 0 else 1 if s['closing'] < 300 else 2) - 2
labels = ['no target'] + [f'{r}|{c}' for r in ('striker', 'support_non_escort', 'support_escort') for c in ('opening', 'closing<300', 'closing>=300')]
out = dict(team_matches=len(teams), fit=mod.fit(teams, k2, labels))
(HERE / 'escort_split.json').write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n')
print(json.dumps(out, ensure_ascii=False, indent=1))
