"""半減探索の保存原票のみを読む診断。ML/native/ネットワーク/新対戦なし。"""
import base64
import csv
import hashlib
import json
import lzma
import math
import re
import statistics
import struct
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PERF = ROOT/'experiments/2026-11-12_half-performance'


def read(p): return json.loads(p.read_bytes())
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def save(name, obj): (HERE/name).write_text(json.dumps(obj, ensure_ascii=False, indent=2)+'\n')


def main():
    source_pins, cases, observations = {}, [], defaultdict(list)
    strata = {label: dict(calls=0, gate_sum=[0., 0., 0.], gate_argmax=[0,0,0]) for label in ('no_enemy', 'enemy_present')}
    common = dict(calls=0, raw_min=math.inf, raw_max=-math.inf, raw_equal_clip10=0,
                  abs_tanh_above_099=0, rounded_math_tanh_float32_equals_one=0,
                  cases_with_variable_common=0, cases=0, unique_raw_values=set())
    setup, queue, fixed = [], [], []
    for accepted in sorted((PERF/'comparison_accepted').glob('*.json')):
        phase = accepted.stem.split('_')[0]
        if phase not in ('exploration','resource'): continue
        a = read(accepted); attempt = Path(a['attempt']); recovered = attempt/'job01/recovered'
        inventory_path = recovered/'inventory.json'
        assert sha(inventory_path) == a['inventory_sha256']
        inventory = read(inventory_path)
        source_pins[str(inventory_path.relative_to(ROOT))] = sha(inventory_path)
        def checked(p):
            pin = inventory[str(p.relative_to(recovered))]
            assert p.stat().st_size == pin['bytes'] and sha(p) == pin['sha256']
            source_pins[str(p.relative_to(ROOT))] = pin['sha256']
            return p
        report = read(attempt/'recovery_done.json')
        assert report['status'] == 'all_raw_independently_verified'
        setup.append(max(0,report['notebook_wall_seconds']-sum(x['all_case_seconds'] for x in report['times'])))
        queue.append(max(0,report['full_POST_to_host_audit_seconds']-report['notebook_wall_seconds']))
        fixed.append(report['fixed_all_host_API_bytes'])
        times = {r['card_id']:r for r in report['times']}; sizes = {r['card_id']:r for r in report['sizes']}
        source_pins[str((attempt/'recovery_done.json').relative_to(ROOT))] = sha(attempt/'recovery_done.json')
        for row in report['verified_rows']:
            assert row['verified'] and row['error'] is None
            case_id = row['card_id']; candidates = list((recovered/'files').glob('*/matches/'+case_id))
            assert len(candidates) == 1
            case = candidates[0]; raw_path = checked(case/'0/validation_results.json')
            assert sha(raw_path) == row['raw_result_sha256']
            data = read(raw_path); detail = data['details']['0']; own = data['own']
            assert own == row['color'] and detail['error'] is False and detail['scores'][own] == row['score']
            observations[(row['opponent'],row['color'],row['variant'])].append(dict(times[case_id], **sizes[case_id]))
            if phase != 'exploration': continue
            metrics = read(checked(case/'metrics.json'))
            diagnostics = detail['diagnostics']
            # Source-verified validation status provides one winner/draw for this case.
            assert sum(data[k] for k in ('win','loss','draw')) == 1
            sign = int(data['win'])-int(data['loss'])
            h = diagnostics['winner_hit_rate']; bonus = diagnostics['time_bonus']
            outcome_part, accuracy_part, time_part = .1*sign, .3*sign*h, sign*bonus
            assert math.isclose(.5+outcome_part+accuracy_part+time_part, row['score'], abs_tol=1e-13)
            result = 'Win' if data['win'] else ('Lose' if data['loss'] else 'Draw')
            cases.append(dict(card_id=case_id, seed=row['seed'],opponent=row['opponent'],color=own,variant=row['variant'],
                              score=row['score'],result=result,own_alive=detail['numAlives'][own],
                              enemy_alive=detail['numAlives']['Blue' if own=='Red' else 'Red'],
                              end_reason=detail['endReason'],sim_seconds=diagnostics['spent_time'],
                              own_shots=diagnostics['launched_missiles'][own],own_hits=diagnostics['hit_counts'][own],
                              outcome_part=outcome_part, accuracy_part=accuracy_part,time_part=time_part,
                              raw_path=str(raw_path.relative_to(ROOT)),raw_sha256=sha(raw_path)))
            if row['variant'] != 'SwitchResidual': continue
            for label, s in metrics['switch_context_summary'].items():
                assert label.startswith('SubmissionAgent|')
                n = int(re.search(r'enemy_tracks=(\d+)',label).group(1))
                dst = strata['enemy_present' if n else 'no_enemy']; dst['calls'] += s['calls']
                for i in range(3):
                    dst['gate_sum'][i] += s['gate_sum'][i]; dst['gate_argmax'][i] += s['gate_argmax_counts'][i]
            values = set(); stream = checked(case/'calls.jsonl.xz')
            with lzma.open(stream,'rt') as f:
                for line in f:
                    step = json.loads(line)
                    if step.get('kind') != 'step' or step.get('module') != 'SubmissionAgent': continue
                    obs = dict(step['input']['items'][0]['items']); encoded = obs['common']
                    assert encoded['@'] == 'array' and encoded['dtype'] == '<f4' and encoded['shape'] == [1]
                    value, = struct.unpack('<f',base64.b64decode(encoded['data'],validate=True)); assert math.isfinite(value)
                    values.add(value); common['calls'] += 1
                    common['raw_min'] = min(common['raw_min'],value); common['raw_max'] = max(common['raw_max'],value)
                    common['raw_equal_clip10'] += value == 10
                    tv = math.tanh(value); common['abs_tanh_above_099'] += abs(tv) > .99
                    common['rounded_math_tanh_float32_equals_one'] += struct.unpack('<f',struct.pack('<f',tv))[0] == 1.
            common['cases'] += 1; common['cases_with_variable_common'] += len(values) > 1; common['unique_raw_values'].update(values)
    assert len(cases) == 160 and len(observations) == 20 and common['cases'] == 80
    assert sum(s['calls'] for s in strata.values()) == common['calls']
    common['unique_raw_values'] = sorted(common['unique_raw_values'])
    common['scope'] = 'saved observation bytes + scalar math.tanh/float32 rounding; actual torch output not rerun'
    for s in strata.values(): s['mean_gate'] = [v/s['calls'] for v in s['gate_sum']]
    groups = {}
    for opponent in ('B26','A25'):
        for variant in ('R0','SwitchResidual'):
            rs = [c for c in cases if c['opponent']==opponent and c['variant']==variant]
            losses = [c for c in rs if c['result']=='Lose']
            groups[opponent+'/'+variant] = dict(n=len(rs),results=dict(Counter(c['result'] for c in rs)),
                end_reasons=dict(Counter(c['end_reason'] for c in rs)),
                loss_own_alive=dict(Counter(str(c['own_alive']) for c in losses)),
                losses_at_least_3_alive=sum(c['own_alive']>=3 for c in losses),
                mean={k:statistics.mean(c[k] for c in rs) for k in ('score','sim_seconds','own_shots','own_hits','outcome_part','accuracy_part','time_part')})
    deltas = {}
    for op in ('B26','A25'):
        a,b=groups[op+'/R0']['mean'],groups[op+'/SwitchResidual']['mean']
        deltas[op]={key:b[key]-a[key] for key in ('score','outcome_part','accuracy_part','time_part','own_shots','own_hits')}
    z = ROOT/'experiments/2026-11-12_residual-half/candidate/SwitchResidual_half_candidate.zip'
    source_pins[str(z.relative_to(ROOT))] = sha(z)
    with zipfile.ZipFile(z) as archive:
        cfg = json.loads(archive.read('agent_config.json')); assert cfg['remaining_time_clipping'] == 10 and cfg['use_remaining_time'] is True
        code = archive.read('R8ContestPyAgentSample01.py').decode(); assert 'min((maxTime-self.manager.getElapsedTime())/60.0,self.remaining_time_clipping)' in code
    save('existing_case_diagnosis.json',dict(status='160_saved_cases_and_80_candidate_streams_verified',groups=groups,
        score_decomposition_candidate_minus_R0=deltas,gate_summary=strata,common_feature=common,
        posthoc_descriptive_only=True,new_performance_samples=0,causal_explanation_proven=False))
    with (HERE/'existing_cases.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(cases[0]),lineterminator='\n');w.writeheader();w.writerows(cases)
    per_condition={ '/'.join(k):{field:max(r[field] for r in values) for field in ('all_case_seconds','official_process_seconds','case_bytes')} | dict(n=len(values)) for k,values in observations.items()}
    estimates={};factor=1.5;proofs=[]
    for phase in ('exploration','confirmation'):
        durations=[];bytes_total=0
        for job in read(PERF/'comparison_plan.json')['jobs']:
            if job['phase'] != phase:continue
            obs=[per_condition['/'.join(c[k] for k in ('opponent','color','variant'))] for c in job['cards']]
            duration=factor*(max(setup)+max(queue)+sum(c['all_case_seconds'] for c in obs))
            size=math.ceil(factor*max(fixed))+sum(math.ceil(factor*c['case_bytes']) for c in obs)
            bytes_total+=size;durations.append(duration)
            proofs.append(dict(job_id=job['id'],seconds=duration,bytes=size,lease16200_fit=duration<=16200,cap_fit=size<=job['all_raw_cap_bytes']))
        lanes=[durations[0]]*3
        for duration in durations[1:]:i=min(range(3),key=lanes.__getitem__);lanes[i]+=duration
        estimates[phase]=dict(wall_seconds=max(lanes),whole_hours_reserved=math.ceil(max(lanes)/3600),raw_bytes=bytes_total)
    save('resource_reference.json',dict(status='new_design_reference_only_not_a_new_candidate_resource_gate',
        observations=180,factor=factor,per_condition_maximum=per_condition,setup_max_seconds=max(setup),
        external_queue_recovery_max_seconds=max(queue),fixed_bytes_max=max(fixed),estimates=estimates,
        new_candidate_must_pass_fresh_resource20=True,scores_used_for_resource_estimation=False,job_predictions=proofs))
    save('source_pins.json',source_pins)
    print(json.dumps(dict(groups=groups,delta=deltas,gate=strata,common={k:v for k,v in common.items() if k!='unique_raw_values'},forecast=estimates),ensure_ascii=False))


if __name__ == '__main__':main()
