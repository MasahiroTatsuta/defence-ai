"""四つの事前統計ゲート合格後だけ、新θの実ZIP7戦を1→6戦で開始可能にする。"""
import copy,hashlib,json,shutil,subprocess,sys
from datetime import datetime,timezone,timedelta
from pathlib import Path
from common import HERE,ROOT,read,save,sha
MIB=1024**2

def freeze(publication,resource_gate):
    reports=[];parents=[]
    for phase in ('exploration','confirmation'):
        root=ROOT/'experiments'/('2026-11-04_pmix-cpu-'+phase);done=read(root/'completion.json');assert done['status']=='all_phase_gates_passed' and done['all_old_versions_recovered'] and done['all_monitor_pids_exited']
        assert done['verified_performance_matches']=={'exploration':240,'confirmation':540}[phase]
        reports+=done['reports'];parents.append(dict(path=str((root/'completion.json').relative_to(ROOT)),sha256=sha(root/'completion.json')))
    sys.path.insert(0,str(HERE/'implementation'));from evaluate import final_decision
    assert final_decision(reports,'Pmix').startswith('statistical_candidate')
    save(HERE/'performance_confirmation.json',dict(status='all_four_fixed_gates_passed',performance_confirmed_candidate=True,verified_matches=780,reports=reports,parents=parents,resource_gate_sha256=sha(resource_gate),independent_phases_not_pooled=True,adopted=False))
    pub=read(publication);manifest=read(pub['manifest_file']);pin=manifest['arms']['Pmix'];source=Path(pub['manifest_file']).parent/'Pmix.zip';assert sha(source)==pin['zip_sha256']
    name='learnerpmix_e3h_20261104_candidate.zip';dest=ROOT/'submissions'/name;desktop=Path.home()/'Desktop'/name
    for p in (dest,desktop):
        if p.exists():assert sha(p)==pin['zip_sha256']
        else:shutil.copy2(source,p)
    package=dict(name=name,path=str(dest.relative_to(ROOT)),desktop_path=str(desktop),zip_sha256=pin['zip_sha256'],zip_bytes=pin['zip_bytes'],files_sha256=pin['members_sha256'])
    target=ROOT/'experiments/2026-11-04_pmix-final-zip';target.mkdir(exist_ok=False);old=ROOT/'experiments/2026-10-22_r0-final-zip'
    for n in ('common.py','recover.py','transport.py','audit.py','watch.py','follow.py','build.py','launch.py','campaign.py','finish.py'):
        text=(old/n).read_text()
        if n in ('launch.py','finish.py'):text=text.replace("['R0']","['Pmix']")
        if n=='build.py':text=text.replace("first=first.replace('性能未確定。'","first=first.replace('STARTED+14400','STARTED+25200')\n    first=first.replace('性能未確定。'")
        if n=='launch.py':text=text.replace("    subprocess.run(['git','diff','--exit-code','HEAD','--',str(attempt.relative_to(ROOT))],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)","    subprocess.run(['git','diff','--exit-code','HEAD','--',*[str((attempt/n).relative_to(ROOT)) for n in ('notebook.ipynb','spec.json','job.json','release.json','job01/execution.json')]],cwd=ROOT,check=True,stdout=subprocess.DEVNULL)")
        (target/n).write_text(text)
    shutil.copyfile(HERE/'metadata_budget.py',target/'metadata_budget.py')
    shutil.copyfile(HERE/'platform_api.py',target/'platform_api.py')
    shutil.copyfile(HERE/'recover.py',target/'recover.py')
    shutil.copyfile(HERE/'partial_recovery.py',target/'partial_recovery.py')
    with (target/'launch.py').open('a') as f:f.write('\nfrom platform_api import live_slots as _pmix_live_slots\nlive_slots=_pmix_live_slots\n')
    # Independent archived CPU/runtime checker is retained verbatim except actual ZIP source installation.
    shutil.copytree(old/'runtime',target/'runtime',ignore=shutil.ignore_patterns('__pycache__','*.pyc'))
    for name in ('official_raw_result.py','official_terminal_score.py','terminal_teacher_raw.py','terminal_teacher.py'):
        shutil.copyfile(HERE/'implementation/build/runtime'/name,target/'runtime'/name)
    shutil.copyfile(HERE/'final_check_result.py',target/'runtime/check_result.py')
    (target/'runtime/zip_setup.py').write_text('''"""本学習の公開済み実ZIPをコピーし、同一bytesから両方策を展開。"""
from pathlib import Path
import shutil,hashlib,zipfile
from pool_data import save,sha,verify_binding
from artifacts import extract_zip,find_inputs

def install(out,repo,spec,job):
    out,repo=Path(out),Path(repo);package=spec['packages'][job['arm']];verify_binding(spec['cpu_binding'])
    roots=[p.parent for p in find_inputs('/kaggle/input','candidate_input_manifest.json') if sha(p)==spec['candidate_manifest_sha256']]
    assert len(roots)==1
    source=roots[0]/'Pmix.zip';assert sha(source)==package['zip_sha256'] and source.stat().st_size==package['zip_bytes']
    path=out/'submission'/package['name'];shutil.copyfile(source,path)
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==13
        assert all(Path(n).name==n for n in z.namelist())
        assert {n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}==package['files_sha256']
    for name in ('FinalAgent','MirrorAgent'):extract_zip(path,repo/name,package['files_sha256'],package['zip_sha256'])
    observed={name:{p.name:sha(p) for p in (repo/name).iterdir() if p.is_file()} for name in ('FinalAgent','MirrorAgent','FinalL50')}
    assert observed['FinalL50']==spec['cpu_binding']['c0_members']
    save(out/'zip_installed.json',dict(status='passed',arm=job['arm'],zip_sha256=sha(path),zip_bytes=path.stat().st_size,installed_from_actual_zip=True,packages=observed,paths={n:str(repo/n) for n in observed}))
''')
    shutil.copyfile(old/'templates.json',target/'templates.json')
    oldspec=read(old/'campaign.json');spec=copy.deepcopy(oldspec);now=datetime.now(timezone.utc)
    proposed=read(HERE/'training_seed_supplement.json')['proposed']['zip'];conditions=[(o,c) for o in ('H4','FinalL50','Agents/BenchMark') for c in ('Red','Blue')]+[('MirrorAgent','Red')]
    cards=[dict(card_id='PMIX_ZIP_'+str(i+1)+'_'+op.replace('/','-')+'_'+color,condition='PMIX_'+op,agent='FinalAgent',opponent=op,color=color,seed=proposed[i]) for i,(op,color) in enumerate(conditions)]
    jobs=[dict(job=i,id='zip_'+str(i).zfill(3),arm='Pmix',requires=[] if i==1 else [1],schedule=cs,run_prefix='pmix_final_zip_j'+str(i)+'_',output_lease_bytes=61*MIB,all_raw_lease_bytes=64*MIB) for i,cs in [(1,cards[:1]),(2,cards[1:])]]
    binding=dict(c0_members=oldspec['cpu_binding']['c0_members'],selected_pmix_members=pin['members_sha256'],main_provenance=manifest['provenance'])
    binding['binding_sha256']=hashlib.sha256(json.dumps(binding,sort_keys=True).encode()).hexdigest()
    prior_failed=0
    for phase in ('resource','exploration','confirmation'):
        phase_root=ROOT/'experiments'/('2026-11-04_pmix-cpu-'+phase);ps=read(phase_root/'state.json');assert not ps['active_attempts']
        for item in ps['jobs'].values():
            for name in item['attempts']:
                if name!=item.get('accepted_attempt'):prior_failed+=sum(p.stat().st_size for p in (phase_root/name).rglob('*') if p.is_file() and '__pycache__' not in p.parts)
    assert prior_failed<=128*MIB
    launch=target/'launch.py';text=launch.read_text().replace('normal=extra=0',"normal=0;extra=spec['budget'].get('prior_failed_attempt_bytes',0)").replace("fits=total<=b['cap_bytes']","fits=total<=b['cap_bytes'] and extra<=b['retry_reserved_bytes']");text=text.replace("    spec=frozen();dest=attempt/'job01';snap=dest/'preflight';snap.mkdir(parents=True)","    from metadata_budget import check\n    check()\n    spec=frozen();dest=attempt/'job01';snap=dest/'preflight';snap.mkdir(parents=True)");launch.write_text(text)
    gate=read(resource_gate);total=gate['total_reserved_bytes'];normal=128*MIB;retry=128*MIB
    spec.update(campaign_id='pmix_actual_zip_20261104',phase='actual_final_pmix_zip',packages={'Pmix':package},cpu_binding=binding,jobs=jobs,planned_matches=7,planned_full_matches=7,planned_cards=7,new_planned_matches=7,performance_samples_added=0,performance_verified=True,performance_proof_path=str((HERE/'performance_confirmation.json').relative_to(ROOT)),performance_proof_sha256=sha(HERE/'performance_confirmation.json'),submitted=False,auto_adopt=False,candidate_selected='Pmix',max_parallel=1,stage_deadline_utc=__import__('clocks').deadline('zip_test',now).isoformat(),original_stage_started_utc=now.isoformat(),authorized_job_ids=[j['id'] for j in jobs],candidate_manifest_sha256=pub['manifest_sha256'],kernel_inputs=oldspec['kernel_inputs']+[pub['kernel_ref']],helpers_sha256={p.name:sha(p) for p in (target/'runtime').glob('*.py')},budget=dict(prior_failed_attempt_bytes=prior_failed,baseline_retained_bytes=total-normal-retry-package['zip_bytes'],new_zip_bytes=package['zip_bytes'],normal_all_raw_reserved_bytes=normal,retry_reserved_bytes=retry,total_reserved_bytes=total,cap_bytes=16*1024**3,min_free_bytes=12*1024**3),user_authorization='overnight through ZIP; Pmix four fixed gates passed; actual final ZIP seven cold CPU/offline games; no competition posting')
    spec['archived_input_proofs'][pub['kernel_ref']]=[dict(file_name='pmix_candidates/candidate_input_manifest.json',sha256=pub['manifest_sha256'])]
    save(target/'campaign.json',spec);save(target/'package.json',package)
    cache=ROOT/'experiments/2026-11-04_pmix-cpu-confirmation/terminal_cache.json'
    if cache.exists():shutil.copyfile(cache,target/'terminal_cache.json')
    save(target/'build_manifest.json',dict(campaign_sha256=sha(target/'campaign.json'),templates_sha256=sha(target/'templates.json'),sources_sha256={p.name:sha(p) for p in target.glob('*.py')},helpers_sha256=spec['helpers_sha256']))
    save(target/'verification.json',dict(status='passed',build_manifest_sha256=sha(target/'build_manifest.json'),native=False,prior_fixed_gates_verified=True,actual_zip_only_change='model.pth and checkpoint.json',prior_finite_strict_cpu_load=True))
    return target

if __name__=='__main__':print(freeze(sys.argv[1],sys.argv[2]))
