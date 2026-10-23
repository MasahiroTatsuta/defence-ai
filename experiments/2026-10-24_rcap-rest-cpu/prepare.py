"""先行全原票の再監査・未実行10カード・全将来予算を固定する。"""
import ast
import copy
from datetime import datetime,timezone,timedelta
from pathlib import Path
import subprocess
import sys
import time
from common import HERE,ROOT,read,save,sha

FIRST=ROOT/'experiments/2026-10-23_rcap-first-cpu'


def inherit():
    from audit import inventory
    from recover import codes
    done=read(FIRST/'completion.json');state=read(FIRST/'state.json')
    assert done['status']=='initial_four_cpu_and_lossless_recording_verified' and done['verified_matches']==4
    assert done['state_sha256']==sha(FIRST/'state.json') and state['status']=='complete' and not state['active_attempts']
    assert done['same_policy_normal_detail_exact'] and done['nn_behavior_tolerance']==0 and done['expanded_range_actual_shots']==15
    gates={};checks=[]
    for identity,key in [('comparison_first','comparison_initial'),('neutrality','neutrality_initial')]:
        item=state['jobs'][identity];attempt=FIRST/item['accepted_attempt'];archive=attempt/'job01/recovered';inv=inventory(archive)
        report=read(attempt/'job01/recovery_report.json');assert sha(attempt/'job01/recovery_report.json')==item['accepted_report_sha256']
        assert read(archive/'status.json')['status']=='complete' and codes(read(archive/'notebook.ipynb'))==codes(read(attempt/'notebook.ipynb'))
        spec=read(attempt/'spec.json');meta=read(archive/'metadata.json');release=read(attempt/'release.json')
        assert meta['currentVersionNumber']==1 and meta['isPrivate'] and all(meta[k] is False for k in ('enableGpu','enableTpu','enableInternet'))
        assert meta['dockerImage']==spec['docker_image'] and set(meta['kernelDataSources'])==set(spec['kernel_inputs']+[r['kernel_ref'] for r in release['gates'].values()])
        root,=(archive/'files').iterdir();receipt=read(root/'native_receipt.json')
        assert sha(root/'evidence_inventory.json')==receipt['inventory_sha256']
        for name,pin in read(root/'evidence_inventory.json').items():
            f=root/name;assert f.stat().st_size==pin['bytes'] and sha(f)==pin['sha256'],name
        output=HERE/'inherited_checks'/(identity+'_'+str(time.time_ns())+'.json');output.parent.mkdir(exist_ok=True)
        job=read(attempt/'job.json');kind='comparison' if identity=='comparison_first' else 'neutrality'
        subprocess.run([sys.executable,'-B',str(root/'implementation/checks.py'),'--kind',kind,'--left',str(root/'run'/job['cards'][0]['card_id']),'--right',str(root/'run'/job['cards'][1]['card_id']),'--out',str(output)],check=True,cwd=ROOT)
        assert read(output)==read(root/'run/native_checks.json')==read(attempt/'independent_checks.json')
        program="import sys;from pathlib import Path;sys.path.insert(0,sys.argv[1]);from compress_records import verify;assert verify(Path(sys.argv[2]))['status']=='passed'"
        subprocess.run([sys.executable,'-B','-c',program,str(root/'implementation'),str(root/'run')],check=True)
        gates[key]=dict(status=report['status'],job_id=identity,kernel_ref=report['kernel_ref'],receipt_sha256=report['receipt_sha256'],report_sha256=sha(attempt/'job01/recovery_report.json'),candidate_zip_sha256=report['candidate_zip_sha256'],native_checks_sha256=sha(root/'run/native_checks.json'))
        checks.append(dict(job_id=identity,raw_files=len(inv),raw_bytes=sum(v['bytes'] for v in inv.values()),inventory_sha256=sha(archive/'inventory.json'),independent_check_file=str(output.relative_to(HERE)),independent_check_sha256=sha(output)))
    package=read(HERE/'package.json');assert sha(ROOT/package['path'])==sha(package['desktop_path'])==package['zip_sha256']
    save(HERE/'inherited_gate.json',dict(status='passed',completion_sha256=sha(FIRST/'completion.json'),source_commit='5009b997',verified_matches=4,gates=gates,checks=checks,originals_modified=False))
    return gates,done


def main():
    if (HERE/'state.json').exists():raise ValueError('preserve launched stage')
    gates,done=inherit();original=read(FIRST/'campaign.json');plan=read(FIRST/'implementation/plan.json');cards=[];jobs=[]
    for seed in (26400000,26400001,26400002):
        for color_index,color in enumerate(('Red','Blue')):
            if (seed,color)==(26400000,'Red'):continue
            number=len(jobs)+1;identity='rest_%03d'%number;block=f'range_{seed}_B26_{color}'
            order=['F','Rcap'] if (seed-26400000+color_index)%2==0 else ['Rcap','F']
            group=[dict(card_id=block+'_'+v,block_id=block,pair_id=block,color=color,opponent='B26',seed=seed,variant=v,measurement='baseline',position=i,job_id=identity,phase='diagnostic',stage='range_remaining') for i,v in enumerate(order,1)]
            cards+=group;jobs.append(dict(job=number,id=identity,requires=[],run_prefix='range_'+identity+'_',cards=group,output_lease_bytes=32*1024**2,all_raw_lease_bytes=34*1024**2))
    if not (HERE/'stage_clock.json').exists():
        now=datetime.now(timezone.utc);save(HERE/'stage_clock.json',dict(started_utc=now.isoformat(),deadline_utc=(now+timedelta(hours=4)).isoformat(),new_stage=True,old_stage_clock_modified=False))
    future=original['budget']['performance_future_forecast_bytes']+original['budget']['final_zip_future_reserved_bytes']
    plan.update(cards=cards,stage_clock=read(HERE/'stage_clock.json'),planned_matches=10,remaining_of_14=0,inherited_verified_matches=4,
        minimum_reservations=dict(baseline=done['all_retained_plus_existing_and_new_candidate_zips_bytes'],candidate_copies=0,future=future,retry=128*1024**2))
    save(HERE/'implementation/plan.json',plan)
    changed=[]
    for name,pin in read(FIRST/'implementation/build_manifest.json')['files'].items():
        if sha(HERE/'implementation'/name)!=pin:changed.append(name)
    assert set(changed)=={'contract.py','build/runtime/contract.py','checks.py','run.py','plan.json'}
    save(HERE/'implementation/source_lineage.json',dict(inherited_build_sha256=sha(FIRST/'implementation/build_manifest.json'),inherited_source_commit='5009b997',changed_files=changed,
        unchanged_worker_hooks_zip_compressor=True,changes='remaining fixed card allowlist; fresh pair runner and post-match parent wall; focal color scores; same-source NN/worker/recording'))
    files=[p for p in (HERE/'implementation').rglob('*') if p.is_file() and p.name!='build_manifest.json' and '__pycache__' not in p.parts and p.suffix!='.pyc']
    runtime=HERE/'implementation/build/runtime'
    manifest=dict(files={str(p.relative_to(HERE/'implementation')):sha(p) for p in files},runtime_files=sorted(p.name for p in runtime.iterdir() if p.is_file()))
    save(HERE/'implementation/build_manifest.json',manifest)
    spec=copy.deepcopy(original);clock=plan['stage_clock']
    spec.update(campaign_id='rcap_remaining_20261024',jobs=jobs,authorized_job_ids=[j['id'] for j in jobs],planned_matches=10,
        normal_parallel=2,self_live_max=3,inherited_input_gates=gates,inherited_gate_sha256=sha(HERE/'inherited_gate.json'),
        implementation_files={n:sha(HERE/'implementation'/n) for n in list(manifest['files'])+['build_manifest.json']},implementation_build_sha256=sha(HERE/'implementation/build_manifest.json'),plan_sha256=sha(HERE/'implementation/plan.json'),
        stage_deadline_utc=clock['deadline_utc'],original_stage_started_utc=clock['started_utc'],
        budget=dict(baseline_retained_bytes=done['all_retained_plus_existing_and_new_candidate_zips_bytes'],new_zip_bytes=0,retry_reserved_bytes=128*1024**2,future_reserved_bytes=future,
            performance_future_forecast_bytes=original['budget']['performance_future_forecast_bytes'],final_zip_future_reserved_bytes=128*1024**2,cap_bytes=5*1024**3,min_free_bytes=12*1024**3),
        user_authorization='remaining ten fixed Rcap diagnostics plus resource gate; execute/fix/same-condition retry/full recovery; no performance520, GPU, training, adoption or submission')
    save(HERE/'campaign.json',spec)
    save(HERE/'build_manifest.json',dict(campaign_sha256=sha(HERE/'campaign.json'),sources_sha256={p.name:sha(p) for p in HERE.glob('*.py') if p.name!='bootstrap.py'},implementation_files=spec['implementation_files']))
    print(dict(cards=10,pairs=5,normal_parallel=2,deadline=clock['deadline_utc'],inherited_verified=4))


if __name__=='__main__':main()
