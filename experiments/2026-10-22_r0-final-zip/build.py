"""固定R0実ZIPの1→6戦。標準ライブラリのみ、過去計画は再生成しない。"""
import ast,copy,hashlib,json,zipfile
from datetime import datetime,timezone
from pathlib import Path
from common import HERE,ROOT,read,save,sha

PREVIOUS=ROOT/'experiments/2026-10-21_r0-extra-rest'
OLD=ROOT/'experiments/2026-10-18_experimental-zips-retry1'


def members(path):
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==13
        assert all(n==Path(n).name for n in z.namelist())
        result={n:hashlib.sha256(z.read(n)).hexdigest() for n in z.namelist()}
        for n in z.namelist():
            if n.endswith('.py'):ast.parse(z.read(n),feature_version=(3,10))
            if n.endswith('.json'):json.loads(z.read(n))
        tree=ast.parse(z.read('__init__.py'))
        assert {'getUserAgentClass','getUserAgentModelConfig','isUserAgentSingleAsset','getUserPolicy'}<={n.name for n in tree.body if isinstance(n,ast.FunctionDef)}
        return result


def build():
    assert not (HERE/'state.json').exists(),'freeze after first native allocation'
    proof=read(PREVIOUS/'completion.json');assert proof['performance_confirmed_candidate'] and proof['verified_matches']==840
    for key,name in [('state_sha256','state.json'),('campaign_sha256','campaign.json'),('extra_gate_sha256','gates/extra.json')]:assert proof[key]==sha(PREVIOUS/name)
    assert not read(PREVIOUS/'state.json')['active_attempts']
    before=read(PREVIOUS/'campaign.json');base=read(OLD/'campaign.json')
    names=('action_seconds','memory_gib','archives','bundle_environment','bundle_files','bundle_manifest_sha256','dataset_input','dataset_input_version','distribution','distribution_version','docker_image','agent_files','zip_name','zip_sha256','l50_files','l50_zip_name','l50_zip_sha256','runtime_sha256','torch_internal_ast_sha256','kernel_input','kernel_input_version')
    spec={name:copy.deepcopy(base[name]) for name in names}
    path=ROOT/'submissions/learnerr0_e30_20261022_candidate.zip';desktop=Path.home()/'Desktop'/path.name
    package=dict(name=path.name,path=str(path.relative_to(ROOT)),desktop_path=str(desktop),zip_sha256=sha(path),zip_bytes=path.stat().st_size,files_sha256=members(path))
    assert sha(path)==sha(desktop)=='62b9283d7465cc70175bfecbb5f1aa99dbe0b3988e50a354f824d40d5a77ee13'
    assert package['files_sha256']==before['cpu_binding']['packages']['R0']['members'] and path.stat().st_size<=64000000
    selected=before['cpu_binding']['packages']['R0']
    binding=dict(c0_members=base['cpu_binding']['c0_members'],selected_r0_members=package['files_sha256'],selected_r0=selected,performance_completion_sha256=sha(PREVIOUS/'completion.json'))
    binding['binding_sha256']=hashlib.sha256(json.dumps(binding,sort_keys=True).encode()).hexdigest()
    cards=[dict(card_id=f'R0_{i+1:02d}_{op.replace("/","-")}_{color}',condition='R0_'+op,agent='FinalAgent',opponent=op,color=color,seed=26110190)
           for i,(op,color) in enumerate([(o,c) for o in ('H4','FinalL50','Agents/BenchMark') for c in ('Red','Blue')]+[('MirrorAgent','Red')])]
    jobs=[dict(job=i,id=f'zip_{i:03d}',arm='R0',requires=[] if i==1 else [1],schedule=s,run_prefix=f'r0_final_zip_j{i:02d}_',output_lease_bytes=192*1024**2,all_raw_lease_bytes=256*1024**2) for i,s in [(1,cards[:1]),(2,cards[1:])]]
    spec.update(campaign_id='r0_actual_final_zip_20261022',phase='actual_final_r0_zip',packages={'R0':package},cpu_binding=binding,jobs=jobs,
        kernel_inputs=['masahirotatsuta/defence-ai226','masahirotatsuta/defence-ai294'],planned_matches=7,planned_full_matches=7,planned_cards=7,new_planned_matches=7,
        performance_samples_added=0,performance_verified=True,performance_proof_path=str((PREVIOUS/'completion.json').relative_to(ROOT)),performance_proof_sha256=sha(PREVIOUS/'completion.json'),
        submitted=False,auto_adopt=False,candidate_selected='R0',max_parallel=1,stage_deadline_utc=before['fixed_stage_deadlines']['confirmation'],
        original_stage_started_utc=read(PREVIOUS/'state.json')['started_utc'],authorized_job_ids=[j['id'] for j in jobs],
        preimplementation_commit='6bea785a',user_authorization='2026-10-22 actual fixed R0 ZIP CPU/offline verification and full recovery, no competition submission',
        helpers_sha256={p.name:sha(p) for p in (HERE/'runtime').glob('*.py')},archived_input_proofs=before['archived_input_proofs'])
    baseline=proof['actual_retained_raw_plus_existing_zips_bytes']
    reservation=baseline+package['zip_bytes']+3*256*1024**2
    assert reservation<=5*1024**3
    spec['budget']=dict(baseline_retained_bytes=baseline,new_zip_bytes=package['zip_bytes'],normal_all_raw_reserved_bytes=512*1024**2,retry_reserved_bytes=256*1024**2,total_reserved_bytes=reservation,cap_bytes=5*1024**3,min_free_bytes=12*1024**3)
    save(HERE/'campaign.json',spec);save(HERE/'package.json',package)
    manifest=dict(campaign_sha256=sha(HERE/'campaign.json'),templates_sha256=sha(HERE/'templates.json'),sources_sha256={p.name:sha(p) for p in HERE.glob('*.py')},helpers_sha256=spec['helpers_sha256'])
    save(HERE/'build_manifest.json',manifest)
    print('Fixed ZIP13 members, first1 then6, seed26110190; full reserve',reservation,'bytes')


def notebook(spec,job,release,dest):
    templates=read(HERE/'templates.json');helpers={p.name:p.read_text() for p in (HERE/'runtime').glob('*.py')}
    first=templates['first'].replace("DEADLINE=min(DEADLINE,STARTED+86400-(datetime.now(timezone.utc)-datetime.fromisoformat(state['stage_started_utc'])).total_seconds())",
        "DEADLINE=min(DEADLINE,STARTED+(datetime.fromisoformat(SPEC['stage_deadline_utc'])-datetime.now(timezone.utc)).total_seconds())")
    first=first.replace('性能未確定。','固定R0 ZIP互換性。性能加算0。')
    sources=[f'RECOVERY_GATES = {release["gates"]!r}\nSPEC = {spec!r}\nJOB = {job!r}\nHELPER_FILES = {helpers!r}\n'+first]+[templates[k] for k in ('second','third','fourth')]
    for source in sources:ast.parse(source)
    nb=dict(nbformat=4,nbformat_minor=5,metadata=dict(kernelspec=dict(display_name='Python 3',language='python',name='python3'),language_info=dict(name='python')),cells=[dict(cell_type='code',metadata={},id=f'cell-{i+1}',execution_count=None,outputs=[],source=s) for i,s in enumerate(sources)])
    save(dest/'notebook.ipynb',nb);save(dest/'spec.json',spec);save(dest/'job.json',job);save(dest/'release.json',release)


if __name__=='__main__':build()
