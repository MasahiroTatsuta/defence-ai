"""Independent whole-stream NR1 minimum arithmetic and frozen plan checks."""
import copy
import csv
import gzip
import hashlib
import importlib.util
import json
import math
import subprocess
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def read(path):
    return json.loads(path.read_text())


def sha(path):
    h = hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def independent(row):
    selected = [c for c in row['candidates'] if c['selected']]
    original = selected[0] if selected else None
    fireable = row['requested_index'] >= 0 and original is not None and original['all_pass'] is True
    if not fireable:
        return False, None, False, 0, 'original_not_fireable'
    eligible = [c for c in row['candidates'] if c['all_pass'] is True]
    lower = min(c['r_norm'] for c in eligible)
    tied = [c for c in eligible if c['r_norm'] == lower]
    chosen = original if original in tied else sorted(tied, key=lambda c: c['index'])[0]
    changed = chosen is not original
    return True, chosen['action_target'], changed, len(eligible), ('smaller_raw_RNorm' if changed else 'original_minimum_preserved')


def fixtures(choose):
    def example(values, selected=0):
        return dict(requested_index=selected, candidates=[dict(index=i, action_target=i+1,
            selected=i == selected, all_pass=True, r_norm=v,
            range_source='existing_makeObs_calcRNorm_raw_double', target_truth=f'opaque_{i}')
            for i, v in enumerate(values)])
    tests = [
        (example([.3]), 1, False),
        (example([.1, .2]), 1, False),
        (example([.3, .1]), 2, True),
        (example([.1, .1], 1), 2, False),
        (example([.4, .1, .1]), 2, True),
        (example([-.1, -.2]), 2, True),
        (example([.1, math.nextafter(.1, -math.inf)]), 2, True),
    ]
    failed = example([.3, .1]); failed['candidates'][0]['all_pass'] = False
    tests.append((failed, None, False))
    zero = example([.3, .1], -1); tests.append((zero, None, False))
    masked = example([.3, .1]); masked['candidates'][1]['all_pass'] = False
    tests.append((masked, 1, False))
    for row, target, changed in tests:
        before = copy.deepcopy(row)
        result = choose(row, None)
        assert result['chosen_target'] == target and result['changed'] is changed
        assert row == before and choose(row, {'unusable_geometry': True}) == result
    invalid = []
    for value in (math.nan, math.inf, -math.inf, True):
        x = example([.3, .1]); x['candidates'][1]['r_norm'] = value; invalid.append(x)
    x = example([.3, .1]); x['candidates'][1].pop('r_norm'); invalid.append(x)
    x = example([.3, .1]); x['candidates'][1]['range_source'] = 'recomputed_or_clipped'; invalid.append(x)
    x = example([.3, .1]); x['candidates'][1]['index'] = 0; invalid.append(x)
    x = example([.3, .1]); x['candidates'][1]['selected'] = True; invalid.append(x)
    x = example([.3, .1]); x['requested_index'] = 1; invalid.append(x)
    for x in invalid:
        try:
            choose(x)
        except (ValueError, KeyError):
            pass
        else:
            raise AssertionError('invalid raw measurement accepted')
    return dict(boundary_and_control_cases=len(tests), invalid_cases=len(invalid))


def main():
    proof = read(HERE/'source_verification.json')
    for name, pin in proof['files'].items():
        path = ROOT/name
        assert path.stat().st_size == pin['bytes'] and sha(path) == pin['sha256'], name
    assert sha(HERE/'analyze.py') == proof['implementation_sha256']
    spec = importlib.util.spec_from_file_location('NR1_probe_checked', HERE/'selection_probe.py')
    probe = importlib.util.module_from_spec(spec); spec.loader.exec_module(probe)
    design = read(HERE/'design.json'); analysis = read(HERE/'analysis.json')
    assert sha(HERE/'selection_probe.py') == design['rule_sha256']
    fixture_result = fixtures(probe.choose)
    with (HERE/'events.csv').open() as f:
        events = list(csv.DictReader(f))
    eid = lambda x: (int(x['seed']), x['color'], x['opponent'], float(x['time_s']), x['asset'])
    indexed = {eid(x):x for x in events}; assert len(indexed) == len(events)
    inputs = {eid(x):x for x in read(HERE/'changed_inputs.json')}
    assert len(inputs) == len(read(HERE/'changed_inputs.json'))
    counts, by_group, minima = Counter(), defaultdict(Counter), {}
    visited, changed_keys = set(), set()
    for match in analysis['source_matches']:
        path = ROOT/match['source']
        assert path.name.endswith('_A')
        local = Counter()
        with gzip.open(path/'fallback.jsonl.gz', 'rt') as f:
            for line in f:
                row = json.loads(line); decision = probe.choose(row)
                trigger, chosen, changed, eligible_count, reason = independent(row)
                assert (decision['trigger'], decision['chosen_target'], decision['changed'],
                        len(decision['eligible_targets']), decision['reason']) == (trigger, chosen, changed, eligible_count, reason)
                expected_ranges = [dict(index=c['index'], action_target=c['action_target'], r_norm=c['r_norm'],
                    selected=c['selected']) for c in row['candidates'] if c['all_pass'] is True] if trigger else []
                assert decision['ranges'] == expected_ranges
                assert decision['eligible_targets'] == [c['action_target'] for c in expected_ranges]
                if changed:
                    cat = f'changed_{match["color"]}_{match["opponent"]}'
                elif row['requested_index'] < 0:
                    cat = 'target_zero_control'
                elif not trigger:
                    cat = 'original_gate_failed_control'
                elif eligible_count == 1:
                    cat = 'single_eligible_original_control'
                else:
                    cat = 'original_minimum_multiple_control'
                key = (match['seed'], match['color'], match['opponent'], row['time'], row['asset'])
                if cat not in minima or key < minima[cat]:
                    minima[cat] = key
                local['actor_decisions'] += 1; local['original_fireable'] += trigger
                local['multiple_eligible'] += eligible_count > 1; local['proposed_changes'] += changed
                local[cat] += 1
                local['exact_minimum_ties'] += (trigger and sum(c['r_norm'] == min(x['r_norm'] for x in expected_ranges)
                    for c in expected_ranges) > 1)
                if trigger:
                    event = indexed[key]; visited.add(key)
                    original = next(c for c in row['candidates'] if c['selected'])
                    replacement = next(c for c in row['candidates'] if c['action_target'] == chosen)
                    assert float(event['original_r_norm']) == original['r_norm']
                    assert float(event['chosen_r_norm']) == replacement['r_norm']
                    assert int(event['original_target']) == original['action_target']
                    assert int(event['chosen_target']) == chosen and int(event['eligible_count']) == eligible_count
                    assert (event['changed'] == 'True') is changed and event['category'] == cat
                    if changed:
                        assert replacement['r_norm'] < original['r_norm']
                        sample = inputs[key]; changed_keys.add(key)
                        assert sample['measurement'] == row and sample['decision'] == decision
                        # Identity labels are irrelevant; whole input remains immutable.
                        anonymous = copy.deepcopy(row)
                        for i,c in enumerate(anonymous['candidates']): c['target_truth'] = f'unknown_{i}'
                        assert probe.choose(anonymous, {}) == decision
                        before = json.dumps(sample, sort_keys=True)
                        assert probe.choose(sample['measurement'], sample['observation']) == decision
                        assert json.dumps(sample, sort_keys=True) == before
        assert dict(local) == match['counts']
        counts.update(local); by_group[match['opponent']+'/'+match['color']].update(local)
    assert visited == set(indexed) and changed_keys == set(inputs)
    assert dict(counts) == analysis['totals']
    assert {k:dict(v) for k,v in by_group.items()} == analysis['by_opponent_side']
    cases = read(HERE/'diagnostic_cases.json')
    assert set(cases) == set(design['diagnostic_categories'])
    for cat, sample in cases.items():
        assert tuple(sample['selection_key']) == eid(sample) == minima[cat]
        assert probe.choose(sample['measurement'], sample['observation']) == sample['decision']
    plan = read(HERE/'validation_plan.json')
    assert plan['design_sha256'] == sha(HERE/'design.json') and plan['rule_sha256'] == design['rule_sha256']
    seen_conditions = set()
    for c in plan['conditions']:
        key = (c['seed'], c['color'], c['opponent']); assert key not in seen_conditions; seen_conditions.add(key)
        for cat in c['categories']:
            assert eid(cases[cat])[:3] == key and cases[cat]['source'] == c['anchor']
    assert seen_conditions == {eid(x)[:3] for x in cases.values()}
    for phase in plan['stages']:
        schedule = phase['schedule']; assert len(schedule) == phase['matches']
        assert [c['index'] for c in schedule] == list(range(len(schedule)))
        for i in range(0, len(schedule), 2):
            a,b = schedule[i:i+2]
            assert all(a[k] == b[k] for k in ('seed', 'color', 'opponent'))
            expected = {'A_reference', 'NR1_readonly'} if phase['phase'] == 1 else {'A', 'NR1'}
            assert {a['variant'], b['variant']} == expected
    performance = plan['stages'][2]['schedule']
    assert len(performance) == len({(x['seed'], x['color'], x['opponent'], x['variant']) for x in performance}) == 160
    assert {x['seed'] for x in performance} == set(design['exploration_seeds'])
    assert len(design['exploration_seeds']) == len(design['confirmation_seeds']) == 20
    assert not set(design['exploration_seeds']) & set(design['confirmation_seeds'])
    assert Counter((x['color'], x['opponent'], x['variant']) for x in performance) == {
        (s,o,v):20 for s in ('Red','Blue') for o in ('H4','BenchMark') for v in ('A','NR1')}
    # Prior tracked experiment ledgers cover previously executed/reserved seeds.
    prior_seed_pins, prior_seeds = {}, set()
    names = subprocess.check_output(['git','ls-files','--','experiments/**/campaign.json',
        'experiments/**/design.json','experiments/**/validation_plan.json',
        'experiments/**/manifest.json','experiments/**/execution.json'], cwd=ROOT, text=True).splitlines()
    def collect(x, key=''):
        if isinstance(x,dict):
            for k,v in x.items(): collect(v,k)
        elif isinstance(x,list):
            for v in x: collect(v,key)
        elif 'seed' in key.lower() and type(x) is int:
            prior_seeds.add(x)
    for n in names:
        if n.startswith(str(HERE.relative_to(ROOT))+'/'):continue
        collect(read(ROOT/n)); prior_seed_pins[n] = sha(ROOT/n)
    assert not set(design['exploration_seeds']+design['confirmation_seeds']) & prior_seeds
    assert analysis['new_matches'] == analysis['new_forwards'] == analysis['performance_samples_added'] == 0
    assert analysis['selection'] == 'no_candidate_selected' and not analysis['auto_adopt']
    assert not any(n in ('torch','ray') or n.startswith('ASRCAISim1') for n in sys.modules)
    result = dict(status='passed', consumed_sources=len(proof['files']), actor_decisions_checked=counts['actor_decisions'],
        original_fireable_checked=len(visited), strictly_smaller_range_changes_checked=len(changed_keys),
        anonymous_label_and_input_immutability_checked=len(changed_keys), diagnostic_categories_checked=len(cases),
        minimal_identity_and_balanced_schedule_checked=True, previous_seed_ledgers_sha256=prior_seed_pins,
        previously_used_or_reserved_seeds=len(prior_seeds), fresh_seeds_disjoint=True, **fixture_result,
        files_sha256={n:sha(HERE/n) for n in ('design.json','selection_probe.py','analyze.py','analysis.json',
            'changed_inputs.json','diagnostic_cases.json','events.csv','validation_plan.json','source_verification.json')},
        implementation_sha256=sha(Path(__file__)), new_matches=0, new_forwards=0, performance_samples_added=0,
        performance_status='not_evaluable', auto_adopt=False, selection='no_candidate_selected')
    (HERE/'verification.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k not in ('files_sha256','previous_seed_ledgers_sha256')},ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
