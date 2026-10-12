"""v1.1.0の公式計数から診断項目を作る。方策・シミュレータ・乱数には触れない。"""

DIAGNOSTIC_SCHEMA = 'v1.1.0-hit-events-v1'


def build_diagnostics(teams, initial_missiles, remaining_missiles, hit_counts, spent_time, winner):
    launched = {team: int(initial_missiles[team] - remaining_missiles[team]) for team in teams}
    hits = {team: int(hit_counts.get(team, 0)) for team in teams}
    rates = {team: hits[team] / launched[team] if launched[team] > 0 else 0.0 for team in teams}
    return {
        'schema': DIAGNOSTIC_SCHEMA,
        'distribution_version': '1.1.0',
        'score_basis': 'hit_events/all_fighters_remaining_missiles',
        'hit_counts': hits,
        'launched_missiles': launched,
        'hit_rates': rates,
        'winner_hit_rate': rates.get(winner, 0.0),
        'spent_time': float(spent_time),
        'time_bonus': 0.1 * (1 if spent_time < 900.0 else max(0, 2.0 - spent_time / 900.0)),
    }
