"""原本の事後照合だけに真の役割/射手名を使う。スコアを枝選択に使わない。"""
from pathlib import Path
import sys

from evidence import read, rows, save, sha


def diagnose(dest):
    dest = Path(dest); card = read(dest/'metrics.json')['card']
    assert card['variant'] == 'recorded' and card['phase'] != 'cold_prefix'
    ids, roles = read(dest/'track_ids_final.json'), read(dest/'truth_roles.json')
    events = list(rows(dest/'truth_events.jsonl.gz'))
    decisions = list(rows(dest/'decisions.jsonl.gz'))
    trace = list(rows(dest/'trace.jsonl.gz'))
    initial = trace[0]['state']['fighters']
    escorts = {f['team']: n for n, f in initial.items() if roles[n] == 'escort'}
    li, nr, launch_diagnoses, h4, losses = [], [], [], [], []
    for color, escort in escorts.items():
        hostile = [e for e in events if e['kind'] == 'Shot' and e['team'] != color and ids.get(e['target']) == escort]
        first = min(hostile, key=lambda e: e['time']) if hostile else None
        own = [r for r in decisions if r['team'] == color and r['kind'] == 'L50']
        if not own: continue
        if first is None:
            launch_diagnoses.append(dict(team=color, category='no_corresponding_launch', decisions=[]))
        else:
            previous = [r for r in own if r['time'] < first['time']]
            latest = max((r['time'] for r in previous), default=None)
            frame = [r for r in previous if r['time'] == latest]
            categories = []
            for r in frame:
                tracks = {t['index']+1: ids.get(t['id']) for t in r['view']['tracks']}
                chosen = tracks.get(r['original_action'][0]['target'])
                category = ('shooter_unobserved' if first['shooter'] not in tracks.values() else
                            'seen_not_selected' if chosen != first['shooter'] else
                            'fire_accepted' if r['gates']['fire_accepted'] else 'selected_gate_blocked')
                categories.append(dict(asset=r['asset'], category=category, gates=r['gates']))
            launch_diagnoses.append(dict(team=color, launch=first, last_decision_time=latest,
                                         category='unknown' if not frame else 'classified', decisions=categories))
        for r in own:
            s = r['LI1']
            # 全native実Shotを対象。射手が選択した許可航跡に対応し、厳密に発射前であること。
            matches = [e for e in hostile if r['time'] < e['time'] and ids.get(s.get('track')) == e['shooter']]
            if s['changed'] and matches:
                li.append(dict(seed=card['seed'], opponent=card['opponent'], color=color, time=r['time'],
                    asset=r['asset'], launch=min(matches,key=lambda e:e['time']), decision_file_sha256=sha(dest/'decisions.jsonl.gz')))
            if r['NR1']['changed']:
                nr.append(dict(seed=card['seed'], opponent=card['opponent'], color=color, time=r['time'],
                    asset=r['asset'], decision_file_sha256=sha(dest/'decisions.jsonl.gz')))
    for r in decisions:
        if r['kind'] == 'H4':
            name = ids.get(r['estimated_escort_id'])
            h4.append(dict(time=r['time'], asset=r['asset'], estimated_target=name,
                           estimated_true_role=roles.get(name), waypoint_shadow=r['H4_waypoint_shadow']))
    previous = {}
    for frame in trace:
        for name, f in frame['state']['fighters'].items():
            if name in previous and previous[name][1] and not f['alive']:
                losses.append(dict(asset=name, role=roles[name], alive_to_dead_interval=[previous[name][0],frame['state']['time']]))
            previous[name] = (frame['state']['time'], f['alive'])
    return dict(card=card, LI1_support_events=li, NR1_support_events=nr, first_hostile_escort_launch=launch_diagnoses,
                H4_estimate_diagnostics=h4, sampled_loss_intervals=losses, performance_samples_added=0,
                native_shot_event_definition='Fighter Shotイベント。誘導弾のhasLaunched/launchedTは別のtraceで保存。',
                truth_used_only_posthoc=True)


def select_branch(reports):
    li = [e for r in reports for e in r['LI1_support_events'] if e['opponent'] == 'H4']
    nr = [e for r in reports for e in r['NR1_support_events'] if e['opponent'] == 'BenchMark']
    supported = lambda events: {e['color'] for e in events} >= {'Red','Blue'}
    branch = 'LI1' if supported(li) else 'NR1' if supported(nr) else None
    return dict(supported_branch=branch, candidate_selected=False, behavior_implemented=False,
        LI1_supported_colors=sorted({e['color'] for e in li}), NR1_supported_colors=sorted({e['color'] for e in nr}),
        performance_samples_added=0, selection_uses_scores=False,
        pilot_binding_required=True)


if __name__ == '__main__':
    assert sys.version_info[:2] == (3,10)
    dest, output = map(Path, sys.argv[1:]); save(output, diagnose(dest))
