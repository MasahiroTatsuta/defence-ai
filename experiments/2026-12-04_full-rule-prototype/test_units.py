"""FR1の判定（fr1_reference）の単体検査と、NNの出力に依らないことの検査。新しい対戦0、Kaggle通信0。
1. 単体：高度保持の指令（S3(a)・G2Hと同じ区切り）、射撃の標的の優先と各規則、役割と位置、回避、射撃設定の番号。
2. NNに依らない：G2追試の原票の一部の行で、NNの行動を乱数で置き換えても、FR1を当てた行動が変わらない
   （例外：自機MWSが不明の行の turn・pitch は保つ設計。S1・D2・L1の turn 表の選択は同じ近さのときだけ元の値に依る）。
結果は results/units.json。"""
import importlib, json, lzma, math, random, sys, types
from pathlib import Path
import test_replay as R

R.extract_g2h()
R.package('g2h_orig', [R.G2H_DIR]); R.package('fr1_test', [R.SRC, R.G2H_DIR])
fr1 = importlib.import_module('fr1_test.fr1_reference')
s3 = importlib.import_module('g2h_orig.s3_reference')
g2 = importlib.import_module('g2h_orig.g2_reference')
s1 = importlib.import_module('g2h_orig.s1_reference')
new = importlib.import_module('fr1_test.s1_adapter')
TURN = [math.radians(x) for x in (-45, -30, -15, -10, -5, 0, 5, 10, 15, 30, 45)]
PITCH = [math.radians(x) for x in (-45, -30, -15, -10, -5, 0, 5, 10, 15)]
CHECKS = []


def check(name, cond, detail=None):
    CHECKS.append(dict(name=name, passed=bool(cond), detail=detail))
    if not cond:
        print('FAILED', name, detail)


# ---- 1. 単体 ----
# 高度保持の指令：保持12,000mでS3(a)・G2Hと同じ（区切りの両側と乱数の高度）
rng = random.Random(20261204)
alts = [12000 + d for d in (-1500.0001, -1500, -1499.9999, -250.0001, -250, -249.9999, 0, 249.9999, 250, 250.0001, 1499.9999, 1500, 1500.0001)]
alts += [rng.uniform(0, 16000) for _ in range(3000)]
check('hold command equals S3(a)/G2H', all(fr1.pitch_command_deg(12000.0, a) == s3.pitch_command_deg(a) == g2.pitch_command_deg(a) for a in alts))
check('hold index equals S3(a)', all(fr1.exact_index(PITCH, math.radians(fr1.pitch_command_deg(12000.0, a))) == s3.pitch_index(PITCH, a) for a in alts))
check('non-finite altitude gives None', fr1.pitch_command_deg(12000.0, float('nan')) is None)

ESC = s1.is_escort_track
escort_p = (-115000., 60000., -10000.)
own_low = (0., 0., -3000.); own_high = (0., 0., -11000.); own_v = (400., 0., 0.)


def tr(x, y, alt, vx, vy, vz=0.):
    return ((x, y, -alt), (vx, vy, vz))


esc35 = tr(35000., 0., 10000., 0., 250.)          # 相手護衛の型（x 105〜155km ではないので is_escort_track は偽）
# 相手護衛と識別できる航跡を作るため、自機を相手護衛の近くへ置く
own_near = (95000., 0., -3000.); own_near_high = (95000., 0., -11000.)
escA = tr(130000., 0., 10000., 0., 250.)          # 自機から35km
escB = tr(140000., 0., 10000., 0., 250.)          # 自機から45km
check('escort track identified', ESC(*escA) and ESC(*escB))
fA = tr(95000. + 25000., 1000., 3000., -400., 0.)  # 前方25km、接近 ~800m/s（x=120km、高度3km：護衛でない）
check('fighter is not an escort', not ESC(*fA))
t, why = fr1.choose_target('me', own_near, own_v, 6, True, False, None, [fA, escA], 5, escort_p, ESC)
check('escort first over a closer fighter', (t, why) == (2, 'escort'), (t, why))
t, why = fr1.choose_target('me', own_near, own_v, 6, True, False, None, [escB], 5, escort_p, ESC)
check('escort at 45 km not shot below 10 km', t == 0, (t, why))
t, why = fr1.choose_target('me', own_near_high, own_v, 6, True, False, None, [escB], 5, escort_p, ESC)
check('escort at 45 km shot at or above 10 km (S3b 60 km)', t == 1, (t, why))
slow = tr(20000., 0., 3000., 300., 0.)             # 自機(0,0)の前方20km、同じ向きへ300m/s：接近100m/s
fast25 = tr(25000., 0., 3000., -200., 0.)          # 接近600m/s、25km
fast35 = tr(35000., 0., 3000., -200., 0.)          # 接近600m/s、35km（侵入航跡でない）
t, why = fr1.choose_target('me', own_low, own_v, 6, False, False, None, [slow], 5, escort_p, ESC)
check('slow-closing fighter not shot', t == 0, (t, why))
t, why = fr1.choose_target('me', own_low, own_v, 6, False, False, None, [fast35, fast25], 5, escort_p, ESC)
check('closing fighter within 30 km shot, 35 km not', t == 2, (t, why))
inc45 = tr(-40000., 60000., 12000., -500., 0.)     # 自陣側、自軍護衛へ近づく（侵入航跡）。守る自機の前方45km
own_def = (-85000., 60000., -12000.); own_def_v = (300., 0., 0.)
check('incoming definition', fr1.incoming(*inc45, escort_p))
t, why = fr1.choose_target('me', own_def, own_def_v, 6, False, False, None, [inc45], 5, escort_p, ESC)
check('incoming track at 45 km shot (50 km cap)', (t, why) == (1, 'incoming track'), (t, why))
far_inc = tr(-30000., 60000., 12000., -500., 0.)   # 55km
t, why = fr1.choose_target('me', own_def, own_def_v, 6, False, False, None, [far_inc], 5, escort_p, ESC)
check('incoming track at 55 km not shot', t == 0, (t, why))
t, why = fr1.choose_target('me', own_low, own_v, 2, True, False, None, [fast25], 5, escort_p, ESC)
check('striker with 2 rounds keeps them for the escort (W1)', (t, why) == (0, 'striker reserve for the escort'), (t, why))
t, why = fr1.choose_target('me', own_near, own_v, 2, True, False, None, [escA], 5, escort_p, ESC)
check('striker with 2 rounds still shoots the escort', t == 1, (t, why))
t, why = fr1.choose_target('me', own_low, own_v, 2, False, False, None, [fast25], 5, escort_p, ESC)
check('support with 2 rounds keeps them (W2)', t == 0, (t, why))
t, why = fr1.choose_target('me', own_def, own_def_v, 2, False, False, None, [inc45], 5, escort_p, ESC)
check('support with 2 rounds still shoots incoming tracks (W2)', t == 1, (t, why))
inc_a = tr(-60000., 60000., 12000., -500., 0.); inc_b = tr(-50000., 60000., 12000., -500., 0.)
t, why = fr1.choose_target('me', own_def, own_def_v, 6, False, True, 0, [inc_a, inc_b], 5, escort_p, ESC)
check('assigned support shoots only its assigned track', (t, why) == (1, 'assigned track'), (t, why))
t, why = fr1.choose_target('me', own_def, own_def_v, 6, False, True, 1, [far_inc, slow], 5, escort_p, ESC)
check('assigned track not yet eligible holds fire', t == 0, (t, why))
t, why = fr1.choose_target('me', own_low, own_v, 0, False, False, None, [fast25], 5, escort_p, ESC)
check('no ammunition, no target', t == 0, (t, why))
many = [tr(40000. + 1000. * i, 0., 3000., -200., 0.) for i in range(5)] + [fast25]
t, why = fr1.choose_target('me', own_low, own_v, 6, False, False, None, many, 5, escort_p, ESC)
check('tracks beyond maxEnemyNum are never chosen', t == 0, (t, why))
same = [tr(25000., 0., 3000., -200., 0.), tr(25000., 0., 3000., -200., 0.)]
t, why = fr1.choose_target('me', own_low, own_v, 6, False, False, None, same, 5, escort_p, ESC)
check('ties go to the smaller index', t == 1, (t, why))

# 役割と位置
friends = [('S', (0., 0., -12000.), (500., 0., 0.), 6), ('G', (-70000., 60000., -12000.), (0., 0., 0.), 4),
           ('A', (-10000., 5000., -3000.), (400., 0., 0.), 4), ('B', (-50000., -20000., -3000.), (400., 0., 0.), 4), ('Z', (-100000., 0., -3000.), (400., 0., 0.), 0)]
roles = fr1.stations(friends, ['S'], 'G', escort_p)
check('wingman is the free support nearest to the striker', roles['A'][0] == 'wingman' and roles['A'][1] == (-20000., 0.), roles.get('A'))
check('the other free support is the screen, toward the centre', roles['B'][0] == 'screen' and roles['B'][1] == (escort_p[0] + 80000., 30000.), roles.get('B'))
check('the empty fighter is the picket', roles['Z'][0] == 'picket' and roles['Z'][1] == (escort_p[0] + 20000., 60000.), roles.get('Z'))
check('guard and striker have no station role', 'G' not in roles and 'S' not in roles)
check('screen y when the escort is near the centre', fr1.stations(friends, ['S'], 'G', (-115000., -10000., -10000.))['B'][1] == (-35000., 0.))
check('no striker: all free supports are screens', all(v[0] == 'screen' for k, v in fr1.stations(friends, [], 'G', escort_p).items() if k != 'Z'))
args = dict(turn_table=TURN, evasion_turn_table=TURN, pitch_table=PITCH, interval_table=[5., 10., 20., 40., 80.], threshold_table=[0., .1, .2, .3, .4, .5],
            max_enemy=5, is_escort_track=ESC)


def dec(own, mws=False, strikers=('S',), intervenes=False, guard='G', assigned=False, idx=None, enemies=()):
    return fr1.decide(own, 100., friends, escort_p, list(enemies), mws, list(strikers), intervenes, guard, assigned, idx, **args)


d = dec('A', mws=True)
check('evade: away from the missiles, level', d['turn'] == ('index', 5) and d['pitch'] == 5, d)
d = dec('A', mws=None)
check('unknown MWS keeps turn and pitch', d['turn'] == ('keep', None) and d['pitch'] is None, d)
d = dec('S', intervenes=True)
check('striker keeps the S1 turn and holds 12 km', d['turn'] == ('keep', None) and d['pitch'] == 5 and d['hold_altitude'] == 12000.0, d)
d = dec('G')
check('guard turns to its station', d['turn'][0] == 'bearing' and abs(d['turn'][1] - math.atan2(0., escort_p[0] + 40000. - (-70000.))) < 1e-12, d)
d = dec('B', assigned=True, idx=0, enemies=[tr(-60000., 0., 7000., -400., 0.)])
check('assigned support keeps the D2 turn and holds the track altitude', d['turn'] == ('keep', None) and d['hold_altitude'] == 7000.0 and d['pitch'] == 7, d)
d = dec('B', assigned=True, idx=0, enemies=[tr(-60000., 0., 15000., -400., 0.)])
check('assigned hold altitude is clamped to 12 km', d['hold_altitude'] == 12000.0, d)
d = dec('G', assigned=True, idx=0, enemies=[tr(-60000., 0., 4000., -400., 0.)])
check('assigned guard still holds 12 km (G2H)', d['hold_altitude'] == 12000.0, d)
near = list(friends); near[2] = ('A', (-20000. + 1000., 0., -12000.), (400., 0., 0.), 4)
d = fr1.decide('A', 100., near, escort_p, [], False, ['S'], False, 'G', False, None, **args)
check('wingman near its station follows the striker heading', d['turn'] == ('bearing', 0.0) and d['turn_reason'] == 'wingman: striker heading', d)
d = dec('A', enemies=[fast25])
check('fighter target: interval 40 s, threshold .5', d['shotInterval'] == 3 and d['shotThreshold'] == 5, d)
d = fr1.decide('S', 100., [('S', own_near, own_v, 6)] + friends[1:], escort_p, [escA], False, ['S'], True, 'G', False, None, **args)
check('escort target: interval 10 s, threshold .5', d['target'] == 1 and d['shotInterval'] == 1 and d['shotThreshold'] == 5, d)
check('nearest_index tie goes to the smaller index', fr1.nearest_index([0., 1., 2.], 0.5) == 0)
try:
    fr1.decide('A', 100., friends, escort_p, [], False, None, False, 'G', False, None, **args)
    check('no roles raises', False)
except ValueError:
    check('no roles raises', True)

# ---- 2. NNの出力に依らない（実記録の一部の行、NNの行動を乱数に置き換え） ----
files = sorted(R.RUNS.glob('*/job01/recovered/files/*/matches/*_G2H_normal/s1_legal.jsonl.xz'))[:6]
rng = random.Random(7)
rows = differs = kept_unknown = 0
details = []
for f in files:
    states = {}
    with lzma.open(f, 'rt') as h:
        for line in h:
            row = json.loads(line)
            if row.get('kind') != 'deploy' or not str(row.get('module', '')).startswith('SubmissionAgent'):
                continue
            a = states.setdefault(row['agent'], types.SimpleNamespace())
            own = R.setup(a, row)
            new.FULL_RULE = True
            out1, dec1, _ = R.call(new, a, own, row)
            alt = dict(row)
            n = len(row['input']['enemies'])
            alt['nn_action'] = dict(turn=rng.randrange(11), pitch=rng.randrange(9), target=rng.randrange(0, min(n, 5) + 1),
                                    shotInterval=rng.randrange(5), shotThreshold=rng.randrange(6))
            out2, dec2, _ = R.call(new, a, own, alt)
            rows += 1
            fd = (dec1.get('fr1') or {}).get('decision') or {}
            if out1 != out2:
                keys = [k for k in out1 if out1[k] != out2[k]]
                if fd.get('turn_reason') == 'unknown own MWS' and set(keys) <= {'turn', 'pitch'}:
                    kept_unknown += 1
                else:
                    differs += 1
                    if len(details) < 10:
                        details.append(dict(file=str(f.name), t=row['input']['t'], own=own, keys=keys, role=fd.get('role'), turn_reason=fd.get('turn_reason')))
check('FR1 output does not depend on the NN action (except documented keeps)', differs == 0, dict(rows=rows, differs=differs, kept_unknown_MWS=kept_unknown, details=details))

result = dict(status='passed' if all(c['passed'] for c in CHECKS) else 'failed', checks=CHECKS, nn_independence=dict(rows=rows, differs=differs, kept_unknown_MWS=kept_unknown))
(R.OUT/'units.json').write_text(json.dumps(result, ensure_ascii=False, indent=1))
print(result['status'], sum(c['passed'] for c in CHECKS), '/', len(CHECKS), result['nn_independence'])
