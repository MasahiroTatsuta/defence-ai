"""GPU2並列用の一群一Notebook 4案。すべて先頭起動拒否で未公開。"""
import ast,json,hashlib
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1]
def main():
 src=json.loads((ROOT/'experiments/2026-11-02_pmix-notebook-runner/notebook_template_v3.ipynb').read_text())
 runner=(H/'native_runner_single.py').read_text();native=(H/'native_verify_single.py').read_text();clock=(ROOT/'experiments/2026-11-02_pmix-notebook-runner/offset_clock.py').read_text()
 for selected in ('Ctrain','Pmix','Pmix-route0','Pmix-route4'):
  dest=H/('notebook_'+selected+'_v2.ipynb')
  if dest.exists():raise FileExistsError(dest)
  doc=json.loads(json.dumps(src));cells=doc['cells'];first=cells[0]['source']
  lease=3300 if selected in ("Ctrain","Pmix") else 2300
  prefix="SPEC['selected']="+repr(selected)+"\nSPEC['lease_seconds']="+repr(lease)+"\nSPEC['run_name']="+repr("pmix_"+selected.replace("-","_")+"_TEMPLATE")+"\n"
  idx=first.index('REFERENCE=');first=first[:idx]+prefix+first[idx:];cells[0]['source']=first
  cells[1]['source']=cells[1]['source'].replace("(480 if SPEC['mode']=='smoke' else 768)","(112 if SPEC['mode']=='smoke' else 768)")
  cells[2]['source']='RUNNER_CODE='+repr(runner)+'\n'+'''try:
    if SPEC.get('launch_authorized') is not True:
        raise RuntimeError('UNBOUND TEMPLATE: per-job host reservation and approval unavailable')
    path=Path('/tmp')/(SPEC['run_name']+'_single_runner.py');path.write_text(RUNNER_CODE)
    entry="import runpy,sys; from pathlib import Path; from arm_runner import run; from terminal_batch import validate_fixed_batch_report; m=runpy.run_path(sys.argv[1],run_name='pmix_runner'); m['run_arms'](Path(sys.argv[2]),Path(sys.argv[3]),float(sys.argv[4]),run,validate_fixed_batch_report,sys.argv[5])"
    run([PY,'-B','-c',entry,str(path),str(RUNTIME),str(OUT),str(DEADLINE),SPEC['selected']],OUT/'pair.log',timeout=DEADLINE-time.monotonic()-300,deadline=DEADLINE-300,cwd=REPO,env=env)
except BaseException:
    snapshot('failed_native');raise
snapshot('native_complete')
'''
  cells[3]['source']='NATIVE_VERIFY='+repr(native)+'\nOFFSET_CLOCK='+repr(clock)+'\n'+'''try:
    if SPEC.get('launch_authorized') is not True:
        raise RuntimeError('UNBOUND TEMPLATE: recovery and independent gate unavailable')
    verify_path=Path('/tmp')/(SPEC['run_name']+'_native_verify.py');clock_path=Path('/tmp')/(SPEC['run_name']+'_offset_clock.py')
    verify_path.write_text(NATIVE_VERIFY);clock_path.write_text(OFFSET_CLOCK)
    cpu_env=dict(env,CUDA_VISIBLE_DEVICES='')
    run([PY,'-B',str(verify_path),str(RUNTIME),str(OUT),'smoke',SPEC['selected']],OUT/'cpu_verification.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=cpu_env)
    assert read(OUT/'native_verification.json')['status']=='passed'
except BaseException:
    snapshot('failed_verification');raise
snapshot('passed_pending_api_recovery')
'''
  for cell in cells:ast.parse(cell['source'],feature_version=(3,10))
  dest.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n')
  print(selected,hashlib.sha256(dest.read_bytes()).hexdigest())
if __name__=='__main__':main()
