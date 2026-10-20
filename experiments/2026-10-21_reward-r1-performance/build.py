"""診断済みruntimeを保持し、固定1770カードの接続計画を作る。通信/MLなし。"""
import ast
import copy
import json
import shutil
from common import HERE,ROOT,read,save,sha

BASE=ROOT/'experiments/2026-10-20_reward-r1-cpu12-retry1'
REVIEW=ROOT/'experiments/2026-10-20_reward-r1-cpu12-review'
PHASES=('exploration_primary','exploration_extra','confirmation_primary','confirmation_extra')


def build():
    proof=read(REVIEW/'completion.json');review=read(REVIEW/'resource_review.json')
    assert proof['verified_matches']==12 and proof['errors']==0 and review['resource_primary_scenarios_fit']
    assert proof['resource_review_sha256']==sha(REVIEW/'resource_review.json')
    assert proof['recovery_report_sha256']==sha(BASE/'job01/recovery_report.json')
    assert proof['archive_inventory_sha256']==sha(BASE/'job01/recovered/inventory.json')
    old=read(BASE/'campaign.json');spec=copy.deepcopy(old)
    assert old['prior_cpu_completion_sha256']==sha(ROOT/'experiments/2026-10-20_reward-r1-cpu-completion/completion.json')
    estimates={j['job_id']:j for j in read(REVIEW/'job_estimates_x125.json')['jobs']}
    jobs=[]
    for i,oldjob in enumerate(old['jobs'][1:],1):
        job=copy.deepcopy(oldjob);estimate=estimates[job['id']]
        job.update(job=i,execution_connected=True,all_raw_lease_bytes=estimate['projected_all_raw_bytes'],
            output_lease_bytes=estimate['projected_all_raw_bytes']-1024**2,
            projected_seconds=estimate['projected_seconds'])
        jobs.append(job)
    assert len(jobs)==152 and sum(sum(map(len,j['blocks'])) for j in jobs)==1770
    spec.update(campaign_id='r1_performance_20261021',jobs=jobs,max_parallel=5,
        performance_execution_connected=True,performance_released=True,
        new_planned_matches=1770,planned_matches=1770,planned_full_matches=1770,planned_cards=1770,
        phase='R1_cpu_performance',primary='fixed seed paired R1-R0 and R1-C0',
        resource_review_sha256=sha(REVIEW/'resource_review.json'),resource_completion_sha256=sha(REVIEW/'completion.json'))
    shutil.copyfile(HERE/'run_cpu.py',HERE/'runtime/run_cpu.py')
    spec['helpers_sha256']={p.name:sha(p) for p in (HERE/'runtime').iterdir() if p.is_file()}
    for n,pin in old['helpers_sha256'].items():
        if n!='run_cpu.py':assert spec['helpers_sha256'][n]==pin
    spec['resource']=dict(cap_bytes=5*1024**3,baseline_bytes=review['prior_retained_bytes'],
        prior_sources=review['prior_sources'],artifact_zip_bytes=review['artifact_zip_bytes'],
        future_zip_evidence_reserve_bytes=review['future_zip_evidence_reserve_bytes'],
        retry_evidence_reserve_bytes=review['retry_evidence_reserve_bytes'],
        time_caps_seconds=dict(exploration=86400,confirmation=172800),free_disk_bytes=10*1024**3,
        original_forecast_bytes=review['scenarios'][1]['total_retained_bytes'],api_reserve_per_attempt_bytes=1024**2)
    spec['archived_input_proofs']={spec['kernel_inputs'][0]:[dict(suffix='/bundle_manifest.json',sha256=spec['bundle_manifest_sha256'])]}
    for ref,directory in (
        (spec['kernel_inputs'][1],'2026-10-17_gpu-pool-main'),
        (spec['kernel_inputs'][2],'2026-10-20_reward-r1-main-retry2'),
        (spec['kernel_inputs'][3],'2026-10-20_reward-r1-cpu-first')):
        archive=ROOT/'experiments'/directory/'job01/recovered';native,=(archive/'files').iterdir()
        archived=archive/('archive_inventory.json' if ref==spec['kernel_inputs'][1] else 'inventory.json')
        entries=read(archived)
        if ref==spec['kernel_inputs'][1]:
            gpu_proof=read(ROOT/'experiments/2026-10-17_gpu-main-recovery/completion.json')
            assert gpu_proof['status']=='complete' and sha(archived)==gpu_proof['archive_inventory_sha256']
        pins=[]
        for name in (('inventory.json',) if ref==spec['kernel_inputs'][1] else ('completion.json','evidence_inventory.json')):
            source=native/name;relative=str(source.relative_to(archive))
            assert sha(source)==entries[relative]['sha256']
            pins.append(dict(file_name=str(source.relative_to(archive/'files')),sha256=sha(source),bytes=source.stat().st_size))
        spec['archived_input_proofs'][ref]=pins
    save(HERE/'campaign.json',spec)
    save(HERE/'build_manifest.json',dict(campaign_sha256=sha(HERE/'campaign.json'),
        sources_sha256={p.name:sha(p) for p in HERE.glob('*.py')},
        helpers_sha256=spec['helpers_sha256'],base_notebook_sha256=sha(ROOT/old['jobs'][0]['notebook']),
        comparison_sha256=sha(ROOT/'experiments/2026-10-19_reward-r1/compare_scores.py')))
    print('Connected 152 jobs / unchanged 1770 cards; stage/first-triple/resource checks required for every POST')


def notebook(spec,job,release,dest):
    nb=read(ROOT/'kaggle_nb/notebooks/reward_r1_cpu12_resource_retry1.ipynb')
    slim=copy.deepcopy(spec);slim['jobs']=[job];slim['release']=release
    # Prior inventories are local resource evidence, not runtime dependencies.
    slim['resource'].pop('prior_sources')
    first=nb['cells'][0]['source']
    first=first.replace("    assert set(RECOVERY_GATES)=={str(n) for n in JOB['requires']}, '前段のAPI原本回収後にrelease_job.pyで解除してください'",
        "    assert RECOVERY_GATES==SPEC['release']['recovery_gates']\n    assert SPEC['release']['stage_gate_passed'] and SPEC['release']['first_triple_gate_passed'] and SPEC['release']['resource_reserved']\n    save(OUT/'release.json',SPEC['release'])")
    first=first.replace("    assert RECOVERY_GATES == {'cpu_smoke_001':gate}","    assert RECOVERY_GATES['cpu_smoke_001'] == gate")
    helpers={p.name:p.read_text() for p in (HERE/'runtime').iterdir() if p.is_file()}
    lines=first.splitlines(keepends=True);edits=[]
    values=dict(SPEC=slim,JOB=job,HELPER_FILES=helpers,RECOVERY_GATES=release['recovery_gates'])
    for node in ast.parse(first).body:
        if isinstance(node,ast.Assign) and isinstance(node.targets[0],ast.Name) and node.targets[0].id in values:
            name=node.targets[0].id;edits.append((node.lineno-1,node.end_lineno,name+' = '+repr(values[name])+'\n'))
    for a,b,s in sorted(edits,reverse=True):lines[a:b]=[s]
    nb['cells'][0]['source']=''.join(lines)
    nb['cells'][0]['source']=nb['cells'][0]['source'].replace('STARTED=time.monotonic(); DEADLINE=STARTED+28800',
        "STARTED=time.monotonic(); DEADLINE=min(STARTED+28800,STARTED+max(0,(datetime.fromisoformat(SPEC['release']['stage_deadline_utc'])-datetime.now(timezone.utc)).total_seconds()))")
    nb['cells'][3]['source']=nb['cells'][3]['source'].replace('CPU12 resource finished','R1 performance job finished')
    for cell in nb['cells']:ast.parse(cell['source'],feature_version=(3,10))
    save(dest/'notebook.ipynb',nb);save(dest/'spec.json',slim);save(dest/'release.json',release)
    return slim


if __name__=='__main__':build()
