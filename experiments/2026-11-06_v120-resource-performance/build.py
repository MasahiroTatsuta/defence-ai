"""Input531の検証済み4セルから資源/比較セルを生成。追加計測はSHA固定。"""
import ast,base64,gzip,hashlib,json
from pathlib import Path
from common import HERE,ROOT,read,save,sha
from prepare import PARENT,DESIGN

def template(name):
 tree=ast.parse((PARENT/'build.py').read_text())
 return next(ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id==name for t in n.targets))

THIRD='''assert state['status']=='ready'
try:
 for card in JOB['cards']:
  began=time.monotonic();project(card['variant']);opmodule=opponent('/kaggle/input',REPO,SOURCE,EXTENSION,card['opponent'])
  dest=OUT/'matches'/card['card_id'];dest.mkdir(parents=True);save(dest/'card.json',card)
  save(dest/'package_binding.json',dict(focal=SPEC['bindings']['weights'][card['variant']],opponent=SPEC['bindings']['opponents'][card['opponent']],opponent_module=opmodule))
  state.update(status='evaluating',active_match=card['card_id']);save(OUT/'summary.json',state)
  e=dict(env,PYTHONHASHSEED=str(card['seed']))
  official=run([PY,'-B',str(HELPERS/'stage_worker.py'),str(dest),'--myagent-module-path','SubmissionAgent','--opponent-module-path',opmodule,'--color',card['color'],'--num-validation','1','--make-log','0','--time-out','3.0','--memory-limit','7.5','--result-dir',str(dest)],dest/'match.log',timeout=1800,deadline=DEADLINE,cwd=REPO,env=e)
  check=run([PY,'-B',str(HELPERS/'check_result.py'),str(dest),str(dest/'card.json'),str(dest/'check.json')],dest/'check.log',timeout=120,deadline=DEADLINE,cwd=REPO,env=e)
  replay=run([PY,'-B',str(HELPERS/'stage_replay.py'),str(dest/'calls.jsonl.gz'),str(dest/'replay.json')],dest/'replay.log',timeout=JOB['replay_seconds_each'],deadline=DEADLINE,cwd=REPO,env=e)
  save(dest/'timing.json',dict(official_process_seconds=official,check_seconds=check,replay_process_seconds=replay,all_case_seconds=time.monotonic()-began))
  assert sum(p.stat().st_size for p in dest.rglob('*') if p.is_file())<=4*1024**2
  state['completed'].append(read(dest/'check.json'));save(OUT/'summary.json',state)
 state['status']='native_checked'
except BaseException as exc:
 state.update(status='failed',error_type=type(exc).__name__);raise
finally:save(OUT/'summary.json',state)
'''

def notebook(job,dest,clock):
 source=read(PARENT/'source_manifest.json');spec=dict(source['spec']);spec['kernel_inputs']=spec['kernel_inputs']+['masahirotatsuta/defence-ai531']
 extension=read(HERE/'extension_spec.json');files={p.name:p.read_text() for p in (HERE/'helpers').glob('*.py')}
 assert not set('helpers/'+n for n in files)&set(source['members_sha256'])
 spec.update(extension_sha256={n:hashlib.sha256(s.encode()).hexdigest() for n,s in files.items()},extension_spec_sha256=sha(HERE/'extension_spec.json'),cards_sha256=sha(DESIGN/'cards.json'))
 first=template('FIRST').replace("'v120n_'","'v120p_'")
 first=first.replace("DEADLINE=min(STARTED+JOB['session_seconds']-60,","DEADLINE=min(STARTED+JOB['normal_execution_seconds']-30,STARTED+JOB['session_seconds']-60,")
 anchor="assert SPEC==SOURCE['spec']"
 addition="""
for n,s in EXTENSION_FILES.items():
 assert Path(n).name==n and not (HELPERS/n).exists()
 (HELPERS/n).write_text(s);assert sha(HELPERS/n)==EXTENSION_SHA[n]
from projection import opponent
save(OUT/'extension_binding.json',dict(spec=EXTENSION,files_sha256=EXTENSION_SHA))
"""
 first=first.replace(anchor,anchor+addition)
 start=first.index("op=SPEC['bindings']['opponents']['B26'];")
 end=first.index("state['status']='inputs_checked'",start)
 first=first[:start]+first[end:]
 second=template('SECOND')
 fourth=template('FOURTH').replace("state['status']='complete_pending_api_recovery'","official_sum=sum(read(OUT/'matches'/c['card_id']/'timing.json')['official_process_seconds'] for c in JOB['cards'])\nassert time.monotonic()-STARTED-official_sum<=JOB['nonmatch_seconds']\nsave(OUT/'job_timing.json',dict(notebook_wall_seconds=time.monotonic()-STARTED))\nstate['status']='complete_pending_api_recovery'")
 payload=dict(SOURCE=source,JOB=job,CLOCK=clock,EXTENSION=extension,EXTENSION_FILES=files,EXTENSION_SHA=spec['extension_sha256'])
 packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
 cells=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+first,second,THIRD,fourth]
 for c in cells:ast.parse(c,feature_version=(3,10))
 dest.mkdir(parents=True,exist_ok=False);save(dest/'spec.json',spec);save(dest/'job.json',job)
 save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),cells=[dict(cell_type='code',metadata={},id='v120p-'+str(i),execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
 return spec
