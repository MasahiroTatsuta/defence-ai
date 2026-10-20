"""固定候補・全カード・初回CPU Notebookを生成。通信/ML/native起動なし。"""
import ast
import copy
import csv
import hashlib
import io
import json
from pathlib import Path
import shutil
import subprocess
import zipfile

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
PLAN=ROOT/'experiments/2026-10-19_seminar-gap-review'
MAIN=ROOT/'experiments/2026-10-20_reward-r1-main-retry2'
FINAL=ROOT/'experiments/2026-10-20_reward-r1-main-finalcheck'
TEMPLATE=ROOT/'kaggle_nb/notebooks/timing_resume_j01.ipynb'


def read(p): return json.loads(Path(p).read_bytes())
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def digest(b): return hashlib.sha256(b).hexdigest()
def save(p,v):
    p=Path(p); p.parent.mkdir(parents=True,exist_ok=True)
    p.write_text(json.dumps(v,ensure_ascii=False,sort_keys=True,allow_nan=False,indent=2)+'\n')
def replace(s,a,b):
    if s.count(a)!=1: raise ValueError('frozen source marker differs: '+a[:90])
    return s.replace(a,b)


def certificates():
    completed=read(FINAL/'completion.json')
    if completed['status']!='api_and_all_files_verified' or not completed['cumulative_gpu_budget_verified']:
        raise ValueError('main completion gate closed')
    archive=MAIN/'job01/recovered'
    if sha(archive/'inventory.json')!=completed['archive_inventory_sha256']:
        raise ValueError('main inventory differs')
    for n,pin in read(archive/'inventory.json').items():
        p=archive/n
        if p.stat().st_size!=pin['bytes'] or sha(p)!=pin['sha256']: raise ValueError('raw changed: '+n)
    if sha(MAIN/'job01/saved_version_audit.json')!=completed['audit_sha256']:
        raise ValueError('main independent audit differs')
    root=archive/'files'/read(MAIN/'campaign.json')['run_prefix']
    certs={a:root/'main'/a/'candidate_certificate.json' for a in ('R0','R1')}
    old=read(ROOT/'experiments/2026-10-17_gpu-main-recovery/weights_manifest.json')
    certs.update({label:ROOT/old[a]['certificate'] for label,a in [('A25','A'),('B26','B')]})
    return completed,certs


def packages(spec,certs):
    blobs={}
    for label,info in spec['archives'].items():
        if sha(ROOT/info['path'])!=info['sha256']: raise ValueError('fixed ZIP changed: '+label)
        with zipfile.ZipFile(ROOT/info['path']) as z:
            if len(set(z.namelist()))!=len(z.namelist()) or any('/' in n for n in z.namelist()): raise ValueError('flat package required')
            blobs[label]={n:z.read(n) for n in z.namelist()}
    base=blobs['C0']; base_pins={n:digest(v) for n,v in base.items()}
    result={'C0':dict(members=base_pins)}
    target=ROOT/'checkpoints/2026-10-20_reward-r1-main'
    target.mkdir(exist_ok=True)
    for label,path in certs.items():
        cert=read(path); weight=(path.parent/cert['checkpoint']).resolve()
        if not weight.is_relative_to(path.parent.resolve()) or sha(weight)!=cert['sha256']:
            raise ValueError('certificate checkpoint differs')
        if any(cert.get(k) is not True for k in ('cpu_load','all_finite','full_state_dict_checked','changed_from_initial','bound_before_cpu_scores','normal_shutdown')):
            raise ValueError('candidate native proof missing')
        if cert['initial_weight_sha256']!=base_pins['model.pth'] or cert['model_config_sha256']!=base_pins['model_config.json'] or cert['agent_config_sha256']!=base_pins['agent_config.json']:
            raise ValueError('C0 model/config mismatch')
        if cert['optimizer_updates']<1000 or cert['epoch']<3 or cert['completed_matches']<16 or not 0<=cert['selected_elapsed_seconds']<=10800:
            raise ValueError('candidate minimum/deadline mismatch')
        data=dict(base)
        if label in ('R0','R1'):
            data['model.pth']=weight.read_bytes()
            metadata=dict(status='passed',sha256=cert['sha256'],epoch=cert['epoch'],optimizer_updates=cert['optimizer_updates'],source_certificate_sha256=sha(path))
            data['checkpoint.json']=(json.dumps(metadata,sort_keys=True,indent=2)+'\n').encode()
            copy_to=target/(label+'_Learner-'+str(cert['epoch'])+'.pth')
            if copy_to.exists() and sha(copy_to)!=cert['sha256']: raise ValueError('refuse overwrite of checkpoint copy')
            if not copy_to.exists(): shutil.copyfile(weight,copy_to)
            if sha(copy_to)!=cert['sha256']: raise ValueError('checkpoint copy mismatch')
        else:
            data=blobs[label]
        if any(data[n]!=v for n,v in base.items() if n not in ('model.pth','checkpoint.json')) or set(data)!=set(base) or digest(data['model.pth'])!=cert['sha256']:
            raise ValueError('only model/metadata replacement allowed')
        result[label]=dict(members={n:digest(v) for n,v in data.items()},certificate=cert,
            certificate_sha256=sha(path),checkpoint_json=data['checkpoint.json'].decode())
    return result


def cards():
    path=PLAN/'cards.csv'
    if sha(path)!='595255775e21a357d35dcbdd0a05421ac3c9dbdbadea666cf31cbd58360f170a': raise ValueError('1770 fixed cards changed')
    rows=list(csv.DictReader(path.open(newline='')))
    orders=[('C0','R0','R1'),('R0','R1','C0'),('R1','C0','R0'),('C0','R1','R0'),('R1','R0','C0'),('R0','C0','R1')]
    smoke=[]
    for i,(op,color) in enumerate((op,c) for op in ('H4','C0','A25','B26') for c in ('Red','Blue')):
        for pos,v in enumerate(orders[i%6],1):
            smoke.append(dict(stage='cpu_smoke',seed=26110101,opponent=op,color=color,variant=v,
                block=f'cpu_smoke_26110101_{op}_{color}',position=pos))
    normalized=[]
    for row in smoke+rows:
        row=dict(row,seed=int(row['seed']),position=int(row['position']))
        row.update(track='R1',role='cold_fixed_policy',block_id=row['block'],block_size=3,card_id=row['block']+'_'+row['variant'])
        normalized.append(row)
    save(HERE/'cards.json',normalized)
    jobs=[]
    for phase,selected in [('cpu_smoke',normalized[:24]),
        ('exploration_primary',[r for r in normalized[24:] if r['stage']=='exploration' and r['opponent'] in ('H4','C0')]),
        ('exploration_extra',[r for r in normalized[24:] if r['stage']=='exploration' and r['opponent'] not in ('H4','C0')]),
        ('confirmation_primary',[r for r in normalized[24:] if r['stage']=='confirmation' and r['opponent'] in ('H4','C0')]),
        ('confirmation_extra',[r for r in normalized[24:] if r['stage']=='confirmation' and r['opponent'] not in ('H4','C0')])]:
        groups=[selected[i:i+3] for i in range(0,len(selected),3)]
        schedule=[[groups[0]]]+[groups[i:i+2] for i in range(1,len(groups),2)]
        for i,group in enumerate(schedule,1):
            requires=[] if phase=='cpu_smoke' and i==1 else ([phase+'_001'] if i>1 else [])
            jobs.append(dict(id=phase+f'_{i:03d}',job=i,phase=phase,blocks=group,requires=requires,
                stage_prerequisites={'cpu_smoke':[], 'exploration_primary':['cpu_smoke_all','budget_feasible'],
                'exploration_extra':['exploration_primary_passed'],'confirmation_primary':['exploration_all_passed'],
                'confirmation_extra':['confirmation_primary_passed']}[phase],
                output_lease_bytes=(256*1024**2*sum(map(len,group)))//24 if phase=='cpu_smoke' else
                    ((5*1024**3-256*1024**2)*sum(map(len,group)))//1770,
                execution_connected=phase=='cpu_smoke' and i==1))
    save(HERE/'jobs.json',jobs)
    return normalized,jobs


def main():
    if (HERE/'job01/execution.json').exists(): raise ValueError('allocated run is frozen')
    completed,certs=certificates(); design=read(PLAN/'comparison_spec.json')
    bound=packages(design,certs)
    binding=dict(packages=bound,c0_members=bound['C0']['members'],trained={k:v for k,v in bound.items() if k!='C0'},
        main_completion_sha256=sha(FINAL/'completion.json'),cards_sha256=sha(PLAN/'cards.csv'),
        scope='fixed R0/R1/C0; no GPU/CPU launch or score selection')
    binding['binding_sha256']=digest(json.dumps(binding,sort_keys=True).encode())
    save(HERE/'binding.json',binding)
    save(HERE/'weights_manifest.json',{a:dict(path=f"checkpoints/2026-10-20_reward-r1-main/{a}_Learner-{bound[a]['certificate']['epoch']}.pth",
        sha256=bound[a]['members']['model.pth'],certificate_sha256=bound[a]['certificate_sha256'],
        initial_weight_sha256=bound[a]['certificate']['initial_weight_sha256']) for a in ('R0','R1')})
    all_cards,jobs=cards()
    nb=read(TEMPLATE)
    helpers=next(ast.literal_eval(n.value) for n in ast.parse(nb['cells'][0]['source']).body
        if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='HELPER_FILES' for t in n.targets))
    worker=helpers['pool_worker.py']
    worker=replace(worker,"    construction=[0.]","    construction=[0.];factory_seconds={}")
    worker=replace(worker,"    op=card['opponent'];oppackage=", "    op='FrozenL50' if card['opponent'] in ('C0','A25','B26') else card['opponent'];oppackage=")
    worker=replace(worker,"    packages=['PoolFocal']+([oppackage] if op!='BenchMark' else [])", "    packages=['PoolFocal',oppackage]")
    worker=replace(worker,'wrap=adapter and package==\'PoolOpponent\',**kwargs):',"wrap=adapter and package=='PoolOpponent',label=package,**kwargs):")
    worker=replace(worker,'            finally: construction[0]+=time.perf_counter()-started',
        '            finally:\n                elapsed=time.perf_counter()-started;construction[0]+=elapsed\n                factory_seconds.setdefault(label,[]).append(elapsed)')
    worker=replace(worker,'            includes_first_model_load=True,model_warmup=False,streams=streams,initial_rng=initial_rng,final_rng=rng(),',
        '            includes_first_model_load=True,model_warmup=False,factory_seconds_by_package=factory_seconds,streams=streams,initial_rng=initial_rng,final_rng=rng(),')
    helpers['pool_worker.py']=worker
    checker=helpers['check_block.py']
    start=checker.index("    for color in ('Red','Blue'):\n        times=m['conservative_team_seconds']")
    end=checker.index("    if m['torch_threads']",start)
    checker=checker[:start]+"    from cold_gate import verify as verify_cold\n    save(dest/'timing_gate.json',verify_cold(m))\n"+checker[end:]
    checker=replace(checker,"if card['opponent']=='FrozenL50':", "if card['opponent'] in ('FrozenL50','C0','A25','B26'):")
    helpers['check_block.py']=checker
    helpers['check_result.py']=(ROOT/'experiments/2026-10-19_reward-probe/runtime/check_result.py').read_text()
    for name in ('cold_gate.py','projection.py','run_cpu.py'):
        helpers[name]=(HERE/name).read_text()
    runtime=HERE/'runtime';runtime.mkdir(exist_ok=True)
    for name,source in helpers.items(): (runtime/name).write_text(source)
    spec=copy.deepcopy(read(ROOT/'experiments/2026-10-17_cpu-timing-resume/campaign.json'))
    if spec['l50_files']!=bound['C0']['members']: raise ValueError('restored C0 runtime/package differs')
    with zipfile.ZipFile(ROOT/design['archives']['H4']['path']) as z:
        h4_pins={n:digest(z.read(n)) for n in z.namelist()}
    if spec['archives']['H4']['members']!=h4_pins:
        raise ValueError('runtime H4 differs from fixed comparison archive')
    spec.update(cpu_binding=binding,phase='R1_cpu_fair_preparation',jobs=jobs,
        helpers_sha256={n:digest(s.encode()) for n,s in helpers.items()},
        kernel_inputs=['masahirotatsuta/defence-ai226','masahirotatsuta/defence-ai270','masahirotatsuta/defence-ai294'],
        original_stage_started_utc=None,planned_matches=24,planned_full_matches=24,planned_cards=24,
        new_planned_matches=3,performance_cards=1770,max_parallel=1,prior_output_bytes=0,
        preimplementation_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        preregistration_commit=subprocess.check_output(['git','log','-1','--format=%H','--',str(PLAN/'cards.csv')],cwd=ROOT,text=True).strip(),
        status='prepared_not_started',monitor_hours=8,performance_samples_added=0,
        gpu_recovery_inventory_sha256=completed['archive_inventory_sha256'],
        primary='C0/R0/R1 cold CPU smoke only; performance samples zero',seeds=[26110101],
        allowed_max_parallel=5,output_cap_bytes=5*1024**3,
        monitoring_hook='on entering native monitoring, inspect latest patch results in ~/Downloads; do not rescan unchanged files',
        performance_execution_connected=False,remaining_smoke_requires_first_api_audit=True)
    spec['campaign_id']='r1_cpu_'+digest(json.dumps(spec,sort_keys=True).encode())[:20]
    job=dict(jobs[0],run_prefix='r1_cpu_smoke_001_',notebook='kaggle_nb/notebooks/reward_r1_cpu_first.ipynb')
    spec['jobs'][0]=job
    save(HERE/'campaign.json',spec)
    first=nb['cells'][0]['source'];first=first[first.index('import hashlib, json, os, shutil, sys, time, uuid, zipfile'):]
    first=replace(first,'STARTED=time.monotonic()', 'sys.dont_write_bytecode=True\nSTARTED=time.monotonic()')
    first=replace(first,"stage_started_utc=SPEC['original_stage_started_utc']",'stage_started_utc=datetime.now(timezone.utc).isoformat()')
    first=first.replace('STARTED+14400','STARTED+28800')
    first='\n'.join(s for s in first.splitlines() if not s.startswith('DEADLINE=min('))+'\n'
    first=first.replace('Timing resume','R0/R1 CPU first triple').replace('C0/A/B cold診断。','C0/R0/R1 cold診断。')
    second=nb['cells'][1]['source']
    second=replace(second,"run([sys.executable,str(HELPERS/'restore_runtime.py')", "run([sys.executable,'-B',str(HELPERS/'restore_runtime.py')")
    start=second.index("    run([PY,str(HELPERS/'check_output.py'),'prerequisites'")
    end=second.index("    state['status']='ready'",start)
    second=second[:start]+second[end:]
    third="""assert state['status']=='ready'
try:
    run([PY,'-B',str(HELPERS/'run_cpu.py'),str(OUT/'run'),str(REPO),str(OUT/'campaign.json'),str(OUT/'job.json'),str(DEADLINE)],
        OUT/'compare.log',timeout=6000,deadline=DEADLINE,cwd=REPO,env=env)
    assert read(OUT/'run/summary.json')['status']=='complete_pending_api_recovery'
    state['status']='native_complete_pending_api_recovery'
except BaseException as exc:
    state.update(status='failed',reason=str(exc));raise
finally:save(OUT/'summary.json',state)
"""
    fourth="""inventory={str(p.relative_to(OUT)):dict(bytes=p.stat().st_size,sha256=sha(p)) for p in OUT.rglob('*') if p.is_file() and p.name not in ('evidence_inventory.json','completion.json')}
save(OUT/'evidence_inventory.json',inventory)
save(OUT/'completion.json',dict(status=state['status'],inventory_sha256=sha(OUT/'evidence_inventory.json'),campaign_id=SPEC['campaign_id'],performance_samples_added=0))
print('CPU first triple finished; API/all-output recovery required:',OUT,flush=True)
"""
    # 失敗時にも全出力inventoryを保存。第3セル失敗後に第4セルが走ると仮定しない。
    first=first.replace('finally: save(OUT/\'summary.json\',state)',"finally:\n    save(OUT/'summary.json',state)\n    "+fourth.split("print(")[0].replace('\n','\n    ').rstrip())
    for phase in ('second','third'):
        value=second if phase=='second' else third
        value=value.replace("finally: save(OUT/'summary.json',state)","finally:save(OUT/'summary.json',state)")
        value=replace(value,"finally:save(OUT/'summary.json',state)","finally:\n    save(OUT/'summary.json',state)\n    "+fourth.split("print(")[0].replace('\n','\n    ').rstrip())
        if phase=='second':second=value
        else:third=value
    cells=[f'RECOVERY_GATES={{}}\nSPEC={spec!r}\nJOB={job!r}\nHELPER_FILES={helpers!r}\n'+first,second,third,fourth]
    for s in cells:ast.parse(s,feature_version=(3,10))
    notebook=dict(nbformat=4,nbformat_minor=5,metadata=nb['metadata'],cells=[dict(cell_type='code',id='r1-cpu-'+str(i),metadata={},execution_count=None,outputs=[],source=s) for i,s in enumerate(cells)])
    save(ROOT/job['notebook'],notebook)
    save(HERE/'build_manifest.json',dict(campaign_sha256=sha(HERE/'campaign.json'),binding_sha256=sha(HERE/'binding.json'),
        weights_manifest_sha256=sha(HERE/'weights_manifest.json'),
        cards_sha256=sha(HERE/'cards.json'),jobs_sha256=sha(HERE/'jobs.json'),notebook_sha256=sha(ROOT/job['notebook']),
        template_sha256=sha(TEMPLATE),sources_sha256={p.name:sha(p) for p in HERE.glob('*.py')},
        native_runs=0,api_posts=0,local_model_loads=0))
    print('Prepared: fixed candidates; 24 smoke + unchanged 1770 performance cards; first 3-match Notebook; no launch.')


if __name__=='__main__':main()
