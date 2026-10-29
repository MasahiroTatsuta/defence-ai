"""選択ZIPと全GPU/CPU原票・探索統計・終了状態の最終独立照合。ML/POSTなし。"""
import ast,hashlib,json,math,statistics,subprocess,sys,zipfile
from decimal import Decimal,localcontext
from pathlib import Path
from common import HERE,ROOT,read,save,sha,stamp

def run_check(code,args):
    p=subprocess.run([sys.executable,'-B','-c',code,*map(str,args)],cwd=ROOT,capture_output=True,text=True)
    if p.returncode:raise RuntimeError(p.stdout+p.stderr)
    return json.loads(p.stdout)

def inventory(arc):
    inv=read(arc/'inventory.json')
    assert set(inv)=={str(p.relative_to(arc)) for p in arc.rglob('*') if p.is_file() and p!=arc/'inventory.json'}
    for name,pin in inv.items():assert sha(arc/name)==pin['sha256'] and (arc/name).stat().st_size==pin['bytes']
    return dict(raw_files=len(inv),raw_bytes=sum(v['bytes'] for v in inv.values()),inventory_sha256=sha(arc/'inventory.json'))

def main():
    result=read(HERE/'zip_readiness.json');assert result['selected_arm']=='R0' and result['competition_submission'] is False
    assert read(HERE/'supervisor_state.json')['status']=='selected_R0_zip_ready' and read(HERE/'supervisor_state.json')['active_session'] is False
    package=result['package'];dest=Path(package['path']);desktop=Path(package['desktop_path'])
    assert dest.read_bytes()==desktop.read_bytes()==(ROOT/'submissions/learnerr0_e30_20261028_ready.zip').read_bytes()
    assert sha(dest)==package['sha256']=='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13' and dest.stat().st_size==4538975<64000000
    with zipfile.ZipFile(dest) as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==13 and all(Path(n).name==n for n in z.namelist())
        funcs={n.name for n in ast.parse(z.read('__init__.py')).body if isinstance(n,ast.FunctionDef)};assert {'getUserAgentClass','getUserAgentModelConfig','isUserAgentSingleAsset','getUserPolicy'}<=funcs
    # Reaudit archived real-ZIP seven-game originals without a new match or local model load.
    old=run_check("import json,sys;sys.path.insert(0,sys.argv[1]);from export_selected import baseline_audit;p,a=baseline_audit();print(json.dumps(dict(status=p['status'],matches=sum(x['verified_matches'] for x in a))))",[HERE])
    assert old['matches']==7
    # Rerun all native stream/NN/config/cold/three-arm checks on the archived pinned implementations.
    phase_results=[];rows=[];pids=[read(HERE/'supervisor_state.json')['pid']];versions=[]
    code="""import json,sys
from pathlib import Path
root=Path(sys.argv[1]);sys.path.insert(0,str(root))
from common import read
from audit import verify
state=read(root/'state.json');count=0
for item in state['jobs'].values():
 if item.get('accepted_attempt'):
  attempt=root/item['accepted_attempt'];new=verify(attempt);assert new==read(attempt/'job01/recovery_report.json');count+=new['verified_matches']
print(json.dumps(dict(matches=count,all_archived_streams_nn_cold_and_initial_three_arm_checks=True)))
"""
    for phase,expected in [('resource',30),('exploration',120)]:
        root=ROOT/'experiments'/('2026-10-29_o1-raw-cpu-'+phase);done=read(root/'completion.json');state=read(root/'state.json')
        assert not state['active_attempts'] and done['canonical_match_errors']==0
        check=run_check(code,[root]);assert check['matches']==expected
        pids.extend([state['pid'],state.get('caffeinate_pid')])
        for item in state['jobs'].values():
            for name in item['attempts']:
                a=root/name;arc=a/'job01/recovered';w=read(a/'watch_state.json');assert w['status']=='complete' and not w['active_session'] and read(arc/'status.json')['status']=='complete'
                m=read(arc/'metadata.json');assert m['isPrivate'] and not any(m[k] for k in ('enableGpu','enableTpu','enableInternet'))
                versions.append(dict(kernel_ref=m['ref'],phase=phase,**inventory(arc)))
                pids.extend(w.get(k) for k in ('pid','sse_pid','response_watch_pid'))
        if phase=='exploration':rows=read(root/'verified_rows_all.json')
        phase_results.append(dict(phase=phase,**check))
    # Decimal calculation uses the exact serialized scores; analysis is paired by seed, averaging colors.
    exploratory=ROOT/'experiments/2026-10-29_o1-raw-cpu-exploration';gate=read(exploratory/'main_gate.json')
    assert len(rows)==120 and len({r['card_id'] for r in rows})==120 and gate['status']=='not_passed'
    scores={(r['seed'],r['color'],r['variant']):Decimal(str(r['score'])) for r in rows};seeds=sorted({r['seed'] for r in rows});assert len(seeds)==20
    arm_means={a:str(sum(v for (s,c,arm),v in scores.items() if arm==a)/40) for a in ('R0','Ctrain','O1_raw')}
    contrasts={}
    with localcontext() as ctx:
        ctx.prec=60
        for control in ('Ctrain','R0'):
            for colors,label in [(('Red','Blue'),'mixture'),(('Red',),'Red'),(('Blue',),'Blue')]:
                diffs=[sum(scores[s,c,'O1_raw']-scores[s,c,control] for c in colors)/len(colors) for s in seeds]
                mean=sum(diffs)/20;se=(sum((v-mean)**2 for v in diffs)/19/20).sqrt()
                actual=gate['estimates']['O1_raw-'+control+('/mixture' if label=='mixture' else '/B26/'+label)]
                assert abs(float(mean)-actual['mean'])<1e-12 and abs(float(se)-actual['se'])<1e-12
                contrasts['O1_raw-'+control+'/'+label]=dict(n=20,mean=str(mean),se=str(se),mean_over_se=str(mean/se),p_one_sided_student=actual['p_one_sided_student'])
    assert not gate['checks']['O1_raw-R0/primary_2SE_and_one_sided_p025'] and not gate['checks']['O1_raw-Ctrain/primary_2SE_and_one_sided_p025'] and not gate['checks']['O1_raw-R0/B26/Red/no_negative_2SE']
    # Independently replay the main clock/checkpoint/teacher checks from the unchanged main source.
    mainroot=ROOT/'experiments/2026-10-29_o1-raw-main'
    main_check=run_check("""import json,sys
from pathlib import Path
root=Path(sys.argv[1]);sys.path.insert(0,str(root))
from common import read
from finish import audit_training
state=read(root/'controller_state.json');gate=read(root/'main_gate.json');a=root/'runs/001_main';native=next((a/'job01/recovered/files').rglob('native_verification.json'))
x=audit_training(native.parent,read(a/'spec.json'));assert all(x[k]==gate[k] for k in x);print(json.dumps(x))
""",[mainroot])
    main_state=read(mainroot/'controller_state.json');pids.append(main_state['pid']);assert not main_state['active_session']
    w=read(mainroot/'runs/001_main/watch_state.json');pids.extend(w.get(k) for k in ('pid','sse_pid','response_watch_pid'))
    main_arc=mainroot/'runs/001_main/job01/recovered';versions.append(dict(kernel_ref=read(main_arc/'metadata.json')['ref'],phase='main',**inventory(main_arc)))
    pub=HERE/'publication';arc=pub/'job01/recovered';assert read(pub/'completion.json')['status']=='all_api_outputs_verified'
    versions.append(dict(kernel_ref=read(arc/'metadata.json')['ref'],phase='publication',**inventory(arc)))
    for name,pin in read(HERE/'publication/job01/recovered/files/o1_candidates/candidate_input_manifest.json')['arms'].items():
        f=HERE/'publication/job01/recovered/files/o1_candidates'/(name+'.zip');assert sha(f)==pin['zip_sha256']
        with zipfile.ZipFile(f) as z:
            assert z.testzip() is None and {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}==pin['members_sha256']
            assert json.loads(z.read('checkpoint.json'))['sha256']==hashlib.sha256(z.read('model.pth')).hexdigest()
    pids.extend(read(pub/'watch_state.json').get(k) for k in ('pid','sse_pid','response_watch_pid'))
    live=[]
    for pid in sorted({p for p in pids if p}):
        p=subprocess.run(['ps','-p',str(pid),'-o','stat=,command='],capture_output=True,text=True)
        if p.returncode==0 and p.stdout.strip() and not p.stdout.strip().startswith('Z'):
            if any(k in p.stdout for k in ('o1-raw-','response_watch.py','caffeinate')):live.append(dict(pid=pid,command=p.stdout.strip()))
    assert not live,live
    assert not (ROOT/'experiments/2026-10-29_o1-raw-cpu-confirmation').exists()
    assert not (ROOT/'experiments/2026-10-29_o1-raw-final-zip').exists()
    from metadata_budget import check
    metadata=check();assert metadata['status']=='passed'
    report=dict(status='selected_zip_and_all_new_originals_independently_verified',at=stamp(),selected='R0',new_cpu_resource_matches=30,new_cpu_performance_matches=120,new_final_zip_matches=0,prior_exact_zip_seven_reaudited=7,arm_mean_scores=arm_means,paired_seed_contrasts=contrasts,raw_versions=versions,raw_files=sum(v['raw_files'] for v in versions),raw_bytes=sum(v['raw_bytes'] for v in versions),phase_checks=phase_results,main_check=main_check,gpu_total_seconds=read(mainroot/'completion.json')['reported_gpu_usage_seconds'],metadata=metadata,all_monitors_exited=True,normal_periodic_model_calls=0,zip=package,competition_submission=False)
    save(HERE/'final_independent_verification.json',report)
    print(json.dumps({k:report[k] for k in ('status','selected','raw_files','raw_bytes','arm_mean_scores','gpu_total_seconds','all_monitors_exited')},ensure_ascii=False))

if __name__=='__main__':main()
