"""Rebuild the diagnostic tables and independent checks using only Python stdlib.

Reads the recovered CPU results. Does not import torch, run a match or call an API.
"""
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import json
import lzma
import math

HERE = Path(__file__).resolve().parent


def read(path):
    return json.loads(path.read_text())


def save(name, value):
    (HERE / name).write_text(json.dumps(value, indent=2, allow_nan=False) + '\n')


def mean(values):
    values = list(values)
    return math.fsum(values) / len(values)


def vector_mean(values):
    return [mean(column) for column in zip(*values)]


def softmax(values):
    terms = [math.exp(v - max(values)) for v in values]
    return [v / math.fsum(terms) for v in terms]


def diagnostic():
    completion = read(HERE / 'completion.json')
    assert completion['status'] == 'diagnostic_all_recovered_and_verified'
    assert len(completion['reports']) == 1
    receipt = completion['reports'][0]
    recovered = HERE / 'comparison_runs/diagnostic_001_01/job01/recovered'
    root = recovered / 'files' / Path(receipt['output_root']).name
    inventory_path = recovered / 'inventory.json'
    inventory = read(inventory_path)
    assert sha256(inventory_path.read_bytes()).hexdigest() == receipt['inventory_sha256']
    for name, binding in inventory.items():
        data = (recovered / name).read_bytes()
        assert len(data) == binding['bytes'] and sha256(data).hexdigest() == binding['sha256']
    raw_bytes = sum(v['bytes'] for v in inventory.values())
    assert len(inventory) == receipt['raw_files'] and raw_bytes == receipt['raw_bytes']
    panel = {row['card']['card_id']: row for row in read(HERE / 'panel.json')['cases']}
    reports, probes, case_rows, seen = [], [], [], set()
    softmax_error = bias_error = 0.
    for path in sorted(root.glob('case_*/report.json')):
        report = read(path)
        card = report['card']; card_id = card['card_id']
        assert card_id not in seen and card_id in panel
        seen.add(card_id)
        assert report['status'] == 'exact_replay_and_mechanism_probes_passed'
        assert report['new_matches'] == report['new_training'] == 0
        replay = report['replay']
        assert replay['status'] == 'passed' and replay['exact_policy_actions_NN_hidden_RNG']
        assert {p['mode'] for p in replay['proofs']} == {'normal', 'measured'}
        assert all(p['output_sha256'] == panel[card_id]['output_sha256'] for p in replay['proofs'])
        assert report['sample_counts'] == {'zero': 16, 'positive': 16}
        for key, count in panel[card_id]['expected_context_counts'].items():
            assert report['groups'][key]['calls'] == report['groups'][key]['RNG_checks'] == count
        with lzma.open(path.with_name('probes.jsonl.xz'), 'rt') as handle:
            rows = [json.loads(line) for line in handle]
        assert len(rows) == report['probes'] == 32
        for row in rows:
            assert row['analytic_Jacobian_verified']
            for checkpoint in row['checkpoint'].values():
                error = max(abs(a - b) for a, b in zip(softmax(checkpoint['logits']), checkpoint['gate']))
                softmax_error = max(softmax_error, error)
            z = row['checkpoint']['epoch_19']['logits']
            initial_bias = report['weight_stats']['initial']['output_bias']
            final_bias = report['weight_stats']['epoch_19']['output_bias']
            changed = softmax([a - b + c for a, b, c in zip(z, final_bias, initial_bias)])
            bias_error = max(bias_error, max(abs(a - b) for a, b in zip(changed, row['gate_initial_output_bias'])))
        for key in ('zero', 'positive'):
            subset = [row for row in rows if row['stratum'] == key]
            assert len(subset) == 16
            case_rows.append(dict(seed=card['seed'], opponent=card['opponent'], color=card['color'], stratum=key,
                gate3=mean(r['checkpoint']['epoch_19']['gate'][2] for r in subset),
                initial_gate3=mean(r['checkpoint']['initial']['gate'][2] for r in subset),
                initial_output_layer_gate3=mean(r['gate_initial_output_layer'][2] for r in subset)))
        if reports:
            assert report['weight_stats'] == reports[0]['weight_stats']
        reports.append(report); probes.extend(rows)
    assert seen == set(panel) and len(reports) == 8 and len(probes) == 256
    assert softmax_error < 2e-7 and bias_error < 2e-7
    strata = {}
    for key in ('zero', 'positive'):
        rows = [r for r in probes if r['stratum'] == key]
        frames = sum(r['groups'][key]['calls'] for r in reports)
        fields = {'hidden_saturation': ('checkpoint', 'epoch_19', 'hidden_saturation'),
                  'mixture_saturation': ('checkpoint', 'epoch_19', 'mixture_saturation')}
        out = dict(frames=frames, all_frame_mean_gate=[math.fsum(r['groups'][key]['gate_sum'][j] for r in reports) / frames for j in range(3)],
            probes=len(rows), checkpoint_mean_gate={label: vector_mean(r['checkpoint'][label]['gate'] for r in rows) for label in rows[0]['checkpoint']})
        for field, route in fields.items():
            out[field] = mean(r[route[0]][route[1]][route[2]] for r in rows)
        for dest, source in [('zero_context_mean_gate', 'gate_zero_context'), ('initial_output_bias_mean_gate', 'gate_initial_output_bias'),
                             ('initial_output_layer_mean_gate', 'gate_initial_output_layer'), ('mean_expert_directional_gradient_norm', 'expert_directional_gradient_norm')]:
            out[dest] = vector_mean(r[source] for r in rows)
        out['context_ablation_mean_gate3'] = {name: mean(r['gate_after_zeroing_context_group'][name][2] for r in rows) for name in rows[0]['gate_after_zeroing_context_group']}
        out['feature_mean_saturation'] = {name: mean(r['feature_saturation'][name]['abs_tanh_over_99'] for r in rows) for name in rows[0]['feature_saturation']}
        for dest, source in [('mean_action_TV', 'action_distribution_TV'), ('mean_expert_pair_centered_correction_difference', 'expert_centered_correction_difference')]:
            out[dest] = {head: {name: mean(r[source][head][name] for r in rows) for name in rows[0][source][head]} for head in rows[0][source]}
        strata[key] = out
    save('mechanism_summary.json', dict(status='eight_trajectory_exact_replay_mechanism_summary', cases=8, probes=256,
        weight_stats=reports[0]['weight_stats'], strata=strata, new_performance_samples=0))
    save('case_sensitivity.json', dict(status='all_eight_cases_checked', rows=case_rows))
    save('independent_check.json', dict(status='all_raw_SHA_and_probe_scalar_softmax_interventions_passed',
        raw=[dict(inventory=str(inventory_path), files=len(inventory), bytes=raw_bytes, sha256=receipt['inventory_sha256'])],
        probes=len(probes), softmax_max_abs_error=softmax_error, bias_intervention_max_abs_error=bias_error,
        all_eight_original_normal_measured_replay_digests_match=True, historical_training_gradient_reconstructed=False))


def budget():
    data = read(HERE / 'next_budget.json')
    deadline = datetime.fromisoformat(data['deadline_utc'])
    rows = {}
    for name, proposal in data['proposals'].items():
        new_bytes = sum(proposal['allocations_MiB'].values()) * 1024**2
        assert new_bytes == proposal['new_reserved_bytes']
        freed = data['reallocated_unstarted_confirmation_bytes'] + data['reallocated_completed_exploration_headroom_bytes']
        if proposal['new_training']:
            freed += data['settled_training_headroom_bytes']
        whole = data['prior_global_reservation_bytes'] - freed + new_bytes
        assert whole == proposal['global_reserved_bytes'] <= 16 * 1024**3
        current = Decimal(data['GPU_current_conservative_seconds']) + Decimal(data['GPU_current_reserved_seconds'])
        upper = current + proposal['GPU_total_new_reserved_seconds']
        assert upper == Decimal(proposal['GPU_upper_seconds']) <= 79200
        wall = sum(Decimal(v) for v in proposal['phase_wall_hours'].values()) * 3600
        assert wall == Decimal(proposal['total_wall_seconds'])
        latest = deadline - timedelta(seconds=float(wall))
        assert latest == datetime.fromisoformat(proposal['latest_work_start_UTC'])
        assert proposal['CPU_matches_planned'] == 12 + 20 + 160 + 360 + 7 == 559
        assert proposal['CPU_matches_upper_including_two_retries'] == 559 + 2 * 8
        assert proposal['CPU_jobs_normal'] == 1 + 6 + 4 + 21 + 46 + 2 == 80
        assert not proposal['launch_ready']
        rows[name] = dict(raw_budget_bytes=new_bytes, global_reserved_bytes=whole, GPU_upper_seconds=str(upper),
            latest_start_JST=latest.astimezone(timezone(timedelta(hours=9))).isoformat())
    save('budget_independent_check.json', dict(status='allocation_GPU_wall_deadline_and_count_checks_passed', rows=rows, launch_released=False))


if __name__ == '__main__':
    diagnostic()
    budget()
    print('PASS: 50 raw files, 8 exact replays x 2 modes, 256 probes; both budget proposals checked; no external execution.')
