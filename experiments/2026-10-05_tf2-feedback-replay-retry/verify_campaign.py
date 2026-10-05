"""Independent recovery: bytes, frozen masks, hidden and original action/RNG checks."""
import base64
from types import SimpleNamespace
from campaign_common import *
from remote import verify_archive, directory, OWNER
from logits_check import decode_array, check_hidden_tree, inspect, layout


class Discrete:
    def __init__(self,n): self.n = n


def verify_result(result, entry, pin, config, dest):
    assert result['status'] == 'one_step_replay_verified' and result['snapshot_sha256'] == pin['sha256']
    assert result['asset'] == pin['asset'] and result['time_s'] == pin['time_s']
    assert result['case']['case'] == pin['case']
    assert result['original'] == result['repeat'] and result['original_action_hidden_rng_reproduced']
    assert result['identical_input_negative_control'] and result['non_shot_inputs_unchanged']
    assert result['performance_samples_added'] == 0
    original, intervention = result['original'], result['intervention']
    assert original['action'] == entry['action'] == result['expected_original']['action']
    assert original['observation_sha256'] == entry['observation_sha256'] == result['expected_original']['observation_sha256']
    assert original['rng_after_sha256'] == entry['rng_after_sha256'] == result['expected_original']['rng_after_sha256']
    assert original['hidden_after_sha256'] == result['expected_original']['hidden_after_sha256']
    assert original['parent_shot_input'] == pin['parent_shot_input']
    assert original['mask_inputs']['enemy_observation_mask'] == pin['enemy_observation_mask']
    for label in ('original','repeat','intervention'):
        value = result[label]
        raw = read(dest/(label+'_raw_logits.json'))
        assert raw == value['policy_logits']
        logits, fingerprint = decode_array(raw)
        assert raw['shape'] == [37] and fingerprint == value['policy_logits_sha256']
        assert value['hidden_tree'] == read(dest/(label+'_raw_hidden.json'))
        hidden, fingerprint = check_hidden_tree(value['hidden_tree'])
        assert hidden and fingerprint == value['hidden_after_sha256']
        mapping = value['logits_validation']['layout']
        sizes = {h['head']:Discrete(h['size']) for h in mapping['heads']}
        assert list(sizes) == ['pitch','shotInterval','shotThreshold','target','turn']
        assert [s.n for s in sizes.values()] == [9,5,6,6,11]
        inputs = value['mask_inputs']
        observation = dict(parent=[None],enemy=[None]*5,action_mask=inputs['action_mask'],
                           observation_mask={'enemy':inputs['enemy_observation_mask']})
        expected_layout = layout(observation,SimpleNamespace(spaces=[SimpleNamespace(spaces=sizes)]),config,['parent','enemy'])
        assert mapping == expected_layout
        checked = inspect(logits,expected_layout,hidden)
        assert checked == value['logits_validation'] == read(dest/(label+'_validation.json')) and checked['valid']
        assert checked['counts']['nan'] == checked['counts']['positive_inf'] == 0 and checked['hidden_finite']
    assert original['mask_inputs'] == intervention['mask_inputs']
    for v in (original,intervention):
        values,_ = decode_array(v['parent_array'])
        assert v['parent_array']['shape'] == [1,30] and values[3:9] == v['parent_shot_input']
    a,b = original['parent_array'],intervention['parent_array']
    assert a['dtype'] == b['dtype']
    ab,bb = base64.b64decode(a['bytes_base64']),base64.b64decode(b['bytes_base64'])
    width = int(a['dtype'][2:])
    assert ab[:3*width] == bb[:3*width] and ab[9*width:] == bb[9*width:]
    if result['case']['first_change_s'] is None:
        assert original == intervention and result['intervention_scope'] == 'identical_input'
    else:
        assert intervention['modified'] and intervention['parent_shot_input'] == [1,0,0,0,0,0]
        assert result['intervention_scope'] == 'only_parent_0_shot_slots_3_to_8'
    assert result['sampled_action_changed'] == (original['action'] != intervention['action'])
    assert result['policy_logits_changed'] == (original['policy_logits_sha256'] != intervention['policy_logits_sha256'])
    assert result['hidden_changed'] == (original['hidden_after_sha256'] != intervention['hidden_after_sha256'])


def verify_job(job):
    p,spec = plan(),read(RESUME/'manifest.json')
    run = verify_archive(job)
    state = read(run/'summary.json')
    assert read(run/'comparison_spec.json') == state['comparison'] == spec
    assert read(run/'retry_execution.json') == read(HERE/'execution.json')
    assert state['execution_id'] == p['execution_id'] and state['job'] == job['job'] and state['phase'] == 2
    assert state['run_id'] == run.name and state['status'] == 'batch_complete_pending_recovery'
    assert state['error_matches'] == 0 and state['active_match'] is None
    assert state['planned_matches'] == 0 and not state['matches']
    assert not state['auto_adopt'] and state['performance_samples_added'] == 0
    assert state['zip_sha256'] == spec['base_spec']['zip_sha256']
    for n,h in {**p['core_helper_sha256'],**p['extra_helper_sha256']}.items(): assert sha(run/'helpers'/n) == h,n
    for n,h in spec['base_spec']['base_files'].items(): assert sha(run/'payload'/n) == h,n
    assert sha(run/spec['base_spec']['zip_name']) == spec['base_spec']['zip_sha256']
    assert read(run/'environment.json') == state['environment'] == read(FROZEN/'environment.json')
    assert read(run/'weights_input/cpu_weights_manifest.json') == spec['weight_manifest']
    for value in spec['weight_manifest']['candidates'].values():
        path = run/'weights_input'/value['file']
        assert sha(path) == value['sha256'] and path.stat().st_size == value['bytes']
    for n,h in expected_agent(spec).items(): assert sha(run/'payload/eval/SubmissionAgent'/n) == h,n
    config = read(run/'payload/eval/SubmissionAgent/model_config.json')
    assert [r['snapshot_index'] for r in state['replay_results']] == job['snapshot_indices']
    for row in state['replay_results']:
        pin = p['snapshots'][row['snapshot_index']]
        source = ROOT/pin['source_file']
        manifest = read(source.parent/'feedback_capture_manifest.json')
        entry = next(e for e in manifest['snapshots'] if e['sha256'] == pin['sha256'])
        assert row['source_job'] == pin['job'] and row['source_match'] == str(source.parent).split('/files/')[1].split('/',1)[1]
        assert row['source_entry'] == entry
        dest = run/row['directory']
        assert {f.name:sha(f) for f in dest.iterdir() if f.is_file()} == row['files_sha256']
        assert sha(dest/'snapshot.pkl') == sha(source) == pin['sha256']
        assert sha(dest/'capture_manifest.json') == sha(source.parent/'feedback_capture_manifest.json')
        result = read(dest/'replay_result.json')
        assert result == row['result'] and result['case'] == manifest['case']
        verify_result(result,entry,pin,config,dest)
    launch = read(directory(job)/'launch/launch_report.json')
    return dict(status='job_complete_raw_verified',job=job['job'],phase=2,run_id=run.name,
        campaign_id=p['campaign_id'],completed_matches_verified=0,error_matches=0,
        replay_snapshots_verified=len(state['replay_results']),inventory_sha256=sha(directory(job)/'recovered/inventory.json'),
        kernel=OWNER+'/'+job['slug'],version=job['version'],kernel_id=launch['kernel_id'],auto_adopt=False,
        matches=[],replay_results=state['replay_results'])


def aggregate(reports,p):
    assert len({r['job'] for r in reports}) == len(reports)
    assert all(r['status'] == 'job_complete_raw_verified' and r['campaign_id'] == p['campaign_id'] for r in reports)
    rows = sorted([row for r in reports for row in r['replay_results']],key=lambda row:row['snapshot_index'])
    return dict(status='complete_raw_verified' if {r['job'] for r in reports} == {1,2} else 'incomplete_replay_only',
        diagnostic_matches_verified=0,performance_matches_verified=0,performance_samples_added=0,
        primary='no_candidate_selected',auto_adopt=False,selection_candidates=[],replay_snapshots_verified=len(rows),
        sampled_action_changes=sum(r['result']['sampled_action_changed'] for r in rows),
        logits_changes=sum(r['result']['policy_logits_changed'] for r in rows),
        hidden_changes=sum(r['result']['hidden_changed'] for r in rows),
        limitations=['one_step_input_effect_only','no_counterfactual_score','not_a_policy_candidate'],replay_results=rows)
