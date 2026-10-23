"""初回比較と同方策中立性の2段階、保存4セルを生成。"""
import ast
from pathlib import Path
from common import HERE,ROOT,read,save,sha


def original_cell(name):
    tree=ast.parse((ROOT/'experiments/2026-10-22_r0-detail-first/build.py').read_text())
    return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets))


FIRST=original_cell('FIRST').replace("stage='first_pair'","stage=JOB['id']").replace('fixed first normal/detail pair only','fixed Rcap performance job')+'''
for key,gate in GATES.items():
    assert gate['status']=='api_and_all_files_verified' and gate['candidate_zip_sha256']==SPEC['candidate']['zip_sha256']
    found=[p.parent for p in find_inputs('/kaggle/input','native_receipt.json') if sha(p)==gate['receipt_sha256']]
    assert len(found)==1
    prior_root=found[0];prior=read(prior_root/'native_receipt.json')
    assert prior['job_id']==gate['job_id'] and prior['verified_matches']==2
    assert sha(prior_root/'evidence_inventory.json')==prior['inventory_sha256']
    for name,pin in read(prior_root/'evidence_inventory.json').items():
        f=prior_root/name;assert f.stat().st_size==pin['bytes'] and sha(f)==pin['sha256']
    assert sha(prior_root/'run/native_checks.json')==gate['native_checks_sha256']
    if key=='comparison_initial':
        CANDIDATE=prior_root/'Rcap.zip';assert sha(CANDIDATE)==SPEC['candidate']['zip_sha256']
save(OUT/'inherited_api_gates.json',GATES)
'''
SECOND=original_cell('SECOND')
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
save(OUT/'native_receipt.json',dict(status='native_complete_pending_api_recovery',job_id=JOB['id'],verified_matches=len(JOB['cards']),verified_pairs=len(JOB['cards'])//2,performance_samples_added=0,candidate_zip_sha256=SPEC['candidate']['zip_sha256'],inventory_sha256=sha(OUT/'evidence_inventory.json'),native_checks_sha256=sha(OUT/'run/native_checks.json'),compression_sha256=sha(OUT/'run/compression_receipt.json')))
assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=JOB['output_lease_bytes']
print('OUT',datetime.now(timezone.utc).isoformat(),JOB['id'],'native complete; API recovery pending',flush=True)
'''


def notebook(spec,job,release,dest):
    imp={n:(HERE/'implementation'/n).read_text() for n in spec['implementation_files']}
    runtime=ROOT/'experiments/2026-10-21_r0-extra-rest/runtime'
    helpers={n:(runtime/n).read_text() for n in spec['helpers_sha256']}
    import hashlib
    assert all(hashlib.sha256(value.encode()).hexdigest()==spec['helpers_sha256'][name] for name,value in helpers.items())
    import base64,gzip,json
    payload=dict(SPEC=spec,JOB=job,ALLOCATION=release['allocation'],HELPER_FILES=helpers,IMPLEMENTATION_FILES=imp,GATES=release['gates'])
    raw=json.dumps(payload,ensure_ascii=False,separators=(',',':')).encode()
    packed=base64.b64encode(gzip.compress(raw,compresslevel=9,mtime=0)).decode()
    header="import base64,gzip,json\nDATA=json.loads(gzip.decompress(base64.b64decode("+repr(packed)+")))\nglobals().update(DATA)\n"
    sources=[header+FIRST,SECOND,THIRD,FOURTH]
    for source in sources:ast.parse(source,feature_version=(3,10))
    nb=dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3'),language_info=dict(name='python')),
        cells=[dict(cell_type='code',metadata={},id='cell-'+str(i),execution_count=None,outputs=[],source=s) for i,s in enumerate(sources,1)])
    save(dest/'notebook.ipynb',nb);save(dest/'spec.json',spec);save(dest/'job.json',job);save(dest/'release.json',release)


if __name__=='__main__':raise RuntimeError('use prepare.py')
