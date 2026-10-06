"""Real 124 output and stochastic stub exercise the corrected complete checker."""
import ast
import copy
import inspect
from pathlib import Path
import sys
import uuid
from campaign_common import ROOT,HERE,FROZEN,read,sha,save
sys.path.append(str(FROZEN/'helpers'))
from ep1_verify import check_match, equal_full, diagnostic_pair, performance_pair
from check_result import check_result
from reference_checks import reference_structure,track_structure


def main():
    old=ROOT/'experiments/2026-10-06_ep1-execution'
    proof=read(ROOT/'experiments/2026-10-06_ep1-recovery/verification.json')
    assert proof['status']=='failed_notebook_raw_recovered_and_completed_A_independently_verified'
    for n,h in proof['files_sha256'].items():assert sha(ROOT/n)==h,n
    campaign=read(old/'campaign.json')
    run=old/'job01/recovered/files/cpu_ep1_j01_20261006T022223Z_434b1c'
    dest=run/'matches/00_26100510_Red_H4_A_reference'
    row=dict(check_result(dest,'Red'),**campaign['jobs'][0]['schedule'][0])
    checked=check_match(dest,row)
    nn=checked['nn'];assert nn['checked_forward_calls']==nn['forward_RNG_equal_calls']==nn['post_sampling_RNG_changed_calls']==1548
    assert nn['within_step_RNG_links_verified']==1161 and nn['deploy_RNG_links_verified']==1548
    anchor=ROOT/campaign['anchors']['0']['path'];assert equal_full(dest,anchor)
    condition=campaign['jobs'][0]['schedule'][0]['condition_spec']
    diagnostic=diagnostic_pair(dest,dest,condition,anchor,1)
    unchanged_pair=performance_pair(dest,dest)
    assert diagnostic['exact_nn_calls_compared']==1548 and diagnostic['fixed_A_points_verified']==['changed_Red_H4']
    assert unchanged_pair['exact_physical_frames_compared']==388 and unchanged_pair['full_match_equal_if_unchanged']
    assert read(run/'summary.json')['status']=='failed' and read(old/'job01/recovered/status.json')['status']=='error'
    assert not list(old.glob('job*/recovery_report.json'))
    # The two existing function bodies, including their UUID validator, are
    # reused from a provenance-pinned checker; do not invent a looser scheme.
    prior=ROOT/'experiments/2026-10-05_tf2-feedback-channel-retry'
    p=read(prior/'campaign.json')
    for filename in ('shared_verify.py','shared_core.py'):assert sha(prior/filename)==p['extra_helper_sha256'][filename]
    module=ast.parse((prior/'shared_verify.py').read_text())
    for fn in ('reference_structure','track_structure'):
        expected=ast.dump(next(n for n in module.body if isinstance(n,ast.FunctionDef) and n.name==fn),include_attributes=False)
        actual=ast.dump(ast.parse(inspect.getsource(globals()[fn])).body[0],include_attributes=False)
        assert expected==actual
    table=read(dest/'coordinate_ids.json');renamed=copy.deepcopy(table)
    reuuid=lambda s:str(uuid.uuid5(uuid.NAMESPACE_OID,'EP1-checker-fixture:'+s))
    renamed['managers']={reuuid(k):v for k,v in table['managers'].items()}
    for c in renamed['coordinates']:c['manager']=reuuid(c['manager']);c['entity']=reuuid(c['entity'])
    assert table!=renamed and reference_structure(table)==reference_structure(renamed)
    tracks=read(dest/'track_ids.json');renamed_tracks={(k if v=='NO_TARGET' else reuuid(k)):v for k,v in tracks.items()}
    assert tracks!=renamed_tracks and track_structure(tracks)==track_structure(renamed_tracks)
    rejected=[]
    for label in ('coordinate_label','shared_entity','manager_relationship','track_alias','track_label'):
        t=copy.deepcopy(table);r=copy.deepcopy(tracks)
        if label=='coordinate_label':t['coordinates'][0]['label']='CRS_BAD'
        elif label=='shared_entity':t['coordinates'][1]['entity']=t['coordinates'][0]['entity']
        elif label=='manager_relationship':t['coordinates'][0]['manager']=str(uuid.uuid4())
        elif label=='track_alias':r['aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa']=next(v for v in r.values() if v!='NO_TARGET')
        else:r[next(k for k,v in r.items() if v!='NO_TARGET')]='wrong-asset-label'
        try:
            assert reference_structure(t)==reference_structure(table)
            assert track_structure(r)==track_structure(tracks)
        except AssertionError:rejected.append(label)
        else:raise AssertionError('broken UUID relationship accepted: '+label)
    from capture_fixture import run as stub
    stub_result=stub();assert stub_result['post_sampling_RNG_changes']==6 and len(stub_result['corruptions_rejected'])==6
    immutable=['selection_probe.py','ep1_runtime.py','nn_tree.py','nn_capture.py','ep1_validate.py','logits_check.py',
               'run_batch.py','controller.py','remote.py','verify_campaign.py','start_watcher.py']
    for name in immutable:assert sha(HERE/name)==sha(old/name),name
    save(HERE/'checker_regression.json',dict(status='passed',real_completed_reference_NN_calls=1548,
        real_post_sampling_RNG_changes=1548,real_forward_RNG_equal_calls=1548,
        full_old_A_original_streams_equal=True,raw_UUID_rename_accepted=True,reference_corruptions_rejected=rejected,
        stochastic_full_check_nn_stub=stub_result,unchanged_execution_files={n:sha(HERE/n) for n in immutable},
        complete_diagnostic_checker_fixture=diagnostic,unchanged_pair_checker_fixture=unchanged_pair,
        original_failed_status_and_error_preserved=True,old_completed_A_not_used_as_new_same_CPU_pair=True,
        new_matches_started=0,local_ASRC_Ray_torch_pickle_executed=False,
        source_proof_sha256=sha(ROOT/'experiments/2026-10-06_ep1-recovery/verification.json'),
        checker_sha256=sha(HERE/'ep1_verify.py'),reference_checker_sha256=sha(HERE/'reference_checks.py'),
        regression_source_sha256=sha(HERE/'checker_regression.py')))
    print('実原票1548 NN＋確率的行動stub6推論、乱数6種/UUID5種の異常拒否、旧A全記録一致に合格')


if __name__=='__main__':main()
