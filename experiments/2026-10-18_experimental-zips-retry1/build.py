"""CPU最終実ZIP検査: A1→A6/B1→B6。強さの採用とは別。"""
import ast
import hashlib
from pathlib import Path
from pool_data import read,save,sha
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]

def build():
    assert not list(HERE.glob('job*/execution.json')),'freeze after allocation'
    source=ROOT/'experiments/2026-10-17_cpu-timing-resume'
    base=read(source/'campaign.json');spec=dict(base)
    packages=read(HERE/'packages.json');templates=read(HERE/'templates.json')
    nb=read(ROOT/base['jobs'][0]['notebook'])
    helpers=next(ast.literal_eval(n.value) for n in ast.parse(nb['cells'][0]['source']).body if isinstance(n,ast.Assign) and any(isinstance(t,ast.Name) and t.id=='HELPER_FILES' for t in n.targets))
    # Keep only base evidence/runtime and exact NN validity checker; no native-control observer.
    names=['evidence.py','artifacts.py','distribution.py','runtime.py','restore_runtime.py','check_runtime.py',
           'candidate_agent.py','static_mask.py','check_result.py','logits_check.py','nn_tree.py']
    helpers={n:helpers[n] for n in names}
    native=['pool_data.py','zip_worker.py','zip_setup.py','zip_run.py','check_output.py','zip_verify_match.py']
    helpers.update({n:(HERE/n).read_text() for n in native})
    schedules={}
    for arm in ('A','B'):
        schedules[arm]=[dict(card_id=f'{arm}_{i+1:02d}_{op.replace("/","-")}_{color}',condition=f'{arm}_'+op,
            agent='FinalAgent',opponent=op,color=color,seed=26101890)
            for i,(op,color) in enumerate([(op,c) for op in ('H4','FinalL50','Agents/BenchMark') for c in ('Red','Blue')]+[('MirrorAgent','Red')])]
    jobs=[]
    for number,arm,schedule,requires in [(1,'A',schedules['A'][:1],[]),(2,'A',schedules['A'][1:],[1]),
                                       (3,'B',schedules['B'][:1],[1]),(4,'B',schedules['B'][1:],[3])]:
        jobs.append(dict(job=number,arm=arm,requires=requires,schedule=schedule,
            notebook=f'kaggle_nb/notebooks/experimental_zip_retry1_j{number:02d}.ipynb',
            run_prefix=f'experimental_zip_retry1_j{number:02d}_',output_lease_bytes=192*1024**2))
    spec.update(phase='experimental_actual_zip',jobs=jobs,packages=packages,planned_matches=14,planned_full_matches=14,
        planned_cards=14,performance_samples_added=0,performance_verified=False,submitted=False,max_parallel=2,
        kernel_inputs=['masahirotatsuta/defence-ai226','masahirotatsuta/defence-ai270'],
        helpers_sha256={n:hashlib.sha256(s.encode()).hexdigest() for n,s in helpers.items()},
        preimplementation_commit='f8d3808c',user_authorization='continue until some submission ZIP; experimental A/B with compatibility checks',
        timing_failure_retained=True,old_eighteen_matches_added=0)
    spec['campaign_id']='experimental_zip_'+hashlib.sha256(str(spec).encode()).hexdigest()[:20]
    save(HERE/'campaign.json',spec);save(HERE/'cpu_binding.json',spec['cpu_binding'])
    hashes={}
    for job in jobs:
        cells=['RECOVERY_GATES = {}\n'+f'SPEC = {spec!r}\nJOB = {job!r}\nHELPER_FILES = {helpers!r}\n'+templates['first']]+[templates[k] for k in ('second','third','fourth')]
        for s in cells:ast.parse(s)
        output=dict(nbformat=4,nbformat_minor=5,metadata=nb['metadata'],cells=[dict(cell_type='code',id=f'cell-{i+1}',metadata={},execution_count=None,outputs=[],source=s) for i,s in enumerate(cells)])
        save(ROOT/job['notebook'],output);hashes[job['notebook']]=sha(ROOT/job['notebook'])
    save(HERE/'build_manifest.json',dict(campaign_sha256=sha(HERE/'campaign.json'),notebooks_sha256=hashes,
        sources_sha256={p.name:sha(p) for p in HERE.glob('*.py') if p.name!='verify_local.py'},
        templates_sha256=sha(HERE/'templates.json'),packages_sha256=sha(HERE/'packages.json')))
    print('Built actual ZIP A1/gated6/B1/gated6, total14 compatibility matches. No native execution.')

if __name__=='__main__':build()
