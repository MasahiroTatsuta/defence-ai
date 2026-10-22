"""実行前の接続回帰。native/ML/API送信なし。"""
import ast,copy,hashlib,importlib.util,tempfile
from datetime import datetime,timezone
from pathlib import Path
from common import HERE,ROOT,read,save,sha
import build
import launch


def main():
    spec=read(HERE/'campaign.json');manifest=read(HERE/'build_manifest.json')
    plan=read(HERE/'implementation/plan.json')
    assert len(spec['jobs'])==1 and spec['planned_matches']==2
    assert [(c['opponent'],c['color'],c['seed'],c['measurement']) for c in plan['cards'][:2]]==[('H4','Red',26110146,'baseline'),('H4','Red',26110146,'detail')]
    assert spec['detail_plan_sha256']==sha(HERE/'implementation/plan.json')
    for n,h in spec['implementation_files'].items():assert sha(HERE/'implementation'/n)==h
    for p in list(HERE.glob('*.py'))+list((HERE/'implementation').glob('*.py'))+list((HERE/'implementation/build/runtime').glob('*.py')):ast.parse(p.read_text(),feature_version=(3,10))
    state=dict(jobs={'first_pair':dict(attempts=[])})
    r=launch.resource(spec,state);assert r['fits'] and r['total_reserved_bytes']<5*1024**3
    bad=copy.deepcopy(state);bad['jobs']['first_pair']['attempts']=['missing'+str(i) for i in range(10)]
    assert not launch.resource(spec,bad)['fits']
    allocation=dict(status='reserved',stage='first_pair',plan_sha256=spec['detail_plan_sha256'],build_manifest_sha256=spec['detail_build_sha256'],retained_bytes=spec['budget']['baseline_retained_bytes'],stage_all_raw_lease_bytes=257*1024**2,other_active_reservations_bytes=769*1024**2,retry_reserved_bytes=257*1024**2,deadline_utc=spec['stage_deadline_utc'])
    allocation['total_reserved_bytes']=sum(allocation[k] for k in ('retained_bytes','stage_all_raw_lease_bytes','other_active_reservations_bytes','retry_reserved_bytes'))
    module_spec=importlib.util.spec_from_file_location('detail_contract',HERE/'implementation/contract.py');contract=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(contract)
    assert contract.validate_allocation(allocation,'first_pair',plan,root=HERE/'implementation')>3900
    meta=dict(currentVersionNumber=1,isPrivate=True,enableGpu=False,enableTpu=False,enableInternet=False,dockerImage=spec['docker_image'],datasetDataSources=[spec['dataset_input']],kernelDataSources=spec['kernel_inputs'],language='python',kernelType='notebook')
    launch.metadata_matches(meta,spec,{})
    for k,v in [('enableGpu',True),('enableInternet',True),('currentVersionNumber',2)]:
        try:launch.metadata_matches(dict(meta,**{k:v}),spec,{})
        except AssertionError:pass
        else:raise AssertionError('wrong metadata accepted')
    with tempfile.TemporaryDirectory() as tmp:
        d=Path(tmp);build.notebook(spec,spec['jobs'][0],dict(allocation=allocation),d)
        nb=read(d/'notebook.ipynb');assert len(nb['cells'])==4
        from recover import codes
        assert len(codes(nb))==4
        assert "'--stage','first_pair'" in nb['cells'][2]['source']
        tree=ast.parse(nb['cells'][0]['source']);bindings={n.targets[0].id:ast.literal_eval(n.value) for n in tree.body[:5]}
        assert {n:hashlib.sha256(v.encode()).hexdigest() for n,v in bindings['IMPLEMENTATION_FILES'].items()}==spec['implementation_files']
        assert {n:hashlib.sha256(v.encode()).hexdigest() for n,v in bindings['HELPER_FILES'].items()}==spec['helpers_sha256']
        import campaign
        previous=campaign.HERE
        try:
            campaign.HERE=d
            (d/'runs/001_first_pair_a01').mkdir(parents=True)
            assert campaign.next_attempt_name(spec['jobs'][0],dict(attempts=[]))=='runs/001_first_pair_a02'
            assert (d/'runs/001_first_pair_a01').is_dir()
        finally:campaign.HERE=previous
    import sys
    assert not any(m.split('.')[0] in ('torch','numpy','ray','ASRCAISim1') for m in sys.modules)
    save(HERE/'verification.json',dict(status='passed',checks=9,build_manifest_sha256=sha(HERE/'build_manifest.json'),first_matches=2,remaining_matches_authorized=False,native_matches=0,local_ml_imports=0,api_posts=0,reservation=r))
    print('9 connection checks passed; first pair only; no local ML/native/POST')


if __name__=='__main__':main()
