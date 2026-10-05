"""Second stdlib-only review of causal scope, raw bytes and count bookkeeping."""
import copy
import hashlib
import json
import struct
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CAMPAIGN=ROOT/'experiments/2026-10-05_tf2f-ammo-diagnostic'


def read(path):return json.loads(path.read_text())
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def digest(value):return hashlib.sha256(json.dumps(value,ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def field(tree,name):
    assert tree[0]=='dict'
    return dict(tree[1])[name]


def main():
    v=read(HERE/'verification.json')
    for n,h in v['proof_sha256'].items():assert sha(HERE/n)==h,n
    for n,h in v['reports_sha256'].items():assert sha(HERE/'verified_jobs'/f'job{int(n):02d}.json')==h,n
    runs={j:next((CAMPAIGN/f'job{j:02d}/recovered/files').glob('cpu_ammo*')) for j in range(1,6)}
    states=[]
    for j in (1,3,4):
        summary=read(runs[j]/'summary.json')
        for match in summary['matches']:
            dest=runs[j]/match['directory'];entry=read(dest/'feedback_capture_manifest.json')['snapshots'][0]
            encoded=read(dest/entry['full_input_file'])
            assert sha(dest/entry['file'])==entry['sha256'] and sha(dest/entry['full_input_file'])==entry['full_input_sha256']
            for name,key in (('observation','observation_sha256'),('hidden_before','hidden_sha256'),('hidden_after','hidden_after_sha256'),
                             ('rng_before','rng_before_sha256'),('rng_after','rng_after_sha256'),('actual_model_arguments','model_arguments_sha256')):
                assert digest(encoded[name])==entry[key]
            states.append((j,match,entry,encoded))
    assert len(states)==6
    dest=runs[2]/'replays/condition00'
    results={label:read(dest/label/'result.json') for label in ('A_original','TF2F_original','TF2F_repeat','TF2F_restored')}
    sources={match['variant']:(entry,encoded) for j,match,entry,encoded in states if j==1}
    for label in ('A_original','TF2F_original','TF2F_repeat'):
        mode='A' if label=='A_original' else 'TF2F'
        entry,encoded=sources[mode];result=results[label]
        assert result['observation']==encoded['observation'] and result['action']==entry['action']
        assert result['hidden_after']==encoded['hidden_after'] and result['rng_after']==encoded['rng_after']
        assert result['policy_logits']==encoded['policy_logits']
        assert result['actual_model_arguments']==encoded['actual_model_arguments']
    assert results['TF2F_original']==results['TF2F_repeat']
    before,after=results['TF2F_original'],results['TF2F_restored']
    a,b=field(before['observation'],'parent'),field(after['observation'],'parent')
    assert a[:3]==b[:3]==['array','<f4',[1,30]]
    ab,bb=bytes.fromhex(a[3]),bytes.fromhex(b[3])
    assert ab[:68]==bb[:68] and ab[72:]==bb[72:]
    assert struct.unpack('<f',ab[68:72])[0]==1. and struct.unpack('<f',bb[68:72])[0]==2.
    restored=copy.deepcopy(after['observation']);field(restored,'parent')[3]=a[3]
    assert restored==before['observation']
    assert before['hidden_before_sha256']==after['hidden_before_sha256'] and before['rng_before_sha256']==after['rng_before_sha256']
    assert before['action'][0]['turn']==9 and after['action'][0]['turn']==4
    assert after['action']==results['A_original']['action']
    comparison={key:results['A_original'][key]==after[key] for key in
        ('observation_sha256','model_arguments_sha256','policy_logits_sha256','hidden_after_sha256','rng_after_sha256','action')}
    assert comparison==dict(observation_sha256=False,model_arguments_sha256=False,policy_logits_sha256=False,
        hidden_after_sha256=False,rng_after_sha256=True,action=True)
    comparisons=read(HERE/'captured_input_comparison.json')
    assert comparisons[2]['observation_equal'] and not comparisons[2]['full_input_differences']
    assert all(c['hidden_before_equal'] and c['rng_before_equal'] for c in comparisons)
    failure=read(HERE/'failed_replay_analysis.json')
    assert failure['hidden_difference']['changed_elements']==427 and failure['hidden_difference']['elements']==512
    assert failure['logit_difference']['changed_elements']==25
    assert failure['source_capture_cpu']['vendor_id']=='GenuineIntel' and failure['replay_cpu']['vendor_id']=='AuthenticAMD'
    assert failure['source_capture_cpu']['cpu_capability']==failure['replay_cpu']['cpu_capability']=='AVX2'
    assert v['replay_inferences_attempted']==v['replay_inferences_verified']+v['replay_inferences_failed']==5
    assert v['replay_inferences_verified']+v['replay_inferences_failed']+v['replay_inferences_unattempted']==v['replay_inferences_planned']==12
    assert v['performance_samples_added']==0 and v['selection_status']=='no_candidate_selected'
    assert not v['all_three_conditions_complete']
    save=dict(status='passed',captured_states_independently_checked=6,strict_original_and_repeat_reproduced=True,
        changed_bytes_only_parent_17=True,hidden_and_starting_RNG_equal=True,
        restored_input_ammo=2.,original_input_ammo=1.,original_turn=9,restored_turn=4,
        restored_vs_A=comparison,one_step_effect_only=True,cpu_difference_observed_cause_unconfirmed=True,
        counts_consistent=True,source_sha256={str(p.relative_to(ROOT)):sha(p) for p in
            [HERE/'verification.json',HERE/'failed_replay_analysis.json',HERE/'captured_input_comparison.json',
             *[dest/label/'result.json' for label in results]]})
    (HERE/'independent_verification.json').write_text(json.dumps(save,ensure_ascii=False,indent=2)+'\n')
    print('独立再検算成功: 全6状態SHA、元/反復厳密一致、1値介入、未完了件数、Aとの差の限界。')


if __name__=='__main__':main()
