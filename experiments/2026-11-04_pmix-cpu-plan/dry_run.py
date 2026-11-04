"""偽重みを一時領域だけに置き、段階の凍結/4セル/全予算を検査。POST/MLなし。"""
import ast,json,subprocess,sys,tempfile,shutil
from unittest.mock import patch
import freeze_final
from pathlib import Path
from common import HERE,ROOT,read,save,sha
from publish_candidates import generate
from freeze_stage import freeze

def main():
    results=[]
    with tempfile.TemporaryDirectory() as tmp:
        tmp=Path(tmp);main=tmp/'synthetic_main';main.mkdir();arms={}
        for arm in ('Ctrain','Pmix'):
            f=main/(arm+'.pth');f.write_bytes(('synthetic fixture only '+arm).encode())
            arms[arm]=dict(checkpoint=f.name,checkpoint_sha256=sha(f),strict_cpu_load=True)
        save(main/'native_verification.json',dict(status='passed',mode='main',arms=arms))
        provenance=dict(native_verification_sha256=sha(main/'native_verification.json'),kernel_ref='synthetic_fixture_not_native')
        out=tmp/'synthetic_publication';generate(ROOT/'submissions/learnerr0_e30_20261028_ready.zip',main,out,provenance)
        parent=read(ROOT/'experiments/2026-11-02_pmix-live-backend/budget.json')
        m=1024**2
        comps=dict(cpu_exploration_three_arms=1007952461,cpu_independent_confirmation_three_arms=2244054526,cpu_failure_and_nonresponse_retry_pool=128*m,native_measurement_and_resource_diagnostics=512*m,final_selected_zip_cpu_offline_seven=128*m,final_two_zip_copies=128*m,new_inventory_and_protocol_metadata=256*m,two_candidate_input_zips=128*m)
        comps['all_preexisting_and_gpu_reservations_retained']=parent['total_reserved_bytes']-sum(comps.values())
        total=sum(comps.values());assert total==parent['total_reserved_bytes']<=16*1024**3
        full=tmp/'full.json';save(full,dict(status='all_gpu_recovered_full_future_reserved',components=comps,total_reserved_bytes=total))
        pub=tmp/'publication.json';save(pub,dict(status='all_api_outputs_verified',manifest_file=str(out/'candidate_input_manifest.json'),manifest_sha256=sha(out/'candidate_input_manifest.json'),kernel_ref='synthetic_fixture_not_posted',full_budget_file=str(full)))
        resource=tmp/'resource.json';save(resource,dict(status='passed',diagnostic_scores_used_for_gate=False,bounds=read(ROOT/'experiments/2026-10-24_rcap-performance-exploration/case_resource_bounds.json'),fixed_per_job_bound_bytes=8*1024**2))
        for phase in ('resource','exploration','confirmation'):
            with tempfile.TemporaryDirectory(prefix='.raw-cpu-dry-',dir=ROOT/'experiments') as folder:
                target=Path(folder);target.rmdir()
                freeze(phase,pub,resource if phase!='resource' else None,target_override=target)
                done=subprocess.run([sys.executable,'-B',str(HERE/'verify_stage.py'),str(target)],cwd=ROOT,text=True,capture_output=True)
                if done.returncode:raise RuntimeError(done.stdout+done.stderr)
                results.append(dict(phase=phase,status='passed_synthetic_no_native',matches=read(target/'campaign.json')['planned_matches']))
        # Final ZIP freeze is also exercised in a disposable virtual repository/home.
        virtual=tmp/'virtual_repo';(virtual/'experiments').mkdir(parents=True);(virtual/'submissions').mkdir()
        home=tmp/'virtual_home';(home/'Desktop').mkdir(parents=True)
        (virtual/'experiments/2026-10-22_r0-final-zip').symlink_to(ROOT/'experiments/2026-10-22_r0-final-zip',target_is_directory=True)
        virtual_plan=virtual/'experiments/2026-11-04_pmix-cpu-plan';virtual_plan.mkdir()
        for name in ('metadata_budget.py','final_check_result.py','training_seed_supplement.json','platform_api.py','recover.py','partial_recovery.py'):
            (virtual_plan/name).symlink_to(HERE/name)
        (virtual_plan/'implementation').symlink_to(HERE/'implementation',target_is_directory=True)
        for phase,count in [('resource',30),('exploration',240),('confirmation',540)]:
            folder=virtual/'experiments'/('2026-11-04_pmix-cpu-'+phase);folder.mkdir()
            reports=[dict(phase=phase,stage=stage,status='passed',route='Pmix') for stage in ('main','guard')]
            save(folder/'completion.json',dict(status='all_phase_gates_passed',all_old_versions_recovered=True,all_monitor_pids_exited=True,verified_performance_matches=count,reports=reports))
            save(folder/'state.json',dict(active_attempts=[],jobs={}))
        save(resource,dict(total_reserved_bytes=total))
        with patch.object(freeze_final,'ROOT',virtual),patch.object(freeze_final,'HERE',virtual_plan),patch.object(Path,'home',return_value=home):
            final=freeze_final.freeze(pub,resource)
        for f in final.rglob('*.py'):ast.parse(f.read_bytes(),feature_version=(3,10))
        final_spec=read(final/'campaign.json');assert len(final_spec['jobs'])==2 and sum(len(j['schedule']) for j in final_spec['jobs'])==7
        assert len(final_spec['jobs'][0]['schedule'])==1 and final_spec['jobs'][1]['requires']==[1]
        assert (final/'runtime/check_result.py').read_bytes()==(HERE/'final_check_result.py').read_bytes()
        program="import ast,sys,tempfile;from pathlib import Path;sys.path.insert(0,sys.argv[1]);import build;from common import read;spec=read(Path(sys.argv[1])/'campaign.json');dest=Path(sys.argv[2]);build.notebook(spec,spec['jobs'][0],dict(gates={}),dest);nb=read(dest/'notebook.ipynb');assert len(nb['cells'])==4;[ast.parse(c['source'],feature_version=(3,10)) for c in nb['cells']]"
        notebook_out=tmp/'final_notebook';notebook_out.mkdir()
        check=subprocess.run([sys.executable,'-B','-c',program,str(final),str(notebook_out)],capture_output=True,text=True)
        if check.returncode:raise RuntimeError(check.stdout+check.stderr)
        results.append(dict(phase='actual_zip',status='passed_synthetic_no_native',matches=7,real_desktop_writes=0))
    save(HERE/'preparation_checks.json',dict(status='passed',native=False,stages=results,total_reserved_bytes=total,retention_cap_bytes=16*1024**3,metadata_reserved_bytes=256*1024**2,new_posts=0,local_ml_runs=0,synthetic_weights_not_retained_or_published=True))
    print(json.dumps(results,ensure_ascii=False))

if __name__=='__main__':main()
