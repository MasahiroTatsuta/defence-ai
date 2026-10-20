"""最大12戦の固定計画とC0参照資源診断Notebookを生成。stdlibのみ。"""
import ast
import copy
from pathlib import Path
import shutil
from shared import HERE,ROOT,read,save,sha
OLD=ROOT/'experiments/2026-10-20_reward-r1-cpu-rest'
BUDGET=ROOT/'experiments/2026-10-20_reward-r1-budget-and-zips'


def build():
    old=read(OLD/'campaign.json');spec=copy.deepcopy(old)
    spec['campaign_id']='r1_cpu12_resource_20261020'
    spec['performance_released']=False
    spec['prior_cpu_completion_sha256']=sha(ROOT/'experiments/2026-10-20_reward-r1-cpu-completion/completion.json')
    spec['resource_plan_source_sha256']=sha(BUDGET/'batch12_proposal.json')
    spec['new_planned_matches']=12
    blocks=[]
    orders=[('C0','R0','R1'),('R0','R1','C0'),('R1','C0','R0'),('C0','R1','R0')]
    for i,(op,color) in enumerate((('H4','Red'),('C0','Blue'),('BenchMark','Red'),('BenchMark','Blue'))):
        block=f'resource_diag_26110102_{op}_{color}'
        blocks.append([dict(stage='resource_diag',seed=26110102,opponent=op,color=color,variant=v,
            block=block,block_id=block,block_size=3,card_id=block+'_'+v,position=p,track='R1',role='cold_fixed_policy') for p,v in enumerate(orders[i],1)])
    job=dict(id='cpu12_resource_001',job=1,phase='resource_diag',blocks=blocks,requires=['cpu_smoke_001'],
        stage_prerequisites=['cpu_smoke_all'],output_lease_bytes=128*1024**2,execution_connected=True,
        notebook='kaggle_nb/notebooks/reward_r1_cpu12_resource_retry1.ipynb',run_prefix='r1_cpu12_resource_')
    jobs=[job]
    for phase in read(BUDGET/'batch12_proposal.json')['phases']:
        for i,groups in enumerate(phase['jobs'],1):
            jobs.append(dict(id=phase['phase']+f'_{i:03d}',job=i,phase=phase['phase'],blocks=groups,
                requires=[phase['phase']+'_001'] if i>1 else [],stage_prerequisites=phase['stage_prerequisites'],
                output_lease_bytes=None,execution_connected=False))
    spec['jobs']=jobs
    runtime=HERE/'runtime';runtime.mkdir(exist_ok=True)
    for n,pin in old['helpers_sha256'].items():
        assert sha(OLD/'runtime'/n)==pin
        shutil.copyfile(OLD/'runtime'/n,runtime/n)
    for name in ('run_cpu.py','c0_reference.py'):shutil.copyfile(HERE/name,runtime/name)
    spec['helpers_sha256']={p.name:sha(p) for p in runtime.iterdir() if p.is_file()}
    save(HERE/'first_gate.json',spec['first_recovery_gate']);save(HERE/'campaign.json',spec)
    save(HERE/'performance_jobs.json',jobs[1:])
    save(HERE/'diagnostic_cards.json',[c for g in blocks for c in g])
    helpers={p.name:p.read_text() for p in runtime.iterdir() if p.is_file()}
    nb=read(ROOT/old['jobs'][1]['notebook']);first=nb['cells'][0]['source']
    start=first.index("    extract_zip(BUNDLE/SPEC['zip_name']")
    end=first.index("    for name,expected in SPEC['archives']['H4']",start)
    first=first[:start]+"    extract_zip(BUNDLE/SPEC['zip_name'],REPO/'SubmissionAgent',SPEC['agent_files'],SPEC['zip_sha256'])\n    from c0_reference import install\n    save(OUT/'c0_reference.json',install('/kaggle/input',REPO/'FinalL50',SPEC))\n"+first[end:]
    first=first.replace('sha(final_zip)',"SPEC['l50_zip_sha256']")
    first=first.replace('CPU remaining smoke','CPU12 resource').replace('の24時間上限','の8時間上限')
    lines=first.splitlines(keepends=True);edits=[]
    values={'RECOVERY_GATES':{'cpu_smoke_001':spec['first_recovery_gate']},'SPEC':spec,'JOB':job,'HELPER_FILES':helpers}
    for node in ast.parse(first).body:
        if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name) and node.targets[0].id in values:
            name=node.targets[0].id;edits.append((node.lineno-1,node.end_lineno,name+' = '+repr(values[name])+'\n'))
    for a,b,text in sorted(edits,reverse=True):lines[a:b]=[text]
    nb['cells'][0]['source']=''.join(lines)
    nb['cells'][2]['source']=nb['cells'][2]['source'].replace('timeout=11100','timeout=21900')
    nb['cells'][3]['source']=nb['cells'][3]['source'].replace('CPU first triple finished','CPU12 resource finished')
    for c in nb['cells']:ast.parse(c['source'],feature_version=(3,10))
    save(ROOT/job['notebook'],nb)
    manifest=dict(campaign_sha256=sha(HERE/'campaign.json'),notebooks_sha256={job['notebook']:sha(ROOT/job['notebook'])},
        sources_sha256={p.name:sha(p) for p in HERE.glob('*.py')},first_gate_sha256=sha(HERE/'first_gate.json'),
        performance_jobs_sha256=sha(HERE/'performance_jobs.json'),performance_released=False)
    save(HERE/'build_manifest.json',manifest)
    print('12 diagnostic cards / 152 unreleased performance jobs / C0 Input reference built')

if __name__=='__main__':build()
