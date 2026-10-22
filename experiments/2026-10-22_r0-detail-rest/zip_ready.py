"""8診断の完了後、同一実ZIPの7戦検査を再照合しDesktopまで確定。MLなし。"""
import ast
from datetime import datetime
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile
from zoneinfo import ZoneInfo
from common import HERE,ROOT,read,save,sha,stamp


def main():
    completion=read(HERE/'completion.json');spec=read(HERE/'campaign.json')
    assert completion['status']=='all_eight_diagnostic_matches_api_raw_and_exact_neutrality_verified'
    assert completion['verified_matches']==8 and completion['verified_pairs']==4 and completion['canonical_match_errors']==0
    assert completion['monitor_pids_all_exited'] and completion['performance_samples_added']==0
    old=ROOT/'experiments/2026-10-22_r0-final-zip';previous=read(old/'completion.json');package=previous['package']
    assert previous['status']=='submission_zip_offline_verified' and previous['verified_matches']==7 and previous['canonical_match_errors']==0
    assert previous['actual_zip_bytes_equal_local_desktop_and_after_matches'] and previous['all_required_functions_actual_policy_verified']
    expected=completion['selected_zip_sha256'];assert package['zip_sha256']==expected
    performance=ROOT/'experiments/2026-10-21_r0-extra-rest/completion.json'
    assert sha(performance)==previous['prior_performance_confirmation_sha256'] and previous['performance_confirmed_candidate']
    # 重いモデルはロードせず、以前の実ZIP検査器を同じ原票に対して再実行する。
    prior_audits=[]
    audit_dir=HERE/'zip_prior_audits';audit_dir.mkdir(exist_ok=True)
    program="""import sys,json
from pathlib import Path
sys.path.insert(0,sys.argv[1])
from audit import verify
from common import read,save
attempt=Path(sys.argv[2]);report=verify(attempt)
assert report==read(attempt/'job01/recovery_report.json')
assert not any(m.split('.')[0] in ('numpy','torch','ray','ASRCAISim1') for m in sys.modules)
target=Path(sys.argv[3])
if target.exists():assert read(target)==report
else:save(target,report)
"""
    for item in previous['canonical']:
        attempt=old/item['attempt'];report=attempt/'job01/recovery_report.json'
        assert sha(report)==item['report_sha256']
        target=audit_dir/(item['job_id']+'.json')
        done=subprocess.run([sys.executable,'-B','-c',program,str(old),str(attempt),str(target)],capture_output=True,text=True,cwd=ROOT)
        process=target.with_name(target.stem+'_recheck_'+datetime.now().strftime('%Y%m%dT%H%M%S%f')+'.process.json')
        save(process,dict(returncode=done.returncode,stdout=done.stdout,stderr=done.stderr))
        assert done.returncode==0,done.stderr
        assert read(target)==read(report)
        prior_audits.append(dict(job_id=item['job_id'],verified_matches=item['verified_matches'],file=str(target.relative_to(ROOT)),sha256=sha(target)))
    assert sum(item['verified_matches'] for item in prior_audits)==7
    source=ROOT/package['path'];assert sha(source)==expected and source.stat().st_size==package['zip_bytes']<64_000_000
    with zipfile.ZipFile(source) as archive:
        assert archive.testzip() is None
        names=archive.namelist();assert len(names)==len(set(names))==13 and set(names)==set(package['files_sha256'])
        assert all('/' not in name and '\\' not in name and Path(name).name==name for name in names)
        actual={name:hashlib.sha256(archive.read(name)).hexdigest() for name in names}
        assert actual==package['files_sha256']==read(HERE/'implementation/plan.json')['selected_members']
        tree=ast.parse(archive.read('__init__.py').decode(),feature_version=(3,10))
        required={'getUserAgentClass','getUserAgentModelConfig','isUserAgentSingleAsset','getUserPolicy'}
        assert required <= {node.name for node in tree.body if isinstance(node,ast.FunctionDef)}
        for name in names:
            if name.endswith('.py'):ast.parse(archive.read(name).decode(),feature_version=(3,10))
            elif name.endswith('.json'):json.loads(archive.read(name),parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
        checkpoint=json.loads(archive.read('checkpoint.json'));assert checkpoint['epoch']==30 and checkpoint['optimizer_updates']==13855
    day=datetime.now(ZoneInfo('Asia/Tokyo')).strftime('%Y%m%d')
    base=f'learnerr0_e30_{day}_ready';name=base+'.zip'
    # 原本やユーザーの既存ファイルを上書きしない。
    local=ROOT/'submissions'/name;desktop=Path.home()/'Desktop'/name
    if any(p.exists() and sha(p)!=expected for p in (local,desktop)):
        name=base+'_'+datetime.now().strftime('%H%M%S')+'.zip';local=ROOT/'submissions'/name;desktop=Path.home()/'Desktop'/name
    for target in (local,desktop):
        if target.exists():assert sha(target)==expected
        else:shutil.copy2(source,target)
        assert sha(target)==expected and target.stat().st_size==package['zip_bytes']
    total=completion['all_retained_plus_existing_zips_bytes']+2*package['zip_bytes']
    assert total<=spec['budget']['cap_bytes']
    ready=dict(status='submission_zip_ready_cpu_offline_verified_with_diagnostics',completed_utc=stamp(),
        package=dict(name=name,path=str(local.relative_to(ROOT)),desktop_path=str(desktop),zip_sha256=expected,zip_bytes=package['zip_bytes'],files_sha256=actual),
        required_four_functions_static_checked=True,crc_and_flat_13_members_verified=True,local_desktop_byte_identity_verified=True,
        cpu_offline_actual_zip_matches_reaudited=7,new_zip_validation_matches_run=0,reused_due_to_identical_zip_bytes=True,
        detailed_matches_verified=8,detailed_pairs_verified=4,diagnostic_neutrality_tolerance=0,
        diagnostic_completion_sha256=sha(HERE/'completion.json'),prior_actual_zip_completion_sha256=sha(old/'completion.json'),
        performance_confirmation_sha256=sha(performance),prior_actual_zip_audits=prior_audits,
        max_cold_seconds_diagnostics=completion['max_factory_plus_first_seconds'],max_rss_gib_diagnostics=completion['max_peak_rss_gib'],
        all_retained_including_ready_zip_and_desktop_bytes=total,cap_bytes=spec['budget']['cap_bytes'],
        agent_or_weights_changed=False,performance_improvement_from_new_diagnostics_claimed=False,
        new_training_runs=0,new_gpu_runs=0,local_ml_ray_runs=0,performance_samples_added=0,
        competition_submission=False,formal_adoption_or_public_selection_changed=False,
        public_submission_zip_identity_verified=False,other_training_seed_generalization_verified=False,
        known_environment_metadata_dependency_conflicts_preserved=2,cpp_rng_internal_state_captured=False)
    save(HERE/'zip_readiness.json',ready)
    print({k:ready[k] for k in ('status','package','cpu_offline_actual_zip_matches_reaudited','detailed_matches_verified')})


if __name__=='__main__':main()
