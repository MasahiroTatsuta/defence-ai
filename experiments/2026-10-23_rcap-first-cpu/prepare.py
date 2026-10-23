"""新Rcap候補と初回4カードを固定。ローカルでモデルはロードしない。"""
import ast
import copy
from datetime import datetime,timezone,timedelta
import hashlib
import json
from pathlib import Path
import shutil
import sys
import zipfile
from common import HERE,ROOT,read,save,sha,stamp


def main():
    if (HERE/'state.json').exists():raise ValueError('preserve already-launched frozen implementation')
    design=ROOT/'experiments/2026-10-23_range-position-design';bindings=read(design/'arm_bindings.json')
    assert read(design/'verification.json')['status']=='passed'
    sys.path.insert(0,str(HERE/'implementation'))
    from range_package import template,write_zip,changed_config,inspect_zip
    source=ROOT/bindings['frozen_R0']['path'];assert sha(source)==bindings['frozen_R0']['zip_sha256']
    header=template(source)
    with zipfile.ZipFile(source) as archive:members={n:archive.read(n) for n in archive.namelist()}
    original_agent_config=json.loads(members['agent_config.json'])
    for name in ('agent_config.json','config.json'):members[name]=changed_config(members[name])
    assert {n:hashlib.sha256(raw).hexdigest() for n,raw in members.items()}==bindings['Rcap']['expected_members_sha256']
    candidate=ROOT/'submissions/learnerr0_rcap1p0_e30_20261023_experimental.zip'
    if not candidate.exists():write_zip(candidate,members,header)
    proof=inspect_zip(candidate,bindings['Rcap']['expected_members_sha256']);assert proof['zip_bytes']<64_000_000
    desktop=Path.home()/'Desktop'/candidate.name
    if desktop.exists():assert sha(desktop)==sha(candidate)
    else:shutil.copy2(candidate,desktop)
    save(HERE/'package.json',dict(**proof,path=str(candidate.relative_to(ROOT)),desktop_path=str(desktop),source_zip_sha256=sha(source),status='experimental_static_only_not_cpu_verified',source_weight_sha256=bindings['frozen_R0']['model_sha256']))
    runtime=HERE/'implementation/build/runtime'
    for name in ('contract.py','range_package.py','compress_records.py','factory_probe.py'):
        shutil.copyfile(HERE/'implementation'/name,runtime/name)
    old=ROOT/'experiments/2026-10-22_r0-detail-first/implementation'
    worker=(old/'build/runtime/pool_worker.py').read_text();needle="module=importlib.import_module(package);factory=module.getUserPolicy"
    assert worker.count(needle)==1
    worker=worker.replace(needle,"module=importlib.import_module(package)\n        from factory_probe import install as observe_config\n        observe_config(module,package,dest,spec['projection'][package],Path(package))\n        factory=module.getUserPolicy")
    (runtime/'pool_worker.py').write_text(worker)
    neutral=(old/'verify_neutrality.py').read_text()
    needle="'PoolFocal': plan['selected_members']";assert neutral.count(needle)==1
    neutral=neutral.replace(needle,"'PoolFocal': plan['variants'][card['variant']]")
    start=neutral.index('    source, = [c for c in plan[\'source_cases\']')
    end=neutral.index("    return dict(status='passed'",start)
    neutral=neutral[:start]+"    reproduction=dict(status='not_an_original_loss_replay',performance_samples_added=0)\n"+neutral[end:]
    (HERE/'implementation/verify_neutrality.py').write_text(neutral);(runtime/'verify_neutrality.py').write_text(neutral)
    binding=read(old/'binding.json');save(HERE/'implementation/binding.json',binding)
    block='range_26400000_B26_Red'
    cards=[]
    for variant,measurement,job,index in [('F','baseline','comparison_first',1),('Rcap','baseline','comparison_first',2),('Rcap','baseline','neutrality',1),('Rcap','detail','neutrality',2)]:
        identity=block+'_'+(variant if job=='comparison_first' else 'Rcap_neutral_'+measurement)
        cards.append(dict(card_id=identity,block_id=block if job=='comparison_first' else block+'_Rcap_neutral',pair_id=block if job=='comparison_first' else block+'_Rcap_neutral',
            color='Red',opponent='B26',seed=26400000,variant=variant,measurement=measurement,position=index,job_id=job,phase='diagnostic',stage='range_initial'))
    if not (HERE/'stage_clock.json').exists():
        now=datetime.now(timezone.utc);save(HERE/'stage_clock.json',dict(started_utc=now.isoformat(),deadline_utc=(now+timedelta(hours=4)).isoformat()))
    source_plan=read(old/'plan.json')
    design_budget=read(design/'budget_report.json')
    plan=dict(cards=cards,variants=dict(F=bindings['frozen_R0']['members'],Rcap=bindings['Rcap']['expected_members_sha256']),
        agent_configs=dict(F=original_agent_config,Rcap=json.loads(members['agent_config.json'])),
        candidate_zip_sha256=sha(candidate),source_zip_sha256=sha(source),zip_template=header,
        base_files=source_plan['base_files'],h4_members=source_plan['h4_members'],inherited_helpers=source_plan['inherited_helpers'],
        source_design_manifest_sha256=sha(design/'manifest.json'),source_design_spec_sha256=sha(design/'comparison_spec.json'),
        cpu=4,action_seconds=3.,memory_gib=7.5,offline=True,warmup=False,per_match_seconds=1800,per_match_cap_bytes=128*1024**2,
        uncompressed_match_cap_bytes=source_plan['uncompressed_match_cap_bytes'],total_output_cap_bytes=5*1024**3,min_free_bytes=12*1024**3,
        stage_clock=read(HERE/'stage_clock.json'),planned_matches=4,remaining_of_14=10,performance_samples_added=0)
    plan['minimum_reservations']=dict(baseline=design_budget['baseline_retained_bytes'],candidate_copies=2*proof['zip_bytes'],
        future=design_budget['recommended_scenarios']['R']['performance_raw_bytes']+(66+128)*1024**2,retry=128*1024**2)
    save(HERE/'implementation/plan.json',plan)
    # worker sourceは一か所の設定関数側録だけ。Agent/NN/制御ロジックは元source。
    originals=read(old/'build_manifest.json')['files']
    save(HERE/'implementation/source_lineage.json',dict(original_worker_sha256=originals['build/runtime/pool_worker.py'],
        original_mission_hooks_sha256=originals['build/runtime/mission_hooks.py'],original_truth_sha256=originals['build/runtime/mission_truth.py'],
        worker_change='observe actual getUserAgentModelConfig result without replacing the returned object',source_commit='8a6510c4'))
    files=[p for p in (HERE/'implementation').rglob('*') if p.is_file() and p.name!='build_manifest.json']
    for path in files:
        if path.suffix=='.py':ast.parse(path.read_text(),feature_version=(3,10))
    save(HERE/'implementation/build_manifest.json',dict(files={str(p.relative_to(HERE/'implementation')):sha(p) for p in files},runtime_files=sorted(p.name for p in runtime.iterdir() if p.is_file())))
    print(dict(candidate=candidate.name,sha256=sha(candidate),bytes=candidate.stat().st_size,cards=4,deadline=plan['stage_clock']['deadline_utc']))


if __name__=='__main__':main()
