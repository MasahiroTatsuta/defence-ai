"""Frozen eight-trajectory CPU diagnostic. No match, optimizer or GPU launch."""
import ast,json
from pathlib import Path
from common import HERE,read,save,sha
import base_builder

THIRD='''assert state['status']=='ready'
try:
 project('SwitchResidual')
 weights=[]
 for item in DIAGNOSTIC_PANEL['weights']:
  hits=[p for p in find_inputs('/kaggle/input',item['basename']) if sha(p)==item['sha256']];assert len(hits)==1
  weights.append(dict(item,input_path=str(hits[0])))
 for index,item in enumerate(DIAGNOSTIC_PANEL['cases']):
  card=item['card'];opponent('/kaggle/input',REPO,SOURCE,EXTENSION,card['opponent'])
  hits=[p for p in find_inputs('/kaggle/input','calls.jsonl.xz') if p.parent.name==card['card_id'] and sha(p)==item['calls_sha256']];assert len(hits)==1
  settings=OUT/('case_'+str(index)+'.json');save(settings,dict(card=card,weights=weights,expected_output_sha256=item['output_sha256'],sample_positions=item['sample_positions'],expected_context_counts=item['expected_context_counts']))
  run([PY,'-B',str(HELPERS/'diagnose_one.py'),str(hits[0]),str(settings),str(OUT/('case_'+str(index)))],OUT/('case_'+str(index)+'.log'),timeout=320,deadline=DEADLINE,cwd=REPO,env=dict(env,PYTHONHASHSEED=str(card['seed'])))
  state['completed'].append(card['card_id']);save(OUT/'summary.json',state)
 state['status']='native_checked'
except BaseException as exc:
 state.update(status='failed',error_type=type(exc).__name__);raise
finally:save(OUT/'summary.json',state)
'''

def notebook(job,dest):
 panel=read(HERE/'panel.json');base_builder.THIRD=THIRD
 spec=base_builder.notebook(job,dest);dest=Path(dest);nb=read(dest/'notebook.ipynb')
 nb['cells'][0]['source']+='\nDIAGNOSTIC_PANEL=json.loads('+repr(json.dumps(panel))+')\n'
 for c in nb['cells']:ast.parse(c['source'],feature_version=(3,10))
 spec['kernel_inputs']=list(dict.fromkeys(spec['kernel_inputs']+[x['kernel_ref'] for x in panel['cases']]))
 spec['panel_sha256']=sha(HERE/'panel.json');save(dest/'spec.json',spec);save(dest/'notebook.ipynb',nb)
 return spec
