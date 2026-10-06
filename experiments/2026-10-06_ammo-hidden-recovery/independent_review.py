"""A second review of raw bytes, repeats, exact gate and inference counts; stdlib only."""
import copy
import hashlib
import json
import struct
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
CAMPAIGN=ROOT/'experiments/2026-10-06_ammo-hidden-diagnostic'
OLD=ROOT/'experiments/2026-10-05_tf2f-ammo-diagnostic'
def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(v):return hashlib.sha256(json.dumps(v,ensure_ascii=False,allow_nan=False).encode()).hexdigest()
def field(v,k):assert v[0]=='dict';return dict(v[1])[k]

def main():
    verification=read(HERE/'verification.json')
    for n,h in verification['proof_sha256'].items():assert sha(HERE/n)==h
    dest=CAMPAIGN/'job01/recovered';inventory=read(dest/'inventory.json')
    assert sha(dest/'inventory.json')==verification['inventory_sha256']
    for n,v in inventory.items():
        p=dest/n[4:] if n.startswith('api/') else dest/'files'/n
        assert p.stat().st_size==v['bytes'] and sha(p)==v['sha256'],n
    run=dest/'files'/verification['run_id'];summary=read(run/'summary.json')
    results={};checks=[];limits=[]
    for label in ('success_state','failed_state'):
        results[label]={}
        for tag in ('original','repeat','monitored','monitored_repeat'):
            d=run/'diagnostics'/label/tag;r=read(d/'result.json');b=read(d/'before.json')
            results[label][tag]=r
            assert b['observation']==r['observation'] and digest(b['observation'])==r['observation_sha256']
            assert digest(b['hidden'])==r['hidden_before_sha256'] and digest(b['rng_before'])==r['rng_before_sha256']
            assert digest(r['rng_after'])==r['rng_after_sha256']
            assert r['actual_model_arguments']==read(d/'actual_model_arguments.json')
            assert digest(r['actual_model_arguments'])==r['model_arguments_sha256']
            assert r['hidden_after']==read(d/'raw_hidden.json') and r['policy_logits']==read(d/'raw_logits.json')
            assert r['original_reproduced']==all(r['original_checks'].values())
            assert r['logits_validation']['valid'] and r['forward_calls']==1
            assert read(d/'cpu_identity.json')==verification['cpu_identity']
            assert not (d/'exception.json').exists();limits.append(read(d/'limits.json'))
            checks.append(r['original_reproduced'])
    repeat=all(v['original']==v['repeat'] and v['monitored']==v['monitored_repeat'] for v in results.values())
    neutral=all(v['original']==v['monitored'] for v in results.values())
    gate=dict(identical_input_repeats_equal=repeat,additional_monitor_neutral=neutral,all_original_states_exactly_reproduced=all(checks))
    gate['resume_allowed']=all(gate.values())
    assert gate==verification['diagnostic_gate']==read(run/'diagnostic_gate.json')==summary['diagnostic_gate']
    remaining=[]
    if gate['resume_allowed']:
        for condition in (1,2):
            calls={}
            for label in ('A_original','TF2F_original','TF2F_repeat','TF2F_restored'):
                d=run/'replays'/f'condition{condition:02d}'/label
                r=read(d/'result.json');calls[label]=r;remaining.append(r)
                assert r['forward_calls']==1 and r['logits_validation']['valid'] and not (d/'exception.json').exists()
                if label!='TF2F_restored':assert r['original_reproduced']
                assert read(d/'cpu_identity.json')==verification['cpu_identity'];limits.append(read(d/'limits.json'))
            assert calls['TF2F_original']==calls['TF2F_repeat']
            before,after=calls['TF2F_original'],calls['TF2F_restored']
            assert before['hidden_before_sha256']==after['hidden_before_sha256'] and before['rng_before_sha256']==after['rng_before_sha256']
            a,b=field(before['observation'],'parent'),field(after['observation'],'parent')
            assert a[:3]==b[:3]==['array','<f4',[1,30]]
            ab,bb=bytes.fromhex(a[3]),bytes.fromhex(b[3])
            assert ab[:68]==bb[:68] and ab[72:]==bb[72:]
            assert struct.unpack('<f',ab[68:72])[0]==(4 if condition==1 else 5)
            assert struct.unpack('<f',bb[68:72])[0]==5
            restored=copy.deepcopy(after['observation']);field(restored,'parent')[3]=a[3]
            assert restored==before['observation']
            if condition==2:assert before==after==calls['A_original']
    else:assert not (run/'replays').exists() and not summary['resume_started']
    old_run=next((OLD/'job02/recovered/files').glob('cpu_ammo*'))
    old_results={k:read(old_run/'replays/condition00'/k/'result.json') for k in ('A_original','TF2F_original','TF2F_repeat','TF2F_restored')}
    assert old_results['TF2F_original']==old_results['TF2F_repeat']
    campaign=read(CAMPAIGN/'campaign.json')
    for label in ('A_original','TF2F_original','TF2F_repeat'):
        variant='A' if label=='A_original' else 'TF2F'
        pin=next(x for x in campaign['states'] if x['condition_index']==0 and x['variant']==variant)
        encoded=read(run/'sources'/pin['local_name']/'input.json');r=old_results[label]
        assert r['action']==pin['entry']['action']
        for key in ('observation','hidden_after','rng_after','policy_logits','actual_model_arguments'):assert r[key]==encoded[key]
    before,after=old_results['TF2F_original'],old_results['TF2F_restored']
    a,b=field(before['observation'],'parent'),field(after['observation'],'parent')
    ab,bb=bytes.fromhex(a[3]),bytes.fromhex(b[3])
    assert ab[:68]==bb[:68] and ab[72:]==bb[72:]
    assert struct.unpack('<f',ab[68:72])[0]==1 and struct.unpack('<f',bb[68:72])[0]==2
    restored=copy.deepcopy(after['observation']);field(restored,'parent')[3]=a[3]
    assert restored==before['observation']
    assert before['hidden_before_sha256']==after['hidden_before_sha256'] and before['rng_before_sha256']==after['rng_before_sha256']
    assert before['action'][0]['turn']==9 and after['action'][0]['turn']==4
    assert after['action']==old_results['A_original']['action']
    prior=read(ROOT/'experiments/2026-10-06_tf2f-ammo-recovery/verification.json')
    assert prior['replay_inferences_verified']==4 and prior['replay_inferences_planned']==12
    assert len(remaining)==verification['remaining_ammo_calls_verified']
    assert 4+len(remaining)==verification['total_ammo_calls_verified']
    assert len(limits)==8+len(remaining)
    assert max(x['action_seconds'] for x in limits)==verification['max_action_seconds']
    assert max(x['peak_rss_bytes'] for x in limits)/1024**3==verification['max_rss_gib']
    answer=dict(status='passed',raw_inventory_files_rechecked=len(inventory),full_pre_and_post_evidence_checked=8,
        repeat_equal=repeat,additional_monitor_neutral=neutral,original_checks=checks,diagnostic_gate=gate,
        remaining_calls_checked=len(remaining),ammo_calls_total=4+len(remaining),inference_counts_separated=True,
        intervention_bytes_and_same_ammo_control_checked=bool(remaining),old_failure_preserved=verification['original_failure_preserved'],
        performance_samples_added=0,selection_status='no_candidate_selected',source_sha256={'verification.json':sha(HERE/'verification.json')})
    (HERE/'independent_verification.json').write_text(json.dumps(answer,ensure_ascii=False,indent=2)+'\n')
    print('独立再検算成功: 全原票SHA・8診断の前後bytes・反復/監視・ゲート・弾数検証件数。')

if __name__=='__main__':main()
