"""旧新版を同一CPU上で別processへロードし、単機運動/IRST/NNを隔離診断。"""
import ast,json
from common import HERE,ROOT,read,save
import build

THIRD='''assert state['status']=='ready'
try:
 from distribution import select_distribution
 for version,manifest in [('1.1.0',SPEC['old_distribution']),('1.2.0',SPEC['distribution'])]:
  directory=select_distribution('/kaggle/input',manifest)
  run([PY,'-m','pip','install','--no-index','--no-deps','--force-reinstall']+[str(directory/n) for n in manifest['wheels']],OUT/('reinstall_'+version+'.log'),timeout=900,deadline=DEADLINE,cwd=REPO,env=env)
  manifest_file=OUT/('distribution_'+version+'.json');save(manifest_file,manifest)
  run([PY,str(HELPERS/'check_runtime.py'),str(OUT/('environment_'+version+'.json')),str(manifest_file),str(directory)],OUT/('environment_'+version+'.log'),timeout=300,deadline=DEADLINE,cwd=REPO,env=env)
  assert read(OUT/('environment_'+version+'.json'))['distribution_version']==version
  rows=[];base=None
  for repetition in range(3):
   destination=OUT/('impact_'+version+'_rep'+str(repetition)+'.json')
   run([PY,'-B',str(HELPERS/'impact_worker.py'),str(destination),str(JOB['seed']),version,str(repetition)],OUT/('impact_'+version+'_rep'+str(repetition)+'.log'),timeout=900,deadline=DEADLINE,cwd=REPO,env=dict(env,PYTHONHASHSEED=str(JOB['seed'])))
   actual=read(destination);assert len(actual['repeats'])==1 and actual['repeats'][0]['repetition']==repetition
   rows.extend(actual['repeats']);base=actual
  base['repeats']=rows;save(OUT/('impact_'+version+'.json'),base)
  assert read(OUT/('impact_'+version+'.json'))['status']=='native_impact_probe_complete'
 state['status']='native_checked'
except BaseException as exc:
 state.update(status='failed',error_type=type(exc).__name__);raise
finally:save(OUT/'summary.json',state)
'''

def notebook(job,dest,clock):
 assert job['kind']=='native_impact' and job['cards']==[]
 spec=build.base_notebook(job,dest,clock);spec['old_distribution']=read(ROOT/'kaggle_nb/distributions/v1.1.0.json')
 spec['dataset_inputs'].append('masahirotatsuta/asrc-simulator-v110-20261012')
 save(dest/'spec.json',spec);nb=read(dest/'notebook.ipynb')
 # 先頭の圧縮payloadだけを更新。元の4セル本文を再現し、MLをホストではimportしない。
 import base64,gzip
 first=nb['cells'][0]['source'];prefix=first[:first.index(build.FIRST)]
 packed=next(n.value for n in ast.walk(ast.parse(prefix)) if isinstance(n,ast.Constant) and isinstance(n.value,str))
 payload=json.loads(gzip.decompress(base64.b64decode(packed)));payload['SPEC']=spec
 encoded=base64.b64encode(gzip.compress(json.dumps(payload,ensure_ascii=False).encode(),mtime=0)).decode()
 nb['cells'][0]['source']="import base64,gzip,json\nglobals().update(json.loads(gzip.decompress(base64.b64decode("+repr(encoded)+"))))\n"+build.FIRST
 nb['cells'][2]['source']=THIRD
 for cell in nb['cells']:ast.parse(cell['source'],feature_version=(3,10))
 save(dest/'notebook.ipynb',nb);return spec
