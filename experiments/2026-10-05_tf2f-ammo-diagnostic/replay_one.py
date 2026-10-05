"""Kaggle CPU: exactly one forward per fresh process, restoring real hidden/RNG."""
import copy
import sys
import time
import resource
from pathlib import Path
from ammo_core import tree, tree_hash, verify_tree, intervene, verify_intervention
from snapshot_core import fingerprint, unpack_checked, restore_rng, rng_state
from logits_check import encode_array, hidden_tree, check_hidden_tree, layout, inspect
from trace_io import native, save


def main():
    assert sys.version_info[:2] == (3,10)
    import torch
    import SubmissionAgent
    from ASRCAISim1.plugins.HandyRLUtility.util import map_r
    torch.set_num_threads(1)
    torch.use_deterministic_algorithms(True)
    assert not torch.cuda.is_available()
    import os
    os.sched_setaffinity(0,sorted(os.sched_getaffinity(0))[:4])
    source,sha,dest,restore = Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3]),sys.argv[4]
    dest.mkdir(parents=True,exist_ok=True)
    save(dest/'cpu_model_environment.json',dict(cpu_capability=torch.backends.cpu.get_cpu_capability(),
        torch_threads=torch.get_num_threads(),interop_threads=torch.get_num_interop_threads(),
        deterministic_algorithms=torch.are_deterministic_algorithms_enabled(),
        cpuinfo=Path('/proc/cpuinfo').read_text(),torch_config=torch.__config__.show()))
    snapshot = unpack_checked(source.read_bytes(),sha)
    for name,key in (('observation','observation_sha256'),('hidden','hidden_sha256'),
                     ('rng_before','rng_before_sha256'),('rng_after','rng_after_sha256')):
        assert fingerprint(snapshot[name]) == snapshot[key]
    assert not snapshot['done']
    policy = SubmissionAgent.getUserPolicy()
    assert snapshot['model_config'] == policy.model_config and snapshot['is_deterministic'] == policy.isDeterministic
    # Identical frozen StandalonePolicy construction/load, with no warm-up forward.
    policy.model = policy.model_class(snapshot['observation_space'],snapshot['action_space'],
        policy.actionDistributionClassGetter(snapshot['action_space']),policy.model_config)
    policy.model.load_state_dict(torch.load(policy.model_weight,map_location=torch.device('cpu')),strict=True)
    policy.model.eval()
    policy.hidden = {snapshot['agent']:copy.deepcopy(snapshot['hidden'])}
    assert fingerprint(policy.hidden[snapshot['agent']]) == snapshot['hidden_sha256']
    observation = copy.deepcopy(snapshot['observation']) if restore == '-' else intervene(snapshot['observation'],float(restore))
    actual,outputs,count = {},{},[0]
    converted = lambda v:v.detach().numpy().copy() if v is not None else None
    def before(_module,args):
        count[0] += 1
        assert count[0] == 1 and len(args) == 2
        actual.update(observation=map_r(args[0],converted),hidden=map_r(args[1],converted),seq_len=None,mask=None)
    def after(_module,_args,answer):
        outputs.update(map_r(answer,lambda v:v.detach().numpy().squeeze(0)))
    pre = policy.model.register_forward_pre_hook(before)
    post = policy.model.register_forward_hook(after)
    restore_rng(copy.deepcopy(snapshot['rng_before']))
    assert fingerprint(rng_state()) == snapshot['rng_before_sha256']
    try:
        started=time.perf_counter()
        action = policy.step(observation,snapshot['reward'],snapshot['done'],copy.deepcopy(snapshot['info']),
            snapshot['agent'],snapshot['observation_space'],snapshot['action_space'])
        action_seconds=time.perf_counter()-started
        rng_after = rng_state()
    finally:
        pre.remove();post.remove()
        if 'policy' in outputs:
            save(dest/'raw_logits.json',encode_array(outputs['policy']))
            save(dest/'raw_hidden.json',hidden_tree(policy.hidden[snapshot['agent']]))
    assert count[0] == 1
    limits=dict(action_seconds=action_seconds,peak_rss_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,
        action_limit_seconds=3.0,memory_limit_gib=7.5,model_construction_before_restoring_captured_state=True)
    save(dest/'limits.json',limits)
    assert 0 < action_seconds < 3.0 and limits['peak_rss_bytes'] < 7.5*1024**3
    observed = tree(observation)
    hidden = hidden_tree(policy.hidden[snapshot['agent']])
    hidden_values,hidden_sha = check_hidden_tree(hidden)
    mapping = layout(observation,snapshot['action_space'],snapshot['model_config'],policy.model.entity_embeds)
    assert outputs['policy'].shape == (37,) and len(hidden_values) == 512
    diagnostics = inspect(outputs['policy'].tolist(),mapping,hidden_values)
    save(dest/'validation.json',diagnostics)
    assert diagnostics['valid']
    before_tree,actual_tree = tree(snapshot['observation']),tree(actual)
    verify_tree(observed);verify_tree(actual_tree)
    changed = verify_intervention(before_tree,observed,float(observation['parent'][0,17]))
    # Model conversion must also differ only in the corresponding batched scalar.
    restored_actual = copy.deepcopy(actual)
    restored_actual['observation']['parent'][0,0,17] = snapshot['actual_model_arguments']['observation']['parent'][0,0,17]
    assert fingerprint(restored_actual) == fingerprint(snapshot['actual_model_arguments'])
    result = dict(status='single_forward_verified',forward_calls=count[0],snapshot_sha256=sha,
        observation=observed,observation_sha256=fingerprint(observation),
        hidden_before_sha256=fingerprint(snapshot['hidden']),rng_before_sha256=snapshot['rng_before_sha256'],
        actual_model_arguments=actual_tree,model_arguments_sha256=fingerprint(actual),
        action=native(action),hidden_after=hidden,hidden_after_sha256=hidden_sha,
        rng_after=tree(rng_after),rng_after_sha256=fingerprint(rng_after),
        policy_logits=encode_array(outputs['policy']),policy_logits_sha256=fingerprint(outputs['policy']),
        logits_validation=diagnostics,parent_remaining=float(observation['parent'][0,17]),input_bytes_changed=changed,
        original_reproduced=not changed,non_ammo_inputs_unchanged=True,performance_samples_added=0)
    assert tree_hash(result['rng_after']) == result['rng_after_sha256']
    if not changed:
        assert result['action'] == snapshot['action'], 'original action mismatch'
        assert result['hidden_after_sha256'] == fingerprint(snapshot['hidden_after']), 'original hidden mismatch'
        assert result['rng_after_sha256'] == snapshot['rng_after_sha256'], 'original RNG mismatch'
        assert result['policy_logits_sha256'] == fingerprint(snapshot['policy_logits']), 'original logits mismatch'
        assert result['model_arguments_sha256'] == fingerprint(snapshot['actual_model_arguments'])
    save(dest/'result.json',result)
    print('1推論検査成功:',snapshot['asset'],snapshot['time_s'],'残弾',result['parent_remaining'],flush=True)


if __name__ == '__main__': main()
