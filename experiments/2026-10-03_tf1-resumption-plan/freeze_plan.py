"""Freeze execution-only revision; preserve original 160-card statistical design."""
import hashlib
import json
from pathlib import Path
import subprocess

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
FRESH=ROOT/'experiments/2026-10-02_tf1-fresh'
DIAGNOSTIC=ROOT/'experiments/2026-10-03_tf1-baseline-diagnostic'
KEY=('seed','color','opponent','variant')


def read(p):return json.loads(p.read_text())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def digest(value):return hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True).encode()).hexdigest()


def main():
    subprocess.run(['git','cat-file','-e','a6dbe83^{commit}'],check=True,cwd=ROOT)
    diagnostic=read(DIAGNOSTIC/'recovery_verification.json')
    assert diagnostic['status']=='baseline_diagnostic_complete_recovered' and diagnostic['completed_combined_diagnostic_matches']==2
    assert diagnostic['error_matches']==0 and diagnostic['performance_samples_added']==0
    assert diagnostic['fixed_reference_hashes_verified'] and diagnostic['direct_full_replay']['full_match_equal_if_unchanged']
    original=read(FRESH/'manifest.json');failure=read(FRESH/'part1_failure_verification.json')
    committed=subprocess.check_output(['git','show','ef0c712:experiments/2026-10-02_tf1-fresh/part1_failure_verification.json'],cwd=ROOT)
    assert committed==(FRESH/'part1_failure_verification.json').read_bytes()
    assert failure['plan_id']==original['plan_id'] and failure['status']=='failed_incomplete_recovered'
    assert failure['completed_matches_verified']==12 and failure['completed_pairs_verified']==6 and failure['error_matches']==1
    oldrun=FRESH/'part1_recovered/files'/failure['run_id']
    inventory=read(FRESH/'part1_recovery_inventory.json')
    for name,value in inventory.items():
        if name.startswith(failure['run_id']+'/'):
            path=FRESH/'part1_recovered/files'/name
        else:
            assert name in ('defence-ai15.ipynb','kernel-metadata.json','kernel-log.json','kernel-log.txt')
            path=FRESH/'part1_recovered'/name
        assert path.stat().st_size==value['bytes'] and sha(path)==value['sha256'],name
    for name,h in original['helper_sha256'].items():assert sha(oldrun/'helpers'/name)==h,name
    state=read(oldrun/'summary.json');assert state['comparison']==read(oldrun/'comparison_spec.json')==original
    assert state['status']=='failed' and len(state['matches'])==12
    design=[c for part in original['parts'] for c in part['schedule']]
    assert len(design)==160 and len({tuple(c[k] for k in KEY) for c in design})==160
    assert sorted({c['seed'] for c in design})==original['seeds']==list(range(26100210,26100230))
    for i,row in enumerate(state['matches']):
        assert all(row[k]==v for k,v in design[i].items())
        assert row['weight_sha256']==original['fixed_weight_sha256']
        path=oldrun/row['directory']
        assert {str(p.relative_to(path)):sha(p) for p in path.rglob('*') if p.is_file()}==row['files_sha256']
    for i in range(0,160,2):
        a,b=design[i:i+2]
        assert all(a[k]==b[k] for k in KEY[:-1]) and {a['variant'],b['variant']}=={'A','TF1'}
    schedule=[dict(c,original_index=i) for i,c in enumerate(design) if i>=12]
    batches=[dict(batch=i//8+1,planned_matches=len(schedule[i:i+8]),schedule=schedule[i:i+8]) for i in range(0,len(schedule),8)]
    assert len(batches)==19 and [b['planned_matches'] for b in batches]==[8]*18+[4]
    assert [c['original_index'] for b in batches for c in b['schedule']]==list(range(12,160))
    assert all(b['planned_matches']%2==0 for b in batches)
    plan=dict(schema=1,revision=1,experiment='tf1_fresh_resumption',preimplementation_commit='a6dbe83',
        status='execution_protocol_frozen_not_implemented',source_plan_id=original['plan_id'],source_spec_sha256=sha(FRESH/'manifest.json'),
        fixed_weight_sha256=original['fixed_weight_sha256'],core_helper_sha256=original['helper_sha256'],
        full_design_schedule=design,performance_planned_matches=160,reused_completed_matches=12,new_planned_matches=148,
        diagnostic_performance_samples=0,historical_incomplete_attempts=1,auto_adopt=False,performance_status='not_evaluable',
        statistical_design=original['exploration_design'],statistical_design_unchanged=True,
        source_reuse=dict(kernel='masahirotatsuta/defence-ai15',version=1,kernel_id=136755213,run_id=failure['run_id'],
            original_indices=list(range(12)),recovery_report_sha256=sha(FRESH/'part1_failure_verification.json'),
            inventory_sha256=sha(FRESH/'part1_recovery_inventory.json'),raw_inventory_files_rechecked=len(inventory),
            validated_prefix_rows_sha256=digest(state['matches']),reuse_location='local_recovery_and_final_aggregation_only',
            historical_run_status='failed',source_match_errors=0,old_incomplete_attempt_included=False),
        diagnostic_gate=dict(kernel='masahirotatsuta/defence-ai17',version=1,kernel_id=136806144,
            recovery_verification_sha256=sha(DIAGNOSTIC/'recovery_verification.json'),passed=True),
        execution=dict(match_timeout_seconds=1800,notebook_timeout_seconds=21600,batch_size=8,planned_batches=19,
            environment_restore_timeout_seconds=2700,action_timeout_seconds=3.0,memory_limit_gib=7.5,adapter_limit_seconds=.25,
            cpu=True,private=True,internet=False,runtime_kernel='masahirotatsuta/defence-ai4',runtime_version=2,
            weights_kernel='masahirotatsuta/defence-ai11',weights_version=1,logging='all_original_streams',
            previous_batch_recovery_required=True,old_locks_and_failed_raw_data_preserved=True),
        batches=batches,notebooks_prepared=False,actual_new_matches_started=0,
        requires_before_first_launch=['revalidate reused 12 matches with unchanged original match/pair checker',
            'implement notebooks, provenance-aware recovery/aggregation and local regression checks',
            'save implementation commit; verify current input versions/settings and single-POST lock'])
    plan['plan_id']=digest(plan)
    (HERE/'manifest.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2)+'\n')
    verification=dict(status='passed',plan_id=plan['plan_id'],actual_kaggle_post=False,actual_new_matches_started=0,
        tests=['original failed recovery report bytes and all 339 artifact hashes/sizes unchanged',
            '12 saved card rows/file manifests/weight match exact original prefix',
            'all original 160 cards unique; 20 seeds and pair/order/statistical design retained',
            'remaining indices 12..159 exactly once, 19 batches (18 x 8 + 4), no pair split',
            'two diagnostics contribute zero; first retry is the original failed card'])
    (HERE/'verification.json').write_text(json.dumps(verification,ensure_ascii=False,indent=2)+'\n')
    print(json.dumps(verification,ensure_ascii=False))


if __name__=='__main__':main()
