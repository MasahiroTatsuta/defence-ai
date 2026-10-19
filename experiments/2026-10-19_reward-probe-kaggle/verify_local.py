"""接続前の軽量回帰とNotebook・封印の検査。nativeは実行しない。"""
import ast
import importlib.util
import sys
import unittest
from build import HERE, ROOT, read, save, sha

def main():
    sys.path.insert(0,str(HERE/'probe'))
    spec=importlib.util.spec_from_file_location('d0_tests',ROOT/'experiments/2026-10-19_reward-probe/test_probe.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    module.ROOT=ROOT;module.HERE=HERE/'probe'
    result=unittest.TextTestRunner(verbosity=1).run(unittest.defaultTestLoader.loadTestsFromModule(module))
    if not result.wasSuccessful():raise RuntimeError('probe regression failed')
    campaign=read(HERE/'campaign.json');job,=campaign['jobs']
    notebook=read(ROOT/job['notebook'])
    for cell in notebook['cells']:ast.parse(cell['source'])
    assert len(notebook['cells'])==4 and job['planned_matches']==2 and job['requires']==[]
    assert "'--stage','first_pair'" in notebook['cells'][2]['source']
    assert campaign['seeds']==[26110100] and campaign['performance_samples_added']==0
    assert len(campaign['reward_module_sha256'])==9
    manifest=read(HERE/'build_manifest.json')
    assert manifest['campaign_sha256']==sha(HERE/'campaign.json')
    assert manifest['notebooks_sha256'][job['notebook']]==sha(ROOT/job['notebook'])
    for name,pin in manifest['sources_sha256'].items():assert sha(HERE/name)==pin
    save(HERE/'verification.json',dict(status='passed',build_manifest_sha256=sha(HERE/'build_manifest.json'),
        stub_tests=result.testsRun,native_matches=0,local_ray_started=False,first_pair_only=True))

if __name__=='__main__':main()
