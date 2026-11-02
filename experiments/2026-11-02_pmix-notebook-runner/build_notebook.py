"""旧原票検証済みの4セルを土台にPmix呼出しを配線する非実行テンプレート。"""
import ast,hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1]

def main():
 dest=H/'notebook_template_v3.ipynb'
 if dest.exists():raise FileExistsError('do not overwrite template')
 tree=ast.parse((ROOT/'experiments/2026-10-29_o1-main/build.py').read_text());values={}
 for node in tree.body:
  if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name) and node.targets[0].id in ('FIRST','SECOND','THIRD','FOURTH'):
   values[node.targets[0].id]=ast.literal_eval(node.value)
 assert set(values)=={'FIRST','SECOND','THIRD','FOURTH'}
 ref=json.loads((ROOT/'experiments/2026-11-02_pmix-pipeline/source_reference_v4.json').read_text())
 bootstrap=(ROOT/'kaggle_nb/shared_source.py').read_text()
 spec={'mode':'smoke','lease_seconds':6900,'run_name':'pmix_TEMPLATE_UNBOUND','initial_zip_sha256':'62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13','initial_weight_sha256':'c4bf2f5d791814fd50f697bad49e3bee3588fcfd690ae33cfa547533d6de6b14'}
 # これは公開不可のtemplate。旧承認票・仮budgetを実行許可に使えない。
 first="raise RuntimeError('UNBOUND TEMPLATE: approval, Input version, budget and monitoring are not connected')\n"+'SPEC='+repr(spec)+'\nREFERENCE='+repr(ref)+'\nBOOTSTRAP='+repr(bootstrap)+'\n'+values['FIRST'].replace('o1_learning_sources.zip','pmix_preview_v4.zip')
 second=values['SECOND'].replace("timeout=(900 if SPEC['mode']=='main' else 1500)","timeout=900").replace("(240 if SPEC['mode']=='smoke' else 768)","(480 if SPEC['mode']=='smoke' else 768)")
 third='''try:
    if SPEC.get('launch_authorized') is not True:
        raise RuntimeError('UNBOUND TEMPLATE: Pmix runner and host reservations unavailable')
    ENTRY="from pathlib import Path; import sys; from pmix_native_runner import run_arms; from arm_runner import run; from terminal_batch import validate_fixed_batch_report; run_arms(Path(sys.argv[1]), Path(sys.argv[2]), float(sys.argv[3]), run, validate_fixed_batch_report)"
    run([PY,'-B','-c',ENTRY,str(RUNTIME),str(OUT),str(DEADLINE)],OUT/'pair.log',timeout=DEADLINE-time.monotonic()-300,deadline=DEADLINE-300,cwd=REPO,env=env)
except BaseException:
    snapshot('failed_native');raise
snapshot('native_complete')
'''
 verify=(H/'native_verify_pmix.py').read_text();offset=(H/'offset_clock.py').read_text()
 fourth='NATIVE_VERIFY='+repr(verify)+'\nOFFSET_CLOCK='+repr(offset)+'\n'+'''try:
    if SPEC.get('launch_authorized') is not True:
        raise RuntimeError('UNBOUND TEMPLATE: API recovery and independent release gate unavailable')
    verify_path=Path('/tmp')/(SPEC['run_name']+'_native_verify.py')
    clock_path=Path('/tmp')/(SPEC['run_name']+'_offset_clock.py')
    verify_path.write_text(NATIVE_VERIFY);clock_path.write_text(OFFSET_CLOCK)
    cpu_env=dict(env,CUDA_VISIBLE_DEVICES='')
    run([PY,'-B',str(verify_path),str(RUNTIME),str(OUT),'smoke'],OUT/'cpu_verification.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=cpu_env)
    assert read(OUT/'native_verification.json')['status']=='passed'
except BaseException:
    snapshot('failed_verification');raise
snapshot('passed_pending_api_recovery')
'''
 cells=[first,second,third,fourth]
 for s in cells:ast.parse(s,feature_version=(3,10))
 doc={'nbformat':4,'nbformat_minor':5,'metadata':{'kernelspec':{'display_name':'Python 3','language':'python','name':'python3'}},'cells':[{'cell_type':'code','id':'pmix-template-'+str(i),'metadata':{},'source':s,'execution_count':None,'outputs':[]} for i,s in enumerate(cells)]}
 dest.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
 print('template four cells SHA:',[hashlib.sha256(s.encode()).hexdigest() for s in cells])
if __name__=='__main__':main()
