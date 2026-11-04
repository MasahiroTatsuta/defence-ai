"""3h×2群の未起動Notebook候補。全経路gate・正式releaseまで先頭拒否。"""
import ast,hashlib,json
from pathlib import Path
H=Path(__file__).resolve().parent;ROOT=H.parents[1];LIVE=H.parent/'2026-11-02_pmix-live-backend'
def sha(b):return hashlib.sha256(b).hexdigest()
def replace_once(text,old,new):
 if text.count(old)!=1:raise ValueError('template transformation not unique')
 return text.replace(old,new)
runner=(LIVE/'native_main_single.py').read_text();verify=(LIVE/'native_main_verify.py').read_text();clock=(ROOT/'experiments/2026-11-02_pmix-notebook-runner/offset_clock.py').read_text();binding=(LIVE/'main_route_binding.py').read_text()
proof={'schema':'pmix-main-template-candidate-v1','status':'guarded_not_launch_authorized','source_archive_sha256':json.loads((H/'source_input_reference.json').read_bytes())['archive']['sha256'],'dependencies_sha256':{'runner':sha(runner.encode()),'cpu_verifier':sha(verify.encode()),'clock':sha(clock.encode()),'route_binding':sha(binding.encode())},'notebook_sha256_by_role':{},'launch_ready':False}
for role in ('Ctrain','Pmix'):
 doc=json.loads((H/f'notebook_{role}_source497_v4.ipynb').read_text());first=doc['cells'][0]['source'];lines=first.splitlines(keepends=True)
 if not lines[0].startswith("raise RuntimeError('UNBOUND TEMPLATE") or not lines[1].startswith('SPEC='):raise ValueError('first cell guard differs')
 spec=ast.literal_eval(ast.parse(lines[1]).body[0].value);spec['mode']='main';lines[1]='SPEC='+repr(spec)+'\n';first=''.join(lines)
 first=replace_once(first,"SPEC['lease_seconds']=3300","SPEC['lease_seconds']=12880")
 first=replace_once(first,"SPEC['run_name']='pmix_"+role+"_TEMPLATE'","SPEC['run_name']='pmix_"+role+"_MAIN_TEMPLATE'")
 tree=ast.parse(first);matches=[x for x in tree.body if isinstance(x,ast.If) and 'smoke_gate' in ast.unparse(x)]
 if len(matches)!=1:raise ValueError('old smoke Input gate differs')
 node=matches[0];lines=first.splitlines(keepends=True)
 gate="if SPEC['mode']=='main':\n    gate_namespace={}\n    exec(MAIN_GATE_CODE,gate_namespace)\n    receipt=gate_namespace['verify']('/kaggle/input',SPEC['main_input_binding'],REFERENCE['archive']['sha256'])\n    write(OUT/'all_route_input_binding.json',receipt)\n"
 lines[node.lineno-1:node.end_lineno]=[gate];first=''.join(lines)
 first=first.replace(lines[0],lines[0]+'MAIN_GATE_CODE='+repr(binding)+'\n',1);doc['cells'][0]['source']=first
 doc['cells'][1]['source']=replace_once(doc['cells'][1]['source'],"(112 if SPEC['mode']=='smoke' else 768)","(112 if SPEC['mode']=='smoke' else 480)")
 doc['cells'][2]['source']='RUNNER_CODE='+repr(runner)+'\n'+'''try:
    if SPEC.get('launch_authorized') is not True:
        raise RuntimeError('UNBOUND TEMPLATE: main reservation and all-route gate unavailable')
    path=Path('/tmp')/(SPEC['run_name']+'_main_runner.py');path.write_text(RUNNER_CODE)
    entry="import runpy,sys; from pathlib import Path; from arm_runner import run; from io_utils import save; m=runpy.run_path(sys.argv[1],run_name='pmix_main_runner'); result=m['run_arm'](Path(sys.argv[2]),Path(sys.argv[3]),float(sys.argv[4]),run,sys.argv[5]); save(Path(sys.argv[3])/'main_result.json',result)"
    run([PY,'-B','-c',entry,str(path),str(RUNTIME),str(OUT),str(DEADLINE),SPEC['selected']],OUT/'main.log',timeout=DEADLINE-time.monotonic()-300,deadline=DEADLINE-300,cwd=REPO,env=env)
except BaseException:
    snapshot('failed_main');raise
snapshot('main_complete')
'''
 doc['cells'][3]['source']='NATIVE_MAIN_VERIFY='+repr(verify)+'\nNATIVE_MAIN_RUNNER='+repr(runner)+'\nOFFSET_CLOCK='+repr(clock)+'\n'+'''try:
    if SPEC.get('launch_authorized') is not True:
        raise RuntimeError('UNBOUND TEMPLATE: main recovery and independent gate unavailable')
    verify_dir=Path('/tmp')/(SPEC['run_name']+'_verify');verify_dir.mkdir(exist_ok=False)
    verify_path=verify_dir/'native_main_verify.py';(verify_dir/'native_main_single.py').write_text(NATIVE_MAIN_RUNNER);(verify_dir/'offset_clock.py').write_text(OFFSET_CLOCK)
    verify_path.write_text(NATIVE_MAIN_VERIFY);cpu_env=dict(env,CUDA_VISIBLE_DEVICES='')
    run([PY,'-B',str(verify_path),str(RUNTIME),str(OUT),'main',SPEC['selected']],OUT/'cpu_verification.log',timeout=300,deadline=DEADLINE,cwd=REPO,env=cpu_env)
    assert read(OUT/'native_verification.json')['status']=='passed'
except BaseException:
    snapshot('failed_main_verification');raise
snapshot('passed_pending_api_recovery')
'''
 for c in doc['cells']:ast.parse(c['source'],feature_version=(3,10))
 out=H/f'notebook_{role}_main_guarded.ipynb'
 if out.exists():raise FileExistsError(out)
 out.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n');proof['notebook_sha256_by_role'][role]=sha(out.read_bytes())
p=H/'main_template_candidate.json'
if p.exists():raise FileExistsError(p)
p.write_text(json.dumps(proof,indent=2)+'\n');print(json.dumps(proof))
