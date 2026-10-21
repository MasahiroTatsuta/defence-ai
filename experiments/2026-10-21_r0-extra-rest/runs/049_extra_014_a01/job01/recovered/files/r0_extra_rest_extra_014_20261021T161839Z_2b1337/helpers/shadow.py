"""Phase1専用。許可済み観測の値だけを受け取り、行動には一切書き込まない。"""
import math


def finite(value):
    if isinstance(value, dict):
        for v in value.values(): finite(v)
    elif isinstance(value, (list, tuple)):
        for v in value: finite(v)
    elif isinstance(value, float) and not math.isfinite(value):
        raise ValueError('nonfinite shadow input')


def entry_time(r, u, radius=60000., horizon=120.):
    finite([r, u, radius, horizon])
    assert len(r) == len(u) == 2 and radius > 0 and horizon >= 0
    a = sum(v*v for v in u)
    b = 2*sum(x*v for x, v in zip(r, u))
    c = sum(x*x for x in r)-radius*radius
    finite([a, b, c])
    if c <= 0: return 0.
    if a == 0: return None
    discriminant = b*b-4*a*c
    finite(discriminant)
    if discriminant < 0: return None
    # qの形で大きな数同士の減算を避ける。epsilon/丸めによる閾値変更なし。
    q = -.5*(b+math.copysign(math.sqrt(discriminant), b))
    roots = [q/a, c/q] if q != 0 else [-b/(2*a)]
    candidates = [t for t in roots if 0 <= t <= horizon]
    return min(candidates) if candidates else None


def choose_turn(original, bearing, table):
    finite([bearing, table])
    assert table and 0 <= original < len(table)
    errors = [abs(math.atan2(math.sin(v-bearing), math.cos(v-bearing))) for v in table]
    best = min(errors)
    tied = [i for i, e in enumerate(errors) if e == best]
    return original if original in tied else tied[0]


class Assignment:
    def __init__(self): self.reset()

    def reset(self):
        self.views, self.latched, self.last = {}, {}, {}

    def observe(self, view):
        assert set(view) == {'time', 'epoch', 'team', 'asset', 'friends', 'tracks', 'crs',
                             'minimum_v', 'mws_count', 'turn_table'}
        finite(view)
        assert view['minimum_v'] > 0
        for friend in view['friends'].values():
            assert set(friend) == {'alive','initial_missiles','remaining_missiles','pos','vel'}
            assert type(friend['alive']) is bool and friend['initial_missiles'] >= 0
            if friend['alive']: assert len(friend['pos']) == len(friend['vel']) == 3
        team, stamp = view['team'], (view['epoch'], view['time'])
        previous = self.last.get(team)
        if previous is not None and (stamp[0] != previous[0] or stamp[1] < previous[1]):
            self.views.pop(team, None); self.latched.pop(team, None)
        if previous != stamp:
            self.views[team] = {}; self.latched.pop(team, None)
        self.last[team] = stamp
        if view['asset'] in self.views[team]:
            raise ValueError('duplicate same-epoch observation')
        self.views[team][view['asset']] = view

    def decide(self, team):
        if team in self.latched: return self.latched[team]
        views = self.views[team]
        canonical = views[min(views)]
        friends = canonical['friends']
        escorts = [n for n, f in friends.items() if f['initial_missiles'] == 0]
        assert len(escorts) == 1, 'ambiguous/missing shared escort'
        alive = sorted(n for n, f in friends.items() if f['alive'] and f['initial_missiles'] > 0)
        assert set(views) == set(alive), 'same-epoch friendly views incomplete'
        assert alive and canonical['asset'] == alive[0]
        for v in views.values():
            assert v['crs'] == canonical['crs'], 'CRS mismatch'
            assert set(v['friends']) == set(friends)
            keys=('alive','initial_missiles','pos','vel')
            assert all({k:f[k] for k in keys}=={k:friends[n][k] for k in keys}
                       for n,f in v['friends'].items()), 'shared friendly geometry disagrees'
        result = dict(reason='no_threat', assigned=None, track=None, aim=None)
        escort = friends[escorts[0]]
        if not escort['alive']:
            result['reason'] = 'escort_dead'
        else:
            candidates = []
            for track in canonical['tracks']:
                assert set(track) == {'index', 'id', 'pos', 'vel', 'crs'}
                assert len(track['pos']) == len(track['vel']) == 3
                assert track['crs'] == canonical['crs'], 'track CRS mismatch'
                r = [track['pos'][i]-escort['pos'][i] for i in range(2)]
                u = [track['vel'][i]-escort['vel'][i] for i in range(2)]
                t = entry_time(r, u)
                if t is not None:
                    entry_distance = math.hypot(*(r[i]+u[i]*t for i in range(2)))
                    candidates.append(((t, entry_distance, math.hypot(*r), track['index']), track))
            if candidates:
                rank, track = min(candidates, key=lambda c: c[0])
                aim = [track['pos'][i]+track['vel'][i]*rank[0] for i in range(3)]
                etas = [(math.hypot(*(aim[i]-friends[n]['pos'][i] for i in range(2)))/
                         max(math.hypot(*friends[n]['vel'][:2]), views[n]['minimum_v']), n) for n in alive]
                finite([aim, etas])
                result = dict(reason='assigned', assigned=min(etas)[1], track=track['id'],
                              track_index=track['index'], entry_time=rank[0], rank=list(rank), aim=aim)
        self.latched[team] = result
        return result

    def propose(self, view, action, to_body):
        plan = dict(self.decide(view['team']))
        original = int(action[0]['turn'])
        proposed, reason = original, plan['reason']
        if plan['assigned'] == view['asset']:
            if view['mws_count']:
                reason = 'mws_priority'  # 同時刻に別機へ再割当しない。
            else:
                own = view['friends'][view['asset']]
                delta = [a-b for a, b in zip(plan['aim'], own['pos'])]
                local = list(to_body(delta))  # native MotionState.dirPtoH(...,'FSD',False)
                finite(local)
                bearing = math.atan2(local[1], local[0])
                proposed = choose_turn(original, bearing, view['turn_table'])
                reason = 'same_turn' if proposed == original else 'different_turn'
                plan['bearing'] = bearing
                plan['delta'] = delta
                plan['local_direction'] = local
        elif plan['assigned'] is not None:
            reason = 'not_assigned'
        return dict(plan, reason=reason, original_turn=original, proposed_turn=proposed,
                    changed=proposed != original)


def nr1(original, candidates):
    """targetは1始まり。元の全ゲート成立集合以外から追加発射しない。"""
    finite(candidates)
    original_row = next((r for r in candidates if r['target'] == original), None)
    result = dict(original_target=original, proposed_target=original, changed=False)
    if original == 0 or original_row is None or not original_row['all_pass']:
        return dict(result, reason='original_not_eligible')
    eligible = [r for r in candidates if r['all_pass']]
    best = min(eligible, key=lambda r: (r['raw_rnorm'], r['target']))
    if best['raw_rnorm'] < original_row['raw_rnorm']:
        return dict(result, proposed_target=best['target'], changed=True, reason='strictly_lower_raw_rnorm')
    return dict(result, reason='original_minimum_or_tie')
