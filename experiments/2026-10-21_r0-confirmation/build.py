"""840固定カードを2者実行器へ接続。今回の起動許可はprimary_001の2戦のみ。"""
import ast
import copy
import math
import shutil
from common import HERE, ROOT, read, save, sha

DESIGN = ROOT/'experiments/2026-10-21_r0-confirmation-design'
BASE = ROOT/'experiments/2026-10-21_reward-r1-performance'
REVIEW = ROOT/'experiments/2026-10-21_reward-r1-performance-review'


def build():
    design_manifest = read(DESIGN/'manifest.json')
    for name,pin in design_manifest['files_sha256'].items():
        assert sha(DESIGN/name)==pin, name
    original = read(BASE/'build_manifest.json')
    assert sha(BASE/'campaign.json')==original['campaign_sha256']
    for name,pin in original['helpers_sha256'].items():
        assert sha(BASE/'runtime'/name)==pin
    terminal = read(REVIEW/'completion.json')
    assert terminal['verified_matches']==240 and terminal['monitor_pids_all_exited'] and terminal['running_or_recovery_pending']==0
    old = read(BASE/'campaign.json')
    spec = copy.deepcopy(old)
    plan = read(DESIGN/'comparison_spec.json')
    assert plan['cards']==840 and plan['variants']==['C0','R0']
    estimates = read(DESIGN/'budget_report.json')
    known = {(v['variant'],v['opponent'],v['color']):v for v in estimates['measured_conditions']}
    fixed = estimates['per_job_fixed_bytes']
    jobs=[]
    for number,item in enumerate(read(DESIGN/'jobs.json'),1):
        blocks=[]
        for pair in item['pairs']:
            blocks.append([dict(c,track='R0',stage='confirmation',block_id=c['pair_id'],block=c['pair_id'],
                block_size=2,role='cold_fixed_policy') for c in pair])
        flat=[c for g in blocks for c in g]
        lease=fixed+sum(math.ceil(known[c['variant'],c['opponent'],c['color']]['max_bytes']*1.25) for c in flat)
        seconds=estimates['per_job_fixed_seconds']+sum(known[c['variant'],c['opponent'],c['color']]['max_seconds']*1.25 for c in flat)
        jobs.append(dict(id=item['job_id'],job=number,phase=item['phase'],track='R0',stage='confirmation',
            blocks=blocks,requires=[],execution_connected=True,first_pair=item['first_pair_full_recovery_gate'],
            all_raw_lease_bytes=lease,output_lease_bytes=lease-1024**2,projected_seconds=seconds))
    assert len(jobs)==73 and sum(sum(map(len,j['blocks'])) for j in jobs)==840
    pins=read(DESIGN/'binding.json')['packages']
    for name in ('C0','R0','A25','B26'):
        assert pins[name]['members']==old['cpu_binding']['packages'][name]['members']
    shutil.copyfile(HERE/'run_cpu.py',HERE/'runtime/run_cpu.py')
    helpers={p.name:sha(p) for p in (HERE/'runtime').iterdir() if p.is_file()}
    for name,pin in original['helpers_sha256'].items():
        if name!='run_cpu.py':assert helpers[name]==pin
    resource=copy.deepcopy(old['resource'])
    resource.update(baseline_bytes=terminal['actual_retained_raw_plus_existing_zips_bytes']-resource['artifact_zip_bytes'],
        time_caps_seconds=dict(confirmation=48*3600),
        original_forecast_bytes=estimates['scenarios'][1]['retained_bytes'])
    for attempt in sorted((BASE/'runs').iterdir()):
        p=attempt/'job01/recovered/inventory.json'
        inv=read(p)
        resource['prior_sources'].append(dict(path=str(p.relative_to(ROOT)),inventory_sha256=sha(p),
            raw_files=len(inv),retained_bytes=sum(v['bytes'] for v in inv.values())+p.stat().st_size))
    assert sum(e['retained_bytes'] for e in resource['prior_sources'])==resource['baseline_bytes']
    spec.update(campaign_id='r0_confirmation_20261021',jobs=jobs,helpers_sha256=helpers,resource=resource,
        max_parallel=5,new_planned_matches=840,planned_matches=840,planned_full_matches=840,planned_cards=840,
        phase='R0_fixed_cpu_confirmation',primary='paired fixed R0-C0; independent match seeds, fixed checkpoints',
        performance_execution_connected=True,performance_released=False,performance_cards=840,
        authorized_job_ids=['primary_001'],authorized_matches=2,
        user_authorization='2026-10-21: connect two-arm runner and fully recover/verify initial two matches only',
        design_manifest_sha256=sha(DESIGN/'manifest.json'),design_spec_sha256=sha(DESIGN/'comparison_spec.json'),
        design_cards_sha256=sha(DESIGN/'cards.csv'),design_binding_sha256=sha(DESIGN/'binding.json'),
        resource_review_sha256=sha(DESIGN/'budget_report.json'),resource_completion_sha256=sha(REVIEW/'completion.json'))
    save(HERE/'campaign.json',spec)
    save(HERE/'build_manifest.json',dict(campaign_sha256=sha(HERE/'campaign.json'),
        sources_sha256={p.name:sha(p) for p in HERE.glob('*.py')},helpers_sha256=helpers,
        comparison_sha256=sha(DESIGN/'evaluate.py'),design_manifest_sha256=sha(DESIGN/'manifest.json'),
        base_manifest_sha256=sha(BASE/'build_manifest.json')))
    print('Connected unchanged 840 cards / 73 jobs; authorized first pair only, remaining 838 held')


def notebook(spec,job,release,dest):
    nb=read(ROOT/'kaggle_nb/notebooks/reward_r1_cpu12_resource_retry1.ipynb')
    slim=copy.deepcopy(spec);slim['jobs']=[job];slim['release']=release
    slim['resource'].pop('prior_sources')
    first=nb['cells'][0]['source']
    first=first.replace("    assert set(RECOVERY_GATES)=={str(n) for n in JOB['requires']}, '前段のAPI原本回収後にrelease_job.pyで解除してください'",
        "    assert RECOVERY_GATES==SPEC['release']['recovery_gates']\n    assert SPEC['release']['stage_gate_passed'] and SPEC['release']['first_pair_gate_passed'] and SPEC['release']['resource_reserved']\n    save(OUT/'release.json',SPEC['release'])")
    first=first.replace("    assert RECOVERY_GATES == {'cpu_smoke_001':gate}","    assert RECOVERY_GATES['cpu_smoke_001'] == gate")
    first=first.replace('STARTED=time.monotonic(); DEADLINE=STARTED+28800',
        "STARTED=time.monotonic(); DEADLINE=min(STARTED+28800,STARTED+max(0,(datetime.fromisoformat(SPEC['release']['stage_deadline_utc'])-datetime.now(timezone.utc)).total_seconds()))")
    first=first.replace('shadow_only=True','shadow_only=False').replace('C0/R0/R1 cold診断。性能加算0。','固定C0/R0ペア。全API回収監査待ち。')
    helpers={p.name:p.read_text() for p in (HERE/'runtime').iterdir() if p.is_file()}
    values=dict(SPEC=slim,JOB=job,HELPER_FILES=helpers,RECOVERY_GATES=release['recovery_gates'])
    lines=first.splitlines(keepends=True);edits=[]
    for node in ast.parse(first).body:
        if isinstance(node,ast.Assign) and getattr(node.targets[0],'id',None) in values:
            name=node.targets[0].id
            edits.append((node.lineno-1,node.end_lineno,name+' = '+repr(values[name])+'\n'))
    for start,end,text in sorted(edits,reverse=True):lines[start:end]=[text]
    nb['cells'][0]['source']=''.join(lines)
    nb['cells'][3]['source']=nb['cells'][3]['source'].replace('CPU12 resource finished','R0 confirmation pair finished')
    for cell in nb['cells']:ast.parse(cell['source'],feature_version=(3,10))
    save(dest/'notebook.ipynb',nb);save(dest/'spec.json',slim);save(dest/'release.json',release)
    return slim


if __name__=='__main__':build()
