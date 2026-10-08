"""Frozen NR1 shadow on all saved ordinary A trajectories; stdlib only."""
import hashlib
import importlib.util
import itertools
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    obj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(obj)
    return obj


source = module('ep2_postmortem_reader', ROOT/'experiments/2026-10-08_ep2-postmortem/analyze.py')
read, pin, rows, sha = source.read, source.pin, source.rows, source.sha
probe = module('frozen_NR1', HERE/'selection_probe.py')


def save(name, data):
    (HERE/name).write_text(json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False)+'\n')


def category(m, row, decision):
    if decision['changed']:
        return f'changed_{m["color"]}_{m["opponent"]}'
    if row['requested_index'] < 0:
        return 'target_zero_control'
    if not decision['trigger']:
        return 'original_gate_failed_control'
    if len(decision['eligible_targets']) == 1:
        return 'single_eligible_original_control'
    return 'original_minimum_multiple_control'


def load():
    design = read(HERE/'design.json')
    pin(HERE/'design.json')
    pin(HERE/'selection_probe.py', design['rule_sha256'])
    pin(ROOT/design['source_proof_path'], design['source_proof_sha256'])
    pin(ROOT/design['source_final_path'], design['source_final_sha256'])
    pin(Path(__file__))
    pin(Path(source.__file__))
    matches, proof, _ = source.load()
    return [(m, p) for m, p in matches if m['variant'] == 'A'], design


def main():
    matches, design = load()
    assert len(matches) == 80
    totals, by_group, cases, inputs, events, source_matches = Counter(), defaultdict(Counter), {}, [], [], []
    for m, path in matches:
        for name in ('fallback.jsonl.gz', 'ep2.jsonl.gz'):
            pin(path/name, m['files_sha256'][name])
        counts = Counter()
        for r, e in itertools.zip_longest(rows(path/'fallback.jsonl.gz'), rows(path/'ep2.jsonl.gz')):
            assert r is not None and e is not None
            assert (r['time'], r['agent'], r['asset']) == (e['time'], e['agent'], e['asset'])
            assert e['mode'] == r['variant'] == 'A' and r['changed'] is e['changed'] is False
            assert r['raw_nn_action'] == r['effective_deploy_action'] == e['raw_nn_action'] == e['effective_deploy_action']
            assert r['history_unchanged'] and r['rng_unchanged'] and e['inputs_unchanged']
            before = json.dumps([r, e], sort_keys=True, allow_nan=False)
            decision = probe.choose(r, e['observation'])
            assert before == json.dumps([r, e], sort_keys=True, allow_nan=False)
            assert decision['trigger'] == r['effective_gates'].get('fire_accepted', False)
            cat = category(m, r, decision)
            counts['actor_decisions'] += 1
            counts['original_fireable'] += decision['trigger']
            counts['multiple_eligible'] += len(decision['eligible_targets']) > 1
            counts['proposed_changes'] += decision['changed']
            counts['exact_minimum_ties'] += (decision['trigger'] and
                sum(c['r_norm'] == min(x['r_norm'] for x in decision['ranges']) for c in decision['ranges']) > 1)
            counts[cat] += 1
            identity = dict(seed=m['seed'], color=m['color'], opponent=m['opponent'],
                            time_s=r['time'], asset=r['asset'])
            full = dict(identity, category=cat, source=str(path.relative_to(ROOT)),
                        measurement=r, observation=e['observation'], decision=decision)
            key = (m['seed'], m['color'], m['opponent'], r['time'], r['asset'])
            if cat not in cases or key < cases[cat]['selection_key']:
                cases[cat] = dict(full, selection_key=key)
            if decision['changed']:
                inputs.append(full)
            if decision['trigger']:
                original = next(c for c in r['candidates'] if c['selected'])
                chosen = next(c for c in r['candidates'] if c['action_target'] == decision['chosen_target'])
                events.append(dict(identity, eligible_count=len(decision['eligible_targets']),
                    original_target=original['action_target'], chosen_target=chosen['action_target'],
                    original_r_norm=original['r_norm'], chosen_r_norm=chosen['r_norm'],
                    changed=decision['changed'], category=cat))
        assert counts['actor_decisions'] == m['decision']['policy_calls'] == m['ep2']['records']
        assert counts['original_fireable'] == m['own_fire_commands']
        totals.update(counts)
        by_group[m['opponent']+'/'+m['color']].update(counts)
        source_matches.append(dict(seed=m['seed'], color=m['color'], opponent=m['opponent'],
            source=str(path.relative_to(ROOT)), counts=dict(counts)))
    assert len(source_matches) == 80 and len(inputs) == totals['proposed_changes']
    assert not set(design['diagnostic_categories'])-set(cases)
    conditions = []
    for ident in sorted({(c['seed'], c['color'], c['opponent']) for c in cases.values()}):
        selected = [c for c in cases.values() if (c['seed'], c['color'], c['opponent']) == ident]
        conditions.append(dict(condition=len(conditions), seed=ident[0], color=ident[1], opponent=ident[2],
            anchor=selected[0]['source'], categories=sorted(c['category'] for c in selected)))
    stages = []
    for phase, name, variants in ((1, 'readonly', ['A_reference', 'NR1_readonly']), (2, 'behavior', ['A', 'NR1'])):
        schedule = [dict(index=2*i+k, phase=phase, condition=c['condition'], seed=c['seed'],
                    color=c['color'], opponent=c['opponent'], variant=v)
                    for i,c in enumerate(conditions) for k,v in enumerate(variants)]
        stages.append(dict(phase=phase, name=name, matches=len(schedule), schedule=schedule,
            first_pair_alone=True, each_pair_same_Notebook_CPU=True, maximum_parallel=2,
            matches_per_Notebook=2, notebooks=len(conditions),
            gate='all previous stage raw/NN/source neutral or target-only checks passed; first sameCPU pair before remainder'))
    schedule = []
    for i, seed in enumerate(design['exploration_seeds']):
        for s, color in enumerate(('Red', 'Blue')):
            for o, opponent in enumerate(('H4', 'BenchMark')):
                order = ('NR1', 'A') if (i+s+o)%2 else ('A', 'NR1')
                for variant in order:
                    schedule.append(dict(index=len(schedule), seed=seed, color=color, opponent=opponent, variant=variant))
    stages.append(dict(phase=3, name='performance', matches=160, schedule=schedule,
        each_pair_same_Notebook_CPU=True, matches_per_Notebook=8, notebooks=20, maximum_parallel=2,
        gate='all fixed diagnostics/category coverage and runtime/raw strict checks passed'))
    old = read(ROOT/'experiments/2026-10-07_escort-approach-ranking/validation_plan.json')
    pin(ROOT/'experiments/2026-10-07_escort-approach-ranking/validation_plan.json')
    plan = {k:old[k] for k in ('limits', 'negative_flags', 'safeguards', 'unverified')}
    plan.update(candidate='NR1', status='planned_not_connected_or_started', design_sha256=sha(HERE/'design.json'),
        rule_sha256=design['rule_sha256'], conditions=conditions, diagnostic_categories=design['diagnostic_categories'],
        stages=stages, diagnostic_matches=4*len(conditions), performance_matches=160,
        total_Notebooks=sum(s['notebooks'] for s in stages),
        total_before_confirmation=4*len(conditions)+160, baseline=design['baseline'],
        docker_image=design['docker_image'], fixed_weight_sha256=design['fixed_weight_sha256'],
        tie_guards='fixtures only unless genuinely observed; not a new live category',
        primary=dict(opponent='H4', unit='20 seed Red/Blue mean paired differences NR1-A',
            effect='mean(d_i)', SE='sample_stdev(d_i)/sqrt(20)', candidate_gate=design['performance_gate'],
            zero_SE='never select degenerate positive estimate; negative difference is deterioration'),
        independent_confirmation=dict(only_after_full_exploration_positive_gate=True,
            seeds=design['confirmation_seeds'], rule_unchanged=True, auto_adopt=False, started=False),
        new_matches_started=0, new_forwards_started=0, performance_samples_added=0,
        selection_status='no_candidate_selected', auto_adopt=False)
    save('analysis.json', dict(status='all80_A_saved_trajectories_only', totals=dict(totals),
        by_opponent_side={k:dict(v) for k,v in sorted(by_group.items())}, source_matches=source_matches,
        new_matches=0, new_forwards=0, performance_samples_added=0, performance_status='not_evaluable',
        auto_adopt=False, selection='no_candidate_selected'))
    save('diagnostic_cases.json', cases)
    save('changed_inputs.json', inputs)
    import csv
    with (HERE/'events.csv').open('w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(events[0]), lineterminator='\n')
        w.writeheader(); w.writerows(events)
    save('validation_plan.json', plan)
    save('source_verification.json', dict(status='all_consumed_sources_sha_verified', files=source.SOURCES,
        implementation_sha256=sha(Path(__file__)), new_matches=0, local_nn_simulator_started=False))
    assert not any(n in ('torch', 'ray') or n.startswith('ASRCAISim1') for n in sys.modules)
    print(json.dumps(dict(totals=dict(totals), by_group={k:dict(v) for k,v in sorted(by_group.items())},
        conditions=len(conditions), diagnostic_matches=plan['diagnostic_matches']), ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
