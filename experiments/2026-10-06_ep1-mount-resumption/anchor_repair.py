"""Verify an exact equivalent complete A reference in a different output."""
from campaign_common import *
import sys
sys.path.append(str(FROZEN/'helpers'))
from ep1_verify import equal_full,diagnostic_pair
from inheritance import validate


def main():
    assert len(validate())==5
    previous=ROOT/'experiments/2026-10-06_ep1-resumption'
    original=read(previous/'campaign.json')['anchors']['1']
    parent=ROOT/'experiments/2026-10-06_ep1-retry'
    report=read(parent/'job02/recovery_report.json')
    assert report['status']=='job_complete_raw_verified' and report['kernel']=='masahirotatsuta/defence-ai126' and report['version']==1
    row=next(r for r in report['matches'] if r['variant']=='A_reference')
    run=parent/'job02/recovered/files'/report['run_id']
    carrier=run/row['directory']
    for n,h in row['files_sha256'].items():assert sha(carrier/n)==h,n
    assert equal_full(ROOT/original['path'],carrier)
    condition=read(previous/'campaign.json')['jobs'][0]['schedule'][0]['condition_spec']
    checked=diagnostic_pair(carrier,carrier,condition,ROOT/original['path'],1)
    assert checked['fixed_A_points_verified']==['changed_Blue_H4']
    assert checked['exact_nn_calls_compared']==1024
    replacement=dict(path=str(carrier.relative_to(ROOT)),source_run=report['run_id'],source_match=row['directory'],
        files_sha256=row['files_sha256'],kernel=report['kernel'],version=report['version'])
    pins=[parent/'job02/recovery_report.json',parent/'job02/recovered/inventory.json',HERE/'mount_failure.txt',
          previous/'job01/failure_report.json',previous/'job01/launch/post_once.lock',previous/'job01/recovered/inventory.json',
          previous/'campaign.json',previous/'execution.json',previous/'verification.json']
    archive=previous/'job01/recovered'
    pins.extend(archive/n[4:] for n in read(archive/'inventory.json'))
    save(HERE/'anchor_repair.json',dict(status='passed',reported_failure_source='user-provided Kaggle UI text for151',
        confirmed_failure_stage='mount defence-ai102 before notebook execution',failed_input='masahirotatsuta/defence-ai102',
        old129_same_cause='not_confirmed',original_anchor=original,replacement_anchor=replacement,
        original_full_streams_equal=True,fixed_288s_input_verified=True,new_matches_added=0,
        source_pins={str(f.relative_to(ROOT)):sha(f) for f in pins}))
    print('旧102の全基準原票と126のA_reference完全一致、288秒入力一致。新試合0。')


if __name__=='__main__':main()
