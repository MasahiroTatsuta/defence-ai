"""Zero-adapter native12: two packages x three fixed opponents x two colors.

Both packages replay each saved stream, so IRST run-to-run ordering never serves
as evidence of equivalence. First two-match block requires full host recovery.
"""
import ast
import base64
import gzip
import hashlib
import json
from pathlib import Path
from common import HERE,ROOT,read,save,sha
from build_bootstrap import template,PARENT

PERF=ROOT/'experiments/2026-11-06_v120-resource-performance'

PROJECT='''
shutil.copytree(REPO/'SubmissionAgent',REPO/'BaseR0')
found=[p for p in find_inputs('/kaggle/input','SwitchResidual_zero.zip') if sha(p)==ZERO['zip_sha256']];assert len(found)==1
extract_zip(found[0],REPO/'BaseZero',ZERO['members_sha256'],ZERO['zip_sha256'])
def project(arm):
 target=REPO/'SubmissionAgent'
 if target.exists():shutil.rmtree(target)
 shutil.copytree(REPO/('BaseR0' if arm=='R0' else 'BaseZero'),target)
'''

THIRD='''assert state['status']=='ready'
try:
 for card in JOB['cards']:
  began=time.monotonic();project(card['variant']);opmodule=opponent('/kaggle/input',REPO,SOURCE,EXTENSION,card['opponent'])
  dest=OUT/'matches'/card['card_id'];dest.mkdir(parents=True);save(dest/'card.json',card)
  save(dest/'package_binding.json',dict(focal=ZERO if card['variant']=='Zero' else SPEC['bindings']['weights']['R0'],opponent=SPEC['bindings']['opponents'][card['opponent']],opponent_module=opmodule))
  state.update(status='evaluating',active_match=card['card_id']);save(OUT/'summary.json',state)
  e=dict(env,PYTHONHASHSEED=str(card['seed']))
  official=run([PY,'-B',str(HELPERS/'stage_worker.py'),str(dest),'--myagent-module-path','SubmissionAgent','--opponent-module-path',opmodule,'--color',card['color'],'--num-validation','1','--make-log','0','--time-out','3.0','--memory-limit','7.5','--result-dir',str(dest)],dest/'match.log',timeout=1800,deadline=DEADLINE,cwd=REPO,env=e)
  run([PY,'-B',str(HELPERS/'check_result.py'),str(dest),str(dest/'card.json'),str(dest/'check.json')],dest/'check.log',timeout=120,deadline=DEADLINE,cwd=REPO,env=e)
  run([PY,'-B',str(HELPERS/'stage_replay.py'),str(dest/'calls.jsonl.gz'),str(dest/'replay.json')],dest/'replay.log',timeout=600,deadline=DEADLINE,cwd=REPO,env=e)
  opposite='BaseZero' if card['variant']=='R0' else 'BaseR0'
  run([PY,'-B',str(HELPERS/'zero_replay.py'),str(dest/'calls.jsonl.gz'),str(dest/'zero_replay.json'),opposite],dest/'zero_replay.log',timeout=600,deadline=DEADLINE,cwd=REPO,env=e)
  assert read(dest/'replay.json')['proofs'][0]['output_sha256']==read(dest/'zero_replay.json')['proofs'][0]['output_sha256']
  save(dest/'timing.json',dict(official_process_seconds=official,all_case_seconds=time.monotonic()-began))
  assert sum(p.stat().st_size for p in dest.rglob('*') if p.is_file())<=8*1024**2
  state['completed'].append(read(dest/'check.json'));save(OUT/'summary.json',state)
 state['status']='native_checked'
except BaseException as exc:
 state.update(status='failed',error_type=type(exc).__name__);raise
finally:save(OUT/'summary.json',state)
'''


def cards():
    result=[]
    for opponent in ('B26','H4','C0'):
        for i,color in enumerate(('Red','Blue')):
            result.append([dict(card_id=f'native_{opponent}_{color}_{arm}',variant=arm,
                                opponent=opponent,color=color,seed=27911000+i,
                                mode='normal' if arm=='R0' else 'measured') for arm in ('R0','Zero')])
    return result


def notebook(index,dest):
    done=read(HERE/'bootstrap_completion.json')
    assert done['all_attempts_recovered'] and done['status']=='CPU_contract_and_initial_package_all_recovered'
    zero=read(Path(done['output_root'])/'zero_manifest.json')
    assert zero['zip_sha256']==done['zero_zip_sha256']
    source=read(PARENT/'source_manifest.json')
    extension=read(PERF/'extension_spec.json')
    files={p.name:p.read_text() for p in (HERE/'native_helpers').glob('*.py')}
    assert not set('helpers/'+n for n in files)&set(source['members_sha256'])
    hashes={n:hashlib.sha256(b.encode()).hexdigest() for n,b in files.items()}
    job=dict(id=f'context_native{index:02d}',phase='native',cards=cards()[index-1],session_seconds=7200,
             output_cap_bytes=16*1024**2,all_raw_cap_bytes=17*1024**2)
    first=template('FIRST').replace("'v120n_'","'ctxnative_'")
    first=first.replace("assert SPEC==SOURCE['spec']","""assert SPEC==SOURCE['spec']
for n,s in EXTENSION_FILES.items():
 assert Path(n).name==n and not (HELPERS/n).exists()
 (HELPERS/n).write_text(s);assert sha(HELPERS/n)==EXTENSION_SHA[n]
from projection import opponent
save(OUT/'extension_binding.json',dict(files_sha256=EXTENSION_SHA,zero=ZERO,bootstrap=BOOTSTRAP))
""")
    first=first.replace("project(JOB['cards'][0]['variant'])","project('R0')\n"+PROJECT)
    start=first.index("op=SPEC['bindings']['opponents']['B26'];")
    end=first.index("state['status']='inputs_checked'",start)
    first=first[:start]+first[end:]
    payload=dict(SOURCE=source,ZERO=zero,BOOTSTRAP=done,EXTENSION=extension,EXTENSION_FILES=files,
                 EXTENSION_SHA=hashes,JOB=job,CLOCK=read(HERE/'clock.json'))
    packed=base64.b64encode(gzip.compress(json.dumps(payload).encode(),mtime=0)).decode()
    cells=["import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(packed)+"))))\n"+first,
           template('SECOND'),THIRD,template('FOURTH')]
    for cell in cells:ast.parse(cell,feature_version=(3,10))
    spec=dict(source['spec'],kernel_inputs=source['spec']['kernel_inputs']+['masahirotatsuta/defence-ai531',done['kernel_ref']],
              extension_sha256=hashes,zero_manifest=zero,bootstrap_completion_sha256=sha(HERE/'bootstrap_completion.json'))
    dest=Path(dest);dest.mkdir(parents=True,exist_ok=False)
    save(dest/'spec.json',spec);save(dest/'job.json',job)
    save(dest/'notebook.ipynb',dict(nbformat=4,nbformat_minor=5,
         metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3')),
         cells=[dict(cell_type='code',metadata={},id='ctxnative-'+str(i),execution_count=None,outputs=[],source=c) for i,c in enumerate(cells)]))
    return spec
