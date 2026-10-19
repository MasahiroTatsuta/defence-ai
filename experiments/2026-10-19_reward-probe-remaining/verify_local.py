"""15群の計測回帰と実285原票ゲート、残6戦の接続・欠損拒否を検査。"""
import ast
import copy
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from build import HERE,ROOT,FIRST,read,save,sha
from audit_remaining import audit_remaining

def main():
    sys.path.insert(0,str(HERE/'probe'))
    spec=importlib.util.spec_from_file_location('d0_tests',HERE/'probe/test_probe.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.ROOT=ROOT;module.HERE=HERE/'probe'
    result=unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromModule(module))
    if not result.wasSuccessful():raise ValueError('probe regressions failed')
    campaign=read(HERE/'campaign.json');job,=campaign['jobs'];plan=read(HERE/'probe/plan.json')
    previous=read(FIRST/'campaign.json')
    assert campaign['probe_files_sha256']==previous['probe_files_sha256']
    assert campaign['helpers_sha256']==previous['helpers_sha256']
    assert campaign['first_pair_receipt']['kaggle_saved_version_metadata_verified'] is True
    assert campaign['first_pair_receipt']['binding_sha256']==sha(HERE/'probe/binding.json')
    assert [c for group in job['blocks'] for c in group]==plan['cards'][2:]
    assert job['planned_matches']==6 and campaign['planned_matches']==6
    nb=read(ROOT/job['notebook'])
    assert len(nb['cells'])==4
    for cell in nb['cells']:ast.parse(cell['source'])
    assert "'--stage','remaining'" in nb['cells'][2]['source']
    assert "'--first-recovery'" in nb['cells'][2]['source']
    assert "'audit-first'" in nb['cells'][1]['source']
    assert "['native_completed_matches']==6" in nb['cells'][3]['source']
    # 実first_pair原票を残6戦へ誤って渡しても、全試合検査前に必ず拒否する。
    oldroot=Path(read(FIRST/'job01/recovery_report.json')['run_root'])/'run'
    try:audit_remaining(oldroot,HERE/'probe')
    except ValueError:pass
    else:raise ValueError('first pair was accepted as remaining six')
    with tempfile.TemporaryDirectory() as tmp:
        root=Path(tmp);state=dict(status='complete_pending_recovery_audit',stage='remaining',native_completed_matches=6,failure=None,completed_pairs=[g[0]['block_id'] for g in job['blocks']])
        (root/'binding.json').write_bytes((HERE/'probe/binding.json').read_bytes())
        save(root/'state.json',state);save(root/'inventory.json',{})
        try:audit_remaining(root,HERE/'probe')
        except ValueError:pass
        else:raise ValueError('missing six outputs accepted')
    manifest=read(HERE/'build_manifest.json')
    assert manifest['campaign_sha256']==sha(HERE/'campaign.json')
    assert manifest['notebooks_sha256'][job['notebook']]==sha(ROOT/job['notebook'])
    for n,pin in manifest['sources_sha256'].items():assert sha(HERE/n)==pin
    save(HERE/'verification.json',dict(status='passed',build_manifest_sha256=sha(HERE/'build_manifest.json'),stub_tests=result.testsRun,
        first_pair_real_reaudit=True,tested_probe_bytes_unchanged=True,remaining_connection_checked=True,missing_or_first_pair_rejected=True,native_matches=0,local_ray_started=False,performance_samples_added=0))
    print('unchanged probe / first recovered gate / remaining six connection: passed')

if __name__=='__main__':main()
