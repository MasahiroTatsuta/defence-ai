"""CPU comparisons from qualified Source531 and one frozen trained339 candidate."""
import ast,base64,gzip,hashlib,json
from pathlib import Path
from common import HERE,ROOT,read,save,sha
from build_bootstrap import template,PARENT
from build_native import PERF

PROJECT='''
shutil.copytree(REPO/'SubmissionAgent',REPO/'BaseR0')
hits=[p for p in find_inputs('/kaggle/input','SwitchResidual_zero.zip') if sha(p)==CANDIDATE['initial_zero_manifest']['zip_sha256']];assert len(hits)==1
zero=CANDIDATE['initial_zero_manifest'];extract_zip(hits[0],REPO/'BaseTrained',zero['members_sha256'],zero['zip_sha256'])
hits=[p for p in find_inputs('/kaggle/input',TRAINED_WEIGHT_NAME) if sha(p)==CANDIDATE['model_sha256']];assert len(hits)==1
shutil.copy2(hits[0],REPO/'BaseTrained/model.pth');(REPO/'BaseTrained/checkpoint.json').write_text(CANDIDATE['checkpoint_bytes'])
(REPO/'BaseTrained/model_config.json').write_text(CANDIDATE['model_config_bytes'])
assert {p.name:sha(p) for p in (REPO/'BaseTrained').iterdir() if p.is_file()}==CANDIDATE['members_sha256']
if JOB['phase']=='selected_ZIP':
 from canonical_package import make
 selected=SELECTION['selected']
 if selected=='SwitchResidual':
  data=make({p.name:p.read_bytes() for p in (REPO/'BaseTrained').iterdir() if p.is_file()});assert hashlib.sha256(data).hexdigest()==CANDIDATE['zip_sha256']
  actual=REPO/'selected_actual.zip';actual.write_bytes(data)
  shutil.rmtree(REPO/'BaseTrained');extract_zip(actual,REPO/'BaseTrained',CANDIDATE['members_sha256'],CANDIDATE['zip_sha256'])
 save(OUT/'actual_ZIP_binding.json',dict(selected=selected,zip_sha256=CANDIDATE['zip_sha256'] if selected=='SwitchResidual' else SPEC['bindings']['weights']['R0']['zip_sha256']))
def project(arm):
 if arm=='selected':arm=SELECTION['selected']
 target=REPO/'SubmissionAgent'
 if target.exists():shutil.rmtree(target)
 shutil.copytree(REPO/('BaseR0' if arm=='R0' else 'BaseTrained'),target)
'''

THIRD='''assert state['status']=='ready'
try:
 for card in JOB['cards']:
  began=time.monotonic();project(card['variant'])
  if card['opponent']=='self':
   target=REPO/'OpponentAgent'
   if target.exists():shutil.rmtree(target)
   shutil.copytree(REPO/'SubmissionAgent',target);opmodule='OpponentAgent'
  else:opmodule=opponent('/kaggle/input',REPO,SOURCE,EXTENSION,card['opponent'])
  dest=OUT/'matches'/card['card_id'];dest.mkdir(parents=True);save(dest/'card.json',card)
  state.update(status='evaluating',active_match=card['card_id']);save(OUT/'summary.json',state)
  e=dict(env,PYTHONHASHSEED=str(card['seed']))
  official=run([PY,'-B',str(HELPERS/'stage_worker.py'),str(dest),'--myagent-module-path','SubmissionAgent','--opponent-module-path',opmodule,'--color',card['color'],'--num-validation','1','--make-log','0','--time-out','3.0','--memory-limit','7.5','--result-dir',str(dest)],dest/'match.log',timeout=1800,deadline=DEADLINE,cwd=REPO,env=e)
  run([PY,'-B',str(HELPERS/'check_result.py'),str(dest),str(dest/'card.json'),str(dest/'check.json')],dest/'check.log',timeout=120,deadline=DEADLINE,cwd=REPO,env=e)
  run([PY,'-B',str(HELPERS/'stage_replay.py'),str(dest/'calls.jsonl.gz'),str(dest/'replay.json')],dest/'replay.log',timeout=600,deadline=DEADLINE,cwd=REPO,env=e)
  save(dest/'timing.json',dict(official_process_seconds=official,all_case_seconds=time.monotonic()-began))
  assert sum(p.stat().st_size for p in dest.rglob('*') if p.is_file())<=4*1024**2
  state['completed'].append(read(dest/'check.json'));save(OUT/'summary.json',state)
 state['status']='native_checked'
except BaseException as exc:
 state.update(status='failed',error_type=type(exc).__name__);raise
finally:save(OUT/'summary.json',state)
'''

def notebook(job,dest):
    candidate=read(HERE/'candidate_binding.json');assert candidate['status']=='trained_candidate_locked_before_CPU_scores'
    selection=read(HERE/'selection.json') if job['phase']=='selected_ZIP' else {}
    if job['phase'] in ('exploration','confirmation'):
        assert read(HERE/'comparison_reforecast.json')['performance_launch_ready']
    if job['phase']=='confirmation':assert read(HERE/'exploration_gate.json')['passed']
    source=read(PARENT/'source_manifest.json');extension=read(PERF/'extension_spec.json')
    files={p.name:p.read_text() for p in (HERE/'native_helpers').glob('*.py') if p.name!='zero_replay.py'}
    files['canonical_package.py']=(HERE/'canonical_package.py').read_text()
    hashes={n:hashlib.sha256(s.encode()).hexdigest() for n,s in files.items()}
    first=template('FIRST').replace("'v120n_'","'contextcmp_'")
    first=first.replace("assert SPEC==SOURCE['spec']","""assert SPEC==SOURCE['spec']
for n,s in EXTENSION_FILES.items():
 assert Path(n).name==n and not (HELPERS/n).exists()
 (HELPERS/n).write_text(s);assert sha(HELPERS/n)==EXTENSION_SHA[n]
from projection import opponent
save(OUT/'extension_binding.json',dict(files_sha256=EXTENSION_SHA,candidate=CANDIDATE['zip_sha256'],selection=SELECTION))
""")
    first=first.replace("project(JOB['cards'][0]['variant'])","project('R0')\n"+PROJECT)
    start=first.index("op=SPEC['bindings']['opponents']['B26'];");end=first.index("state['status']='inputs_checked'",start)
    first=first[:start]+first[end:]
    chosen=read(HERE/'gpu_main_gate.json')['checkpoint']
    payload=dict(SOURCE=source,EXTENSION=extension,EXTENSION_FILES=files,EXTENSION_SHA=hashes,CANDIDATE=candidate,SELECTION=selection,
                 TRAINED_WEIGHT_NAME=Path(chosen['path']).name,JOB=job,CLOCK=read(HERE/'clock.json'))
    packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
    fourth=template('FOURTH').replace("state['status']='complete_pending_api_recovery'","save(OUT/'job_timing.json',dict(notebook_wall_seconds=time.monotonic()-STARTED))\nstate['status']='complete_pending_api_recovery'")
    cells=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+first,template('SECOND'),THIRD,fourth]
    for c in cells:ast.parse(c,feature_version=(3,10))
    spec=dict(source['spec'],kernel_inputs=source['spec']['kernel_inputs']+['masahirotatsuta/defence-ai531','masahirotatsuta/defence-ai568',candidate['kernel_ref']],
              extension_sha256=hashes,candidate_sha256=candidate['zip_sha256'],plan_sha256=sha(HERE/'comparison_plan.json'))
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=False);save(dest/'job.json',job);save(dest/'spec.json',spec)
    save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),
        cells=[dict(cell_type='code',metadata={},id='ctxcmp-'+str(i),execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
    return spec
