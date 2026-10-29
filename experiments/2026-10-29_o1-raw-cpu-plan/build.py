"""事前固定された三方式カードをCPU/offlineの保存4セルに接続。"""
import ast,base64,gzip,json
from pathlib import Path
from common import HERE,ROOT,read,save,sha

def original(name):
    tree=ast.parse((ROOT/'experiments/2026-10-22_r0-detail-first/build.py').read_text())
    return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets))
FIRST=original('FIRST').replace("stage='first_pair'","stage=JOB['id']").replace('fixed first normal/detail pair only','fixed O1_raw three-arm CPU job')+'''
sys.path.insert(0,str(IMP))
from range_package import prepare
proof=prepare(REPO,OUT,read(IMP/'plan.json'),read(IMP/'binding.json'))
save(OUT/'candidate_package_proof.json',proof)
CANDIDATE=REPO/'O1_raw.zip'
save(OUT/'inherited_api_gates.json',GATES)
'''
SECOND=original('SECOND')
THIRD='''assert state['status']=='ready'
try:
    run([PY,'-B',str(IMP/'run.py'),'--base',str(REPO),'--out',str(OUT/'run'),'--job',str(OUT/'job.json'),'--allocation',str(OUT/'allocation.json'),'--candidate',str(CANDIDATE)],OUT/'run.log',timeout=len(JOB['cards'])*1800+900,deadline=DEADLINE,cwd=REPO,env=env)
    actual=read(OUT/'run/state.json')
    assert actual['status']=='native_complete_pending_api_recovery' and actual['native_completed_matches']==len(JOB['cards'])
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
save(OUT/'native_receipt.json',dict(status='native_complete_pending_api_recovery',job_id=JOB['id'],verified_matches=len(JOB['cards']),verified_pairs=len(JOB['cards'])//3,performance_samples_added=0,candidate_zip_sha256=SPEC['candidate']['zip_sha256'],inventory_sha256=sha(OUT/'evidence_inventory.json'),native_checks_sha256=sha(OUT/'run/native_checks.json'),compression_sha256=sha(OUT/'run/compression_receipt.json')))
assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=JOB['output_lease_bytes']
print('OUT',datetime.now(timezone.utc).isoformat(),JOB['id'],'native complete; API recovery pending',flush=True)
'''

def notebook(spec,job,release,dest):
    imp={n:(HERE/'implementation'/n).read_text() for n in spec['implementation_files']}
    runtime=ROOT/'experiments/2026-10-21_r0-extra-rest/runtime'
    helpers={n:(runtime/n).read_text() for n in spec['helpers_sha256']}
    import hashlib
    assert all(hashlib.sha256(v.encode()).hexdigest()==spec['helpers_sha256'][k] for k,v in helpers.items())
    # Full phase cards live in plan.json; the service spec need not repeat all jobs.
    spec={k:v for k,v in spec.items() if k not in ('jobs','authorized_job_ids')}
    payload=dict(SPEC=spec,JOB=job,ALLOCATION=release['allocation'],HELPER_FILES=helpers,IMPLEMENTATION_FILES=imp,GATES=release['gates'])
    packed=base64.b64encode(gzip.compress(json.dumps(payload,ensure_ascii=False).encode(),compresslevel=9,mtime=0)).decode()
    sources=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+FIRST,SECOND,THIRD,FOURTH]
    for s in sources:ast.parse(s,feature_version=(3,10))
    save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',metadata={},id='o1-'+str(i),execution_count=None,outputs=[],source=s) for i,s in enumerate(sources)]))
    save(dest/'spec.json',spec);save(dest/'job.json',job);save(dest/'release.json',release)
