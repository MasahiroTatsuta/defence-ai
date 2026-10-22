"""固定された初回2戦だけをCPU/offlineの保存4セルへ接続。"""
import ast
from datetime import datetime, timezone, timedelta
from pathlib import Path
from common import HERE, ROOT, read, save, sha

FIRST = '''import hashlib,json,os,shutil,sys,time,uuid
from pathlib import Path
from datetime import datetime,timezone
STARTED=time.monotonic()
DEADLINE=STARTED+(datetime.fromisoformat(SPEC['stage_deadline_utc'])-datetime.now(timezone.utc)).total_seconds()
OUT=Path('/kaggle/working')/(JOB['run_prefix']+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')+'_'+uuid.uuid4().hex[:6])
OUT.mkdir(); HELPERS=OUT/'helpers'; HELPERS.mkdir(); IMP=OUT/'implementation'
for name,content in HELPER_FILES.items():
    (HELPERS/name).write_text(content)
    assert hashlib.sha256((HELPERS/name).read_bytes()).hexdigest()==SPEC['helpers_sha256'][name]
for name,content in IMPLEMENTATION_FILES.items():
    p=IMP/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(content)
    assert hashlib.sha256(p.read_bytes()).hexdigest()==SPEC['implementation_files'][name]
sys.path.insert(0,str(HELPERS))
from evidence import read,save,sha
from artifacts import VENV,find_inputs,probe_offline,extract_zip
from distribution import select_distribution
from runtime import run
from c0_reference import install as install_c0
save(OUT/'campaign.json',SPEC);save(OUT/'job.json',JOB);save(OUT/'allocation.json',ALLOCATION)
state=dict(status='preparing',stage='first_pair',performance_samples_added=0)
save(OUT/'summary.json',state)
assert not VENV.exists() and shutil.disk_usage(OUT).free>=12*1024**3
network=probe_offline()
bundles=[p.parent for p in find_inputs('/kaggle/input','bundle_manifest.json') if sha(p)==SPEC['bundle_manifest_sha256']]
assert len(bundles)==1
BUNDLE=bundles[0]
for name,pin in SPEC['bundle_files'].items():assert sha(BUNDLE/name)==pin,name
DIST=select_distribution('/kaggle/input',SPEC['distribution'])
shutil.copy2(BUNDLE/'bundle_manifest.json',OUT/'input_bundle_manifest.json')
save(OUT/'distribution_manifest.json',SPEC['distribution'])
REPO=Path('/tmp')/('mission_eval_'+OUT.name);REPO.mkdir()
for name in SPEC['bundle_files']:
    if name.startswith('payload/eval/'):
        p=REPO/name.removeprefix('payload/eval/');p.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(BUNDLE/name,p)
extract_zip(BUNDLE/SPEC['zip_name'],REPO/'SubmissionAgent',SPEC['agent_files'],SPEC['zip_sha256'])
reference=install_c0('/kaggle/input',REPO/'FinalL50',SPEC)
save(OUT/'c0_reference.json',reference)
save(OUT/'inputs_checked.json',dict(network_check=network,bundle_manifest_sha256=sha(BUNDLE/'bundle_manifest.json'),distribution=str(DIST)))
state['status']='inputs_checked';save(OUT/'summary.json',state)
print('OUT',datetime.now(timezone.utc).isoformat(),OUT,'fixed first normal/detail pair only',flush=True)
'''
SECOND = '''assert state['status']=='inputs_checked'
run([sys.executable,str(HELPERS/'restore_runtime.py'),str(BUNDLE/'runtime.tar.gz'),str(OUT/'input_bundle_manifest.json')],OUT/'restore_runtime.log',timeout=2700,deadline=DEADLINE)
PY=str(VENV/'bin/python')
env=dict(os.environ,MPLBACKEND='Agg',CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1',PYTHONPATH=os.pathsep.join([str(REPO),str(HELPERS)]),PIP_NO_INDEX='1',PIP_DISABLE_PIP_VERSION_CHECK='1')
env.pop('PIP_CONSTRAINT',None);env.pop('PIP_REQUIREMENT',None)
run([PY,str(HELPERS/'check_runtime.py'),str(OUT/'environment.json'),str(OUT/'distribution_manifest.json'),str(DIST)],OUT/'environment.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=env)
assert read(OUT/'environment.json')==SPEC['bundle_environment']
state['status']='ready';save(OUT/'summary.json',state)
print('OUT',datetime.now(timezone.utc).isoformat(),'CPU/offline environment verified',flush=True)
'''
THIRD = '''assert state['status']=='ready'
try:
    run([PY,'-B',str(IMP/'run.py'),'--base-repo',str(REPO),'--out',str(OUT/'run'),'--stage','first_pair','--allocation',str(OUT/'allocation.json')],OUT/'run.log',timeout=7800,deadline=DEADLINE,cwd=REPO,env=env)
    assert read(OUT/'run/state.json')['status']=='complete_pending_api_recovery'
    assert read(OUT/'run/state.json')['native_completed_matches']==2
    state['status']='native_checked'
except BaseException as exc:
    state.update(status='failed',reason=type(exc).__name__+': '+str(exc));raise
finally:save(OUT/'summary.json',state)
'''
FOURTH = '''assert state['status']=='native_checked'
state['status']='complete_pending_api_recovery';save(OUT/'summary.json',state)
save(OUT/'evidence_inventory.json',{str(p.relative_to(OUT)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in OUT.rglob('*') if p.is_file() and p!=OUT/'evidence_inventory.json'})
save(OUT/'native_receipt.json',dict(status='native_complete_pending_api_recovery',verified_matches=2,verified_pairs=1,performance_samples_added=0,inventory_sha256=sha(OUT/'evidence_inventory.json')))
assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=JOB['output_lease_bytes']
print('OUT',datetime.now(timezone.utc).isoformat(),'first pair native complete; API all-raw audit pending',flush=True)
'''


def build():
    if (HERE/'state.json').exists():raise ValueError('already allocated; preserve frozen sources')
    old=read(ROOT/'experiments/2026-10-21_r0-extra-rest/campaign.json')
    detail=HERE/'implementation';plan=read(detail/'plan.json');manifest=read(detail/'build_manifest.json')
    files=list(manifest['files'])+['build_manifest.json']
    for name,digest in manifest['files'].items():assert sha(detail/name)==digest,name
    names=('bundle_environment','bundle_files','bundle_manifest_sha256','distribution','docker_image','dataset_input','dataset_input_version','zip_name','zip_sha256','agent_files','l50_zip_name','l50_zip_sha256','l50_zip_bytes','l50_files','cpu_binding','first_recovery_gate','archived_input_proofs')
    spec={k:old[k] for k in names}
    job=dict(id='first_pair',job=1,requires=[],run_prefix='r0_mission_first_',output_lease_bytes=256*1024**2,all_raw_lease_bytes=257*1024**2)
    spec.update(campaign_id='r0_mission_first_20261022',jobs=[job],authorized_job_ids=['first_pair'],planned_matches=2,
        kernel_inputs=['masahirotatsuta/defence-ai226','masahirotatsuta/defence-ai294','masahirotatsuta/defence-ai295'],
        stage_deadline_utc=(datetime.now(timezone.utc)+timedelta(hours=4)).isoformat(),
        original_stage_started_utc=datetime.now(timezone.utc).isoformat(),
        helpers_sha256=plan['inherited_helpers'],implementation_files={n:sha(detail/n) for n in files},
        detail_plan_sha256=sha(detail/'plan.json'),detail_build_sha256=sha(detail/'build_manifest.json'),
        budget=dict(baseline_retained_bytes=plan['baseline_retained_bytes'],new_zip_bytes=0,
                    retry_reserved_bytes=257*1024**2,future_remaining_reserved_bytes=769*1024**2,
                    cap_bytes=5*1024**3,min_free_bytes=12*1024**3),
        performance_samples_added=0,auto_adopt=False,submitted=False,user_authorization='first normal/detail pair only; full recovery and fixes/reupload under unchanged conditions')
    save(HERE/'campaign.json',spec)
    save(HERE/'build_manifest.json',dict(campaign_sha256=sha(HERE/'campaign.json'),sources_sha256={p.name:sha(p) for p in HERE.glob('*.py')},implementation_files=spec['implementation_files']))


def notebook(spec,job,release,dest):
    imp={n:(HERE/'implementation'/n).read_text() for n in spec['implementation_files']}
    helpers={n:(HERE/'implementation/build/runtime'/n).read_text() for n in spec['helpers_sha256']}
    # 環境復元は元workerも含め元42helperそのものを使う。対戦は別の固定実装を使う。
    original=ROOT/'experiments/2026-10-21_r0-extra-rest/runtime/pool_worker.py'
    helpers['pool_worker.py']=original.read_text()
    for n,s in helpers.items():
        import hashlib
        assert hashlib.sha256(s.encode()).hexdigest()==spec['helpers_sha256'][n]
    header=f'SPEC={spec!r}\nJOB={job!r}\nALLOCATION={release["allocation"]!r}\nHELPER_FILES={helpers!r}\nIMPLEMENTATION_FILES={imp!r}\n'
    sources=[header+FIRST,SECOND,THIRD,FOURTH]
    for s in sources:ast.parse(s)
    nb=dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3'),language_info=dict(name='python')),cells=[dict(cell_type='code',metadata={},id=f'cell-{i}',execution_count=None,outputs=[],source=s) for i,s in enumerate(sources,1)])
    save(dest/'notebook.ipynb',nb);save(dest/'spec.json',spec);save(dest/'job.json',job);save(dest/'release.json',release)


if __name__=='__main__':build()
