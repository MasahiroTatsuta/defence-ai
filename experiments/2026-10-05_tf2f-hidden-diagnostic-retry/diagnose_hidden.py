"""Kaggle only: preserve exact hidden bytes and test observer neutrality."""
import copy
import json
import math
import os
from pathlib import Path
import sys
from snapshot_core import fingerprint, unpack_checked, restore_rng, rng_state
from trace_io import native, save
from logits_check import hidden_tree, check_hidden_tree, encode_array, inspect, layout


def compare(a,b):
    av,ah = check_hidden_tree(a);bv,bh = check_hidden_tree(b)
    assert len(av) == len(bv) == 512
    assert all(math.isfinite(v) for v in av+bv), 'nonfinite saved hidden'
    differences = [abs(x-y) for x,y in zip(av,bv)]
    return dict(bytes_equal=ah == bh, unequal_components=sum(x != y for x,y in zip(av,bv)),
        max_absolute_difference=max(differences), a_sha256=ah,b_sha256=bh)


def infer(snapshot,monitored):
    import torch
    import SubmissionAgent
    from ASRCAISim1.plugins.HandyRLUtility.util import map_r
    policy = SubmissionAgent.getUserPolicy()
    args = (snapshot['reward'],snapshot['done'],snapshot['info'],snapshot['agent'],
            snapshot['observation_space'],snapshot['action_space'])
    policy.step(copy.deepcopy(snapshot['observation']),*args)
    policy.hidden = {snapshot['agent']:copy.deepcopy(snapshot['hidden'])}
    model = policy.model
    original = model.forward
    observed = {}
    def checker(obs,state,seq_len=None,mask=None):
        answer = original(obs,state,seq_len,mask)
        native_obs = map_r(obs,lambda v:v.detach().numpy().squeeze(0))
        mapping = layout(native_obs,model.action_space,model.model_config,model.entity_embeds)
        logits = answer['policy'].detach().numpy().squeeze(0)
        hidden = map_r(answer['hidden'],lambda v:v.detach().numpy().squeeze(0))
        values,_ = check_hidden_tree(hidden_tree(hidden))
        assert logits.shape == (37,) and len(values) == 512
        assert inspect(logits.tolist(),mapping,values)['valid']
        return answer
    if monitored:model.forward = checker
    def hook(_model,_args,answer):
        observed.update(map_r(answer,lambda v:v.detach().numpy().squeeze(0)))
    handle = model.register_forward_hook(hook)
    restore_rng(snapshot['rng_before'])
    try:
        action = policy.step(copy.deepcopy(snapshot['observation']),*args)
        after = rng_state()
    finally:
        handle.remove();model.forward = original
    tree = hidden_tree(policy.hidden[snapshot['agent']])
    values,digest = check_hidden_tree(tree)
    mapping = layout(snapshot['observation'],snapshot['action_space'],snapshot['model_config'],model.entity_embeds)
    diagnostics = inspect(observed['policy'].tolist(),mapping,values)
    assert diagnostics['valid'] and digest == fingerprint(policy.hidden[snapshot['agent']])
    return dict(action=native(action),hidden_tree=tree,hidden_after_sha256=digest,
        logits=encode_array(observed['policy']),rng_after_sha256=fingerprint(after),diagnostics=diagnostics,mapping=mapping,
        action_matches_saved=native(action) == snapshot['action'],
        hidden_matches_saved=digest == fingerprint(snapshot['hidden_after']),
        rng_matches_saved=fingerprint(after) == snapshot['rng_after_sha256'])


def main():
    assert sys.version_info[:2] == (3,10)
    import torch
    torch.set_num_threads(1);torch.use_deterministic_algorithms(True)
    assert not torch.cuda.is_available()
    config = json.loads(Path(sys.argv[1]).read_text());dest = Path(sys.argv[2])
    snapshots = [unpack_checked(Path(s['path']).read_bytes(),s['sha256']) for s in config['snapshots']]
    old,new = snapshots
    assert fingerprint(old['observation']) == fingerprint(new['observation']) == old['observation_sha256'] == new['observation_sha256']
    assert old['action'] == new['action'] and old['rng_before_sha256'] == new['rng_before_sha256'] and old['rng_after_sha256'] == new['rng_after_sha256']
    states = {}
    for label,snapshot in zip(('old','new'),snapshots):
        assert fingerprint(snapshot['hidden']) == snapshot['hidden_sha256']
        assert fingerprint(snapshot['rng_before']) == snapshot['rng_before_sha256']
        original = infer(snapshot,False);repeat = infer(snapshot,False);monitored = infer(snapshot,True)
        states[label] = dict(pre_hidden=hidden_tree(snapshot['hidden']),saved_post_hidden=hidden_tree(snapshot['hidden_after']),
            original=original,repeat=repeat,monitored=monitored,repeat_equal=original == repeat,
            monitor_equal=original == monitored)
        save(dest/(label+'_state.json'),states[label])
    result = dict(status='hidden_diagnostic_recorded',states=states,
        pre_difference=compare(states['old']['pre_hidden'],states['new']['pre_hidden']),
        post_difference=compare(states['old']['saved_post_hidden'],states['new']['saved_post_hidden']),
        exact_checks={label:dict(repeat_equal=state['repeat_equal'],monitor_equal=state['monitor_equal'],
            action_matches_saved=state['original']['action_matches_saved'],rng_matches_saved=state['original']['rng_matches_saved'],
            hidden_matches_saved=state['original']['hidden_matches_saved']) for label,state in states.items()},
        cpu=dict(affinity=sorted(os.sched_getaffinity(0)),cpuinfo=Path('/proc/cpuinfo').read_text(),
            capability=torch.backends.cpu.get_cpu_capability(),torch_config=torch.__config__.show()),
        snapshots_sha256=[s['sha256'] for s in config['snapshots']],performance_samples_added=0,auto_adopt=False)
    save(dest/'hidden_diagnostic.json',result)
    print(json.dumps({k:result[k] for k in ('status','pre_difference','post_difference','exact_checks')},indent=2))


if __name__ == '__main__':main()
