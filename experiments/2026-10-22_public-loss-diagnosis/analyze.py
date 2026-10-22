"""凍結済み840戦と公開原票の事後診断。stdlibのみ、新規対戦/API/モデル読込みなし。"""
from collections import Counter, defaultdict
import csv
import gzip
import hashlib
import json
from pathlib import Path
import statistics

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STUDY = ROOT / 'experiments/2026-10-21_r0-extra-rest'
PUBLIC = ROOT / 'experiments/2026-10-22_public-r0-r1-recovery'


def read(p):
    return json.loads(p.read_bytes())


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(name, value):
    (HERE / name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + '\n')


def median(values):
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else None


def summarize(rows):
    losses = [r for r in rows if r['result'] == 'loss']
    return dict(
        matches=len(rows), outcomes=dict(Counter(r['result'] for r in rows)),
        loss_end_reasons=dict(Counter(r['end_reason'] for r in losses)),
        loss_own_alives=dict(Counter(str(r['own_alives']) for r in losses)),
        loss_with_3_or_4_fighters_alive=sum(r['own_alives'] in (3, 4) for r in losses),
        losses_with_own_escort_hit=sum(r['own_escort_first_hit_time'] is not None for r in losses),
        losses_with_own_escort_crash=sum(r['own_escort_crash'] for r in losses),
        losses_without_enemy_escort_target_shot=sum(r['enemy_escort_target_shots'] == 0 for r in losses),
        losses_without_shot_at_fatal_missile_shooter_before_launch=sum(r['shots_at_fatal_shooter_before_launch'] == 0 for r in losses),
        losses_without_shot_at_fatal_missile_shooter_before_hit=sum(r['shots_at_fatal_shooter_before_hit'] == 0 for r in losses),
        losses_shot_at_fatal_shooter_before_hit=sum(r['shots_at_fatal_shooter_before_hit'] > 0 for r in losses),
        losses_with_fatal_shooter_hit_or_crash_before_escort_hit=sum(r['fatal_shooter_hit_or_crash_before_escort_hit'] for r in losses),
        losses_without_enemy_escort_shot_but_shot_at_fatal_shooter=sum(
            r['enemy_escort_target_shots'] == 0 and r['shots_at_fatal_shooter_before_launch'] > 0 for r in losses),
        loss_first_escort_hit_lt900=sum(r['own_escort_first_hit_time'] is not None and r['own_escort_first_hit_time'] < 900 for r in losses),
        median_loss_own_escort_hit_sim_seconds=median(r['own_escort_first_hit_time'] for r in losses),
        median_loss_fatal_missile_flight_sim_seconds=median(r['fatal_missile_flight_seconds'] for r in losses),
        own_shots=sum(r['own_shots'] for r in rows),
        enemy_escort_target_shots=sum(r['enemy_escort_target_shots'] for r in rows),
        losses_own_escort_attacked_before_first_enemy_escort_shot=sum(
            r['foe_first_own_escort_target_shot_time'] is not None and
            (r['own_first_enemy_escort_target_shot_time'] is None or
             r['foe_first_own_escort_target_shot_time'] < r['own_first_enemy_escort_target_shot_time']) for r in losses),
    )


def main():
    complete = read(STUDY / 'completion.json')
    assert complete['status'] == 'full_840_api_all_raw_and_independent_audit_passed'
    assert complete['verified_matches'] == 840 and complete['canonical_match_errors'] == 0
    assert sha(STUDY / 'completion.json') == 'd62535380e12f06b60a6b6003f40440eb12ef1167173d44aa024b2560a8b0220'
    for key, name in [('campaign_sha256', 'campaign.json'), ('state_sha256', 'state.json'),
                      ('independent_rows_sha256', 'independent_rows.json'), ('verification_sha256', 'verification.json')]:
        assert complete[key] == sha(STUDY / name)
    campaign, state = read(STUDY / 'campaign.json'), read(STUDY / 'state.json')
    rows, pins, consumed, event_count = [], {}, 0, 0
    for job in campaign['jobs']:
        accepted = state['jobs'][job['id']]
        attempt = STUDY / accepted['accepted_attempt']
        archive = attempt / 'job01/recovered'
        receipt = attempt / 'job01/recovery_report.json'
        assert sha(receipt) == accepted['accepted_report_sha256']
        inventory = archive / 'inventory.json'
        assert sha(inventory) == read(receipt)['archive_inventory_sha256']
        inv = read(inventory)
        native, = (archive / 'files').iterdir()

        def verified(p):
            nonlocal consumed
            pin = inv[str(p.relative_to(archive))]
            assert p.stat().st_size == pin['bytes'] and sha(p) == pin['sha256'], p
            consumed += 1
            return p

        for block in job['blocks']:
            assert {c['variant'] for c in block} == {'C0', 'R0'} and len(block) == 2
            for c in block:
                folder = native / 'run/matches' / c['card_id']
                v = read(verified(folder / '0/validation_results.json'))
                detail, = v['details'].values()
                assert detail['error'] is False and v['win'] + v['loss'] + v['draw'] == 1
                roles = read(verified(folder / 'truth_roles.json'))
                ids = read(verified(folder / 'track_ids_final.json'))
                manifest = read(verified(folder / 'truth_manifest.json'))
                eventpath = verified(folder / 'truth_events.jsonl.gz')
                payload = gzip.decompress(eventpath.read_bytes())
                assert manifest['completed'] is True
                assert hashlib.sha256(payload).hexdigest() == manifest['events']['sha256']
                assert len(payload) == manifest['events']['bytes']
                events = [json.loads(line) for line in payload.splitlines()]
                assert len(events) == manifest['events']['rows']
                event_count += len(events)
                own, foe = c['color'], 'Blue' if c['color'] == 'Red' else 'Red'
                own_escort, enemy_escort = own + '/' + own + 'E', foe + '/' + foe + 'E'
                assert roles[own_escort] == roles[enemy_escort] == 'escort'
                shots = [e for e in events if e['kind'] == 'Shot']
                own_shots = [e for e in shots if e['team'] == own]
                own_escort_shots = [e for e in own_shots if ids.get(e['target'], e['target']) == enemy_escort]
                foe_escort_shots = [e for e in shots if e['team'] == foe and ids.get(e['target'], e['target']) == own_escort]
                hits = [e for e in events if e['kind'] == 'Hit' and e['target'] == own_escort]
                fatal_hit = min(hits, key=lambda e: e['time']) if hits else None
                fatal_shots = [e for e in shots if fatal_hit and e['missile'] == fatal_hit['missile']]
                assert len(fatal_shots) == (1 if fatal_hit else 0)
                fatal_shot = fatal_shots[0] if fatal_shots else None
                aimed_at_shooter = [e for e in own_shots if fatal_shot and
                                    ids.get(e['target'], e['target']) == fatal_shot['shooter']]
                rows.append(dict(
                    card_id=c['card_id'], phase=c['phase'], variant=c['variant'], opponent=c['opponent'],
                    seed=c['seed'], color=own, pair_id=c['pair_id'],
                    result='win' if v['win'] else 'loss' if v['loss'] else 'draw',
                    score=detail['scores'][own], own_alives=detail['numAlives'][own], end_reason=detail['endReason'],
                    own_shots=len(own_shots), enemy_escort_target_shots=len(own_escort_shots),
                    own_first_enemy_escort_target_shot_time=min((e['time'] for e in own_escort_shots), default=None),
                    foe_first_own_escort_target_shot_time=min((e['time'] for e in foe_escort_shots), default=None),
                    own_escort_first_hit_time=fatal_hit['time'] if fatal_hit else None,
                    own_escort_crash=any(e['kind'] == 'Crash' and e.get('asset') == own_escort for e in events),
                    fatal_shooter=fatal_shot['shooter'] if fatal_shot else None,
                    fatal_missile_launch_time=fatal_shot['time'] if fatal_shot else None,
                    fatal_missile_flight_seconds=fatal_hit['time'] - fatal_shot['time'] if fatal_shot else None,
                    shots_at_fatal_shooter_before_launch=sum(e['time'] < fatal_shot['time'] for e in aimed_at_shooter),
                    shots_at_fatal_shooter_before_hit=sum(e['time'] < fatal_hit['time'] for e in aimed_at_shooter),
                    fatal_shooter_hit_or_crash_before_escort_hit=any(
                        fatal_hit and e['time'] < fatal_hit['time'] and
                        ((e['kind'] == 'Hit' and e['target'] == fatal_shot['shooter']) or
                         (e['kind'] == 'Crash' and e['asset'] == fatal_shot['shooter'])) for e in events),
                    events_sha256=sha(eventpath)))
        pins[job['id']] = dict(accepted_attempt=str(attempt.relative_to(ROOT)),
                               receipt_sha256=sha(receipt), inventory_sha256=sha(inventory))
    assert len(rows) == len({r['card_id'] for r in rows}) == 840
    assert Counter(r['variant'] for r in rows) == {'C0': 420, 'R0': 420}
    independent = {r['card_id']: r for r in read(STUDY / 'independent_rows.json')}
    assert set(independent) == {r['card_id'] for r in rows}
    for row in rows:
        original = independent[row['card_id']]
        for key in ['score', 'phase', 'seed', 'opponent', 'color', 'variant', 'pair_id']:
            assert row[key] == original[key]
    grouped = defaultdict(list)
    for row in rows:
        for key in (row['variant'], row['variant'] + '/' + row['opponent'],
                    row['variant'] + '/' + row['color']):
            grouped[key].append(row)
    # 公開原票は相手/seed/提出SHA不明。ローカル診断・性能標本へ結合しない。
    public = {}
    for source in read(PUBLIC / 'summary.json')['sources']:
        p = PUBLIC / source['saved']
        assert sha(p) == source['sha256']
        raw = read(p)
        details = raw[1:]
        losses = [m for m in details if m['result'] == 'Lose']
        public[source['agent']] = dict(
            sha256=sha(p), header=raw[0], details=len(details),
            detail_outcomes=dict(Counter(m['result'] for m in details)),
            errors=sum(m['detail']['error'] is not False for m in details),
            loss_end_reasons=dict(Counter(m['detail']['endReason'] for m in losses)),
            losses_with_3_or_4_alive=sum(m['detail']['numAlives'][m['own']] in (3, 4) for m in losses),
            logs_available=any(m['detail']['logs'] for m in details),
            submission_identity_server_environment_opponent_seed_verified=False)
    sources = [STUDY / f for f in ['completion.json', 'campaign.json', 'state.json', 'independent_rows.json', 'verification.json']]
    sources += [HERE / 'analyze.py', PUBLIC / 'summary.json', PUBLIC / 'comparison.json',
                ROOT / 'src/fight.py', ROOT / 'common/R8_contest_open_mission_config.json',
                ROOT / 'simulator/user_plugins/r8_contest_models/r8_contest_models/config/factory/ruler.json',
                STUDY / 'runtime/truth.py', STUDY / 'runtime/native_hooks.py',
                ROOT / 'experiments/2026-10-19_seminar-gap-review/design.md',
                ROOT / 'experiments/2026-10-19_reward-r1/result.md',
                ROOT / 'experiments/2026-10-19_reward-probe-remaining/result.md',
                ROOT / 'experiments/2026-10-20_reward-r1-main-finalcheck/completion.json',
                ROOT / 'experiments/2026-10-20_reward-r1-smoke-retry4/result.md',
                ROOT / 'experiments/2026-10-21_reward-r1-performance-review/result.md',
                ROOT / 'experiments/2026-10-07_ep1-postmortem/result.md',
                ROOT / 'experiments/2026-10-08_ep2-postmortem/result.md',
                ROOT / 'experiments/2026-10-20_rapid-offensive-note/result.md',
                ROOT / 'experiments/2026-10-16_seminar-and-public-review/seminar/review.md']
    save('diagnosis.json', dict(public=public, controlled={k: summarize(v) for k, v in sorted(grouped.items())},
                               notes=['post hoc descriptive analysis; no new performance samples',
                                      'Shot target is launch-time target, not all later guidance targets',
                                      'no complete per-agent track/gate records in this fixed-policy campaign; observation hashes only',
                                      'simulation seconds only; Public finishedTime is not simulation duration',
                                      'same 50 seeds reused across opponents; BM uses 10 of these seeds']))
    cases = []
    for opponent, color in [('H4', 'Red'), ('C0', 'Blue'), ('A25', 'Red'), ('B26', 'Blue')]:
        eligible = [r for r in rows if r['variant'] == 'R0' and r['result'] == 'loss'
                    and r['opponent'] == opponent and r['color'] == color]
        case = min(eligible, key=lambda r: (r['seed'], r['card_id']))
        cases.append(case)
    save('diagnostic_cases.json', dict(
        status='design_only_not_connected_not_reserved_not_started',
        selection='post hoc losses; preassigned opponent/color then smallest seed/card_id; not representative performance samples',
        cases=cases, planned_normal_detailed_pairs=4, planned_matches=8,
        performance_samples=0, public_reproduction_claim=False))
    with (HERE / 'cards.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)
    save('verification.json', dict(canonical_jobs=len(pins), cards=len(rows), consumed_raw_files=consumed,
                                   expanded_event_rows=event_count, source_pins={str(p.relative_to(ROOT)): sha(p) for p in sources},
                                   canonical_pins=pins, output_sha256={f: sha(HERE / f) for f in ['diagnosis.json', 'cards.csv', 'diagnostic_cases.json']},
                                   local_ml_ray_runs=0, new_matches=0, api_posts=0, adoption_changed=False))
    print(json.dumps({k: summarize(grouped[k]) for k in ['C0', 'R0']}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
