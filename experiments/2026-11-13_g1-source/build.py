"""新G1 extension Sourceを4セルCPU contractへ固定する。モデルは固定Inputから接続。"""
import ast,base64,gzip,hashlib,json,zipfile
from pathlib import Path
from common import HERE,ROOT,read,save,sha
PARENT=ROOT/'experiments/2026-11-06_v120-native-source'


def template(name):
 t=ast.parse((PARENT/'build.py').read_text())
 return next(ast.literal_eval(n.value) for n in t.body if isinstance(n,ast.Assign) and any(isinstance(x,ast.Name) and x.id==name for x in n.targets))


def freeze():
 assert read(HERE/'local_checks.json')['status']=='passed'
 assert read(HERE/'seed_binding.json')['status']=='audited_reserved'
 assert read(HERE/'seed_prePOST_closure.json')['status']=='passed'
 base=read(PARENT/'source_manifest.json');assert sha(PARENT/'v120_native_source.zip')==base['source_sha256']
 candidate=read(HERE/'candidate_manifest.json');assert sha(HERE/'G1_candidate.zip')==candidate['sha256']
 data={}
 with zipfile.ZipFile(HERE/'G1_candidate.zip') as z:
  for n in ('R8ContestPyAgentSample01.py','g1_reference.py','g1_adapter.py'):data['agent/'+n]=z.read(n)
 for n in ('g1_contract.py','d1_replay.py','stage_io.py','measurement_context.py'):data['helpers/'+n]=(HERE/'helpers'/n).read_bytes()
 data['helpers/replay_fixture.jsonl.xz']=(HERE/'replay_fixture.jsonl.xz').read_bytes()
 inner=dict(candidate=candidate,fixture=read(HERE/'fixture_manifest.json'),seed_binding_sha256=sha(HERE/'seed_binding.json'),
            protocol_sha256=sha(HERE/'protocol.json'),design_sha256=sha(ROOT/'experiments/2026-11-13_mission-switch-design/design.md'))
 data['g1_spec.json']=(json.dumps(inner,indent=2)+'\n').encode()
 target=HERE/'g1_source.zip';assert not target.exists()
 with zipfile.ZipFile(target,'x',compression=zipfile.ZIP_DEFLATED) as z:
  for n,b in sorted(data.items()):
   zi=zipfile.ZipInfo(n,date_time=(2026,11,13,0,0,0));zi.compress_type=zipfile.ZIP_DEFLATED;z.writestr(zi,b)
 save(HERE/'source_manifest.json',dict(status='frozen_pending_CPU_contract',sha256=sha(target),bytes=target.stat().st_size,members={n:hashlib.sha256(b).hexdigest() for n,b in data.items()},base=base,spec=inner))
 save(HERE/'plan.json',dict(jobs=[dict(id='source',phase='source',requires=[],cards=[],session_seconds=3600,all_raw_cap_bytes=16*1024**2,output_cap_bytes=12*1024**2)],
    native_and_resource_jobs_prepared_but_unreleased=True,performance_samples_added=0))


def notebook(job,dest):
 source=read(HERE/'source_manifest.json');base=source['base'];spec=dict(base['spec']);spec['kernel_inputs']=spec['kernel_inputs']+['masahirotatsuta/defence-ai531']
 first=template('FIRST').replace("'v120n_'","'g1s_'").replace("project(JOB['cards'][0]['variant'])","project('R0')")
 blob=base64.b64encode((HERE/'g1_source.zip').read_bytes()).decode()
 addition="""
new_source=base64.b64decode(G1_B64);assert hashlib.sha256(new_source).hexdigest()==G1['sha256']
from io import BytesIO
with zipfile.ZipFile(BytesIO(new_source)) as z:
 assert len(z.namelist())==len(G1['members']) and set(z.namelist())==set(G1['members'])
 for n,h in G1['members'].items():
  assert not Path(n).is_absolute() and '..' not in Path(n).parts
  b=z.read(n);assert hashlib.sha256(b).hexdigest()==h
  dest=REPO/n;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b)
for n in ('R8ContestPyAgentSample01.py','g1_reference.py','g1_adapter.py'):shutil.copy2(REPO/'agent'/n,REPO/'SubmissionAgent'/n)
save(OUT/'g1_source_binding.json',G1)
contract_spec=dict(G1['spec'],source_sha256=G1['sha256']);save(REPO/'contract_spec.json',contract_spec)
"""
 # The fixed B26 source must be copied from R0 before applying G1 to focal Agent.
 first=first.replace("state['status']='inputs_checked'",addition+"\nstate['status']='inputs_checked'")
 payload=dict(JOB=job,CLOCK=read(HERE/'clock.json'),SOURCE=base,G1=source,G1_B64=blob)
 packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
 third="""assert state['status']=='ready'
run([PY,'-B',str(HELPERS/'g1_contract.py'),str(REPO/'contract_spec.json'),str(OUT/'contract'),str(HELPERS/'replay_fixture.jsonl.xz')],OUT/'contract.log',timeout=600,deadline=DEADLINE,cwd=REPO,env=env)
proof=read(OUT/'contract/contract.json');assert proof['status']=='passed' and proof['candidate_SHA256']==G1['spec']['candidate']['sha256']
state['status']='contract_checked';save(OUT/'summary.json',state)
"""
 fourth="""assert state['status']=='contract_checked'
(OUT/'g1_source.zip').write_bytes(new_source)
save(OUT/'g1_source_manifest.json',G1)
save(OUT/'job_timing.json',dict(notebook_wall_seconds=time.monotonic()-STARTED))
state['status']='complete_pending_api_recovery';save(OUT/'summary.json',state)
save(OUT/'evidence_inventory.json',{str(p.relative_to(OUT)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in OUT.rglob('*') if p.is_file() and p.name!='evidence_inventory.json'})
assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file())<=JOB['output_cap_bytes']
print('OUT G1 Source CPU contract complete; all API recovery and independent host audit pending',flush=True)
"""
 cells=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+first,template('SECOND'),third,fourth]
 for c in cells:ast.parse(c,feature_version=(3,10))
 dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);save(dest/'spec.json',spec);save(dest/'job.json',job)
 save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',id='g1-'+str(i),metadata={},execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
 return spec

if __name__=='__main__':freeze()
