"""初回比較と同方策中立性の2段階、保存4セルを生成。"""
import ast
from pathlib import Path
from common import HERE,ROOT,read,save,sha


def original_cell(name):
    tree=ast.parse((ROOT/'experiments/2026-10-22_r0-detail-first/build.py').read_text())
    return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets))


FIRST=original_cell('FIRST').replace("stage='first_pair'","stage=JOB['id']").replace('fixed first normal/detail pair only','fixed Rcap initial pair or neutrality')+'''
if JOB['requires']:
    gate=GATES['1']
    assert gate['status']=='api_and_all_files_verified' and gate['candidate_zip_sha256']==SPEC['candidate']['zip_sha256']
    found=[p.parent for p in find_inputs('/kaggle/input','native_receipt.json') if sha(p)==gate['receipt_sha256']]
    assert len(found)==1
    PREVIOUS=found[0];prior=read(PREVIOUS/'native_receipt.json')
    assert prior['job_id']=='comparison_first' and prior['verified_matches']==2 and prior['candidate_zip_sha256']==SPEC['candidate']['zip_sha256']
    assert sha(PREVIOUS/'evidence_inventory.json')==prior['inventory_sha256']
    for name,pin in read(PREVIOUS/'evidence_inventory.json').items():
        f=PREVIOUS/name;assert f.stat().st_size==pin['bytes'] and sha(f)==pin['sha256']
    CANDIDATE=PREVIOUS/'Rcap.zip';assert sha(CANDIDATE)==SPEC['candidate']['zip_sha256']
    save(OUT/'first_api_gate.json',gate)
else:CANDIDATE=OUT/'Rcap.zip'
'''
SECOND=original_cell('SECOND')
THIRD='''assert state['status']=='ready'
try:
    run([PY,'-B',str(IMP/'run.py'),'--base',str(REPO),'--out',str(OUT/'run'),'--job',str(OUT/'job.json'),'--allocation',str(OUT/'allocation.json'),'--candidate',str(CANDIDATE)],OUT/'run.log',timeout=7800,deadline=DEADLINE,cwd=REPO,env=env)
    actual=read(OUT/'run/state.json')
    assert actual['status']=='native_complete_pending_api_recovery' and actual['native_completed_matches']==2
    assert read(OUT/'run/compression_receipt.json')['status']=='passed'
    assert read(OUT/'run/native_checks.json')['status']=='passed'
    state['status']='native_checked'
except BaseException as exc:
    state.update(status='failed',reason=type(exc).__name__+': '+str(exc));raise
finally:save(OUT/'summary.json',state)
'''
FOURTH='''assert state['status']=='native_checked'
state['status']='complete_pending_api_recovery';save(OUT/'summary.json',state)
save(OUT/'evidence_inventory.json',{str(p.relative_to(OUT)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in OUT.rglob('*') if p.is_file() and p!=OUT/'evidence_inventory.json'})
save(OUT/'native_receipt.json',dict(status='native_complete_pending_api_recovery',job_id=JOB['id'],verified_matches=2,verified_pairs=1,performance_samples_added=0,candidate_zip_sha256=SPEC['candidate']['zip_sha256'],inventory_sha256=sha(OUT/'evidence_inventory.json'),native_checks_sha256=sha(OUT/'run/native_checks.json'),compression_sha256=sha(OUT/'run/compression_receipt.json')))
assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=JOB['output_lease_bytes']
print('OUT',datetime.now(timezone.utc).isoformat(),JOB['id'],'native complete; API recovery pending',flush=True)
'''


def build():
    if (HERE/'state.json').exists():raise ValueError('preserve frozen campaign after launch')
    old=read(ROOT/'experiments/2026-10-22_r0-detail-first/campaign.json');plan=read(HERE/'implementation/plan.json');manifest=read(HERE/'implementation/build_manifest.json')
    names=('bundle_environment','bundle_files','bundle_manifest_sha256','distribution','docker_image','dataset_input','dataset_input_version','zip_name','zip_sha256','agent_files','l50_zip_name','l50_zip_sha256','l50_zip_bytes','l50_files','cpu_binding','first_recovery_gate','archived_input_proofs')
    spec={k:old[k] for k in names};design=read(ROOT/'experiments/2026-10-23_range-position-design/budget_report.json');package=read(HERE/'package.json')
    jobs=[]
    for number,(identity,size,requires) in enumerate([('comparison_first',32,[]),('neutrality',48,[1])],1):
        jobs.append(dict(job=number,id=identity,requires=requires,run_prefix='range_'+identity+'_',cards=[c for c in plan['cards'] if c['job_id']==identity],output_lease_bytes=size*1024**2,all_raw_lease_bytes=(size+2)*1024**2))
    files=list(manifest['files'])+['build_manifest.json']
    for name,pin in manifest['files'].items():assert sha(HERE/'implementation'/name)==pin
    spec.update(campaign_id='rcap_initial_20261023',jobs=jobs,authorized_job_ids=['comparison_first','neutrality'],planned_matches=4,
        source_design_manifest_sha256=sha(ROOT/'experiments/2026-10-23_range-position-design/manifest.json'),
        implementation_files={n:sha(HERE/'implementation'/n) for n in files},implementation_build_sha256=sha(HERE/'implementation/build_manifest.json'),plan_sha256=sha(HERE/'implementation/plan.json'),
        helpers_sha256=plan['inherited_helpers'],candidate=package,stage_deadline_utc=plan['stage_clock']['deadline_utc'],original_stage_started_utc=plan['stage_clock']['started_utc'],
        kernel_inputs=['masahirotatsuta/defence-ai226','masahirotatsuta/defence-ai270','masahirotatsuta/defence-ai294','masahirotatsuta/defence-ai295'],
        budget=dict(baseline_retained_bytes=design['baseline_retained_bytes'],new_zip_bytes=2*package['zip_bytes'],retry_reserved_bytes=128*1024**2,
            future_reserved_bytes=design['recommended_scenarios']['R']['performance_raw_bytes']+(66+128)*1024**2,
            remaining_diagnostic_all_raw_lease_bytes=66*1024**2,performance_future_forecast_bytes=design['recommended_scenarios']['R']['performance_raw_bytes'],final_zip_future_reserved_bytes=128*1024**2,
            cap_bytes=5*1024**3,min_free_bytes=12*1024**3),
        user_authorization='Rcap and lossless recording implementation plus initial CPU verification; four matches only; fixes/retry/full recovery; no performance520 or remaining10',
        performance_samples_added=0,auto_adopt=False,competition_submission=False,new_training_runs=0)
    save(HERE/'campaign.json',spec)
    save(HERE/'build_manifest.json',dict(campaign_sha256=sha(HERE/'campaign.json'),sources_sha256={p.name:sha(p) for p in HERE.glob('*.py')},implementation_files=spec['implementation_files']))


def notebook(spec,job,release,dest):
    imp={n:(HERE/'implementation'/n).read_text() for n in spec['implementation_files']}
    runtime=ROOT/'experiments/2026-10-21_r0-extra-rest/runtime'
    helpers={n:(runtime/n).read_text() for n in spec['helpers_sha256']}
    import hashlib
    assert all(hashlib.sha256(value.encode()).hexdigest()==spec['helpers_sha256'][name] for name,value in helpers.items())
    header=f'SPEC={spec!r}\nJOB={job!r}\nALLOCATION={release["allocation"]!r}\nHELPER_FILES={helpers!r}\nIMPLEMENTATION_FILES={imp!r}\nGATES={release["gates"]!r}\n'
    sources=[header+FIRST,SECOND,THIRD,FOURTH]
    for source in sources:ast.parse(source,feature_version=(3,10))
    nb=dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3'),language_info=dict(name='python')),
        cells=[dict(cell_type='code',metadata={},id='cell-'+str(i),execution_count=None,outputs=[],source=s) for i,s in enumerate(sources,1)])
    save(dest/'notebook.ipynb',nb);save(dest/'spec.json',spec);save(dest/'job.json',job);save(dest/'release.json',release)


if __name__=='__main__':build()
